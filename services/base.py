"""Base classes for services and patches."""

from __future__ import annotations

import time
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

import httpx


@dataclass
class Env:
    """Environment/infrastructure settings resolved from .env."""

    config_dir: Path
    media_dir: Path
    output_dir: Path
    puid: str
    pgid: str
    tz: str


class Patch(ABC):
    """A single idempotent configuration action on a service.

    Subclasses set class attributes and implement is_applied/apply.
    """

    key: str  # "auth", "download_client"
    name: str  # "Download Client"
    description: str = ""  # Shown in patch selection
    target: type[BaseService]  # SonarrService, not "sonarr"
    mandatory: bool = False  # Always applied, shown but not togglable

    def __init__(
        self,
        target: BaseService,
        env: Env,
        auth: dict[str, str],
    ):
        self._target = target
        self.env = env
        self.auth = auth

    @property
    def client(self) -> httpx.Client:
        """Convenience: target service's HTTP client."""
        return self._target.client

    @classmethod
    def dependencies(cls) -> set[type[BaseService]]:
        """Auto-derive dependency service types from __init__ annotations."""
        import inspect
        import typing

        hints = typing.get_type_hints(cls.__init__)
        sig = inspect.signature(cls.__init__)
        deps: set[type[BaseService]] = set()
        for param_name, param in sig.parameters.items():
            if param_name in ("self", "target", "env", "auth"):
                continue
            if param.kind in (param.VAR_POSITIONAL, param.VAR_KEYWORD):
                continue
            annotation = hints.get(param_name, param.annotation)
            if isinstance(annotation, type) and issubclass(annotation, BaseService):
                deps.add(annotation)
        return deps

    @abstractmethod
    def is_applied(self) -> bool:
        """Check if this patch is already applied."""
        ...

    @abstractmethod
    def apply(self) -> None:
        """Apply this patch. Should be idempotent."""
        ...


class ComposarrPrompt(ABC):
    """Abstract prompt interface. Subclass to swap UI framework."""

    @abstractmethod
    def select_services(
        self, registry: list[ServiceEntry]
    ) -> list[type[BaseService]]: ...

    @abstractmethod
    def collect_env(self) -> Env: ...

    @abstractmethod
    def collect_auth(self) -> dict[str, str]: ...

    @abstractmethod
    def select_patches(
        self, service_names: set[str], registry: list[ServiceEntry]
    ) -> dict[str, list[str]]: ...


class BaseService(ABC):
    """Base class for all services in the media stack."""

    name: str
    display_name: str
    description: str
    image: str
    port: int
    url: str = ""
    depends_on: list[str] = []

    # Per-service Docker volume mounts for media directories.
    # https://trash-guides.info/File-and-Folder-Structure/How-to-set-up/Docker/
    media_volumes: list[str] = []
    api_version: str = "v3"

    def __init__(self, env: Env):
        self.env = env
        self._client: httpx.Client | None = None

    @property
    def base_url(self) -> str:
        return f"http://localhost:{self.port}"

    @property
    def client(self) -> httpx.Client:
        if self._client is None:
            self._client = self.create_client()
        return self._client

    @abstractmethod
    def create_client(self) -> httpx.Client: ...

    def authenticate(self, client: httpx.Client, auth: dict[str, str]) -> bool:
        return True

    def is_ready(self) -> bool:
        try:
            resp = httpx.head(self.base_url, timeout=3)
            return resp.status_code < 500
        except Exception:
            return False

    def wait_until_ready(self, timeout: int = 60) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.is_ready():
                return True
            time.sleep(2)
        return False

    @classmethod
    def compose_block(cls, host_port: int | None = None) -> str:
        port = host_port or cls.port
        lines = [
            f"  # {cls.display_name} — {cls.description}",
            f"  # {cls.url}",
            f"  {cls.name}:",
            "    <<: *common",
            f"    image: {cls.image}",
            "    volumes:",
            f"      - ${{CONFIG_DIR}}/{cls.name}:/config",
        ]
        for vol in cls.media_volumes:
            lines.append(f"      - {vol}")
        lines.append("    ports:")
        lines.append(f"      - {port}:{cls.port}")
        return "\n".join(lines)


class BaseArrService(BaseService):
    """Base for *arr services that use API key auth from config.xml."""

    def create_client(self) -> httpx.Client:
        api_key = self.read_api_key()
        headers = {"X-Api-Key": api_key} if api_key else {}
        return httpx.Client(base_url=self.base_url, headers=headers)

    def read_api_key(self) -> str | None:
        config_path = self.env.config_dir / self.name / "config.xml"
        for _ in range(10):
            if config_path.exists():
                try:
                    tree = ET.parse(config_path)
                    key_el = tree.find("ApiKey")
                    if key_el is not None and key_el.text:
                        return key_el.text
                except ET.ParseError:
                    pass
            time.sleep(2)
        return None


@dataclass
class ServiceEntry:
    """A service and its patches in the registry."""

    service: type[BaseService]
    group: str  # "core" | "arr" | "optional"
    patches: list[type[Patch]] = field(default_factory=list)

    @property
    def required(self) -> bool:
        return self.group != "optional"
