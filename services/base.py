"""Base classes for services and patches."""

from __future__ import annotations

import time
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from functools import cached_property
from pathlib import Path

import httpx


@dataclass
class AuthCreds:
    """Shared authentication credentials."""

    username: str = ""
    password: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass
class Env:
    """Environment/infrastructure settings resolved from .env."""

    config_dir: Path
    data_dir: Path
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
    target_class: type[BaseService]  # SonarrService, not "sonarr"
    mandatory: bool = False  # Always applied, shown but not togglable

    def __init__(self, target: BaseService, env: Env, auth: AuthCreds):
        self.target = target
        self.env = env
        self.auth = auth

    @classmethod
    def dependencies(cls) -> set[type[BaseService]]:
        """Auto-derive dependency service types from __init__ annotations."""
        import inspect
        import typing

        try:
            hints = typing.get_type_hints(cls.__init__)
        except NameError:
            hints = {}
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
    def collect_auth(self) -> AuthCreds: ...

    @abstractmethod
    def select_patches(
        self, service_names: set[str], registry: list[ServiceEntry]
    ) -> dict[str, list[str]]: ...


class BaseClient:
    """Base for all service clients. Uses composition over httpx.Client inheritance."""

    def __init__(self, port: int, auth: AuthCreds):
        self.port = port
        self.auth = auth


class BaseService(ABC):
    """Base class for all services in the media stack."""

    name: str
    display_name: str
    description: str
    image: str
    port: int | None
    url: str = ""
    depends_on: list[str] = []

    # Per-service Docker volume mounts for media directories.
    # https://trash-guides.info/File-and-Folder-Structure/How-to-set-up/Docker/
    media_volumes: list[str] = []

    # Host directories to create under data_dir (relative paths).
    host_dirs: list[str] = []

    def __init__(self, env: Env, auth: AuthCreds | None = None):
        self.env = env
        self.auth = auth or AuthCreds()
        self.client: BaseClient | None = self.create_client()

    @abstractmethod
    def create_client(self) -> BaseClient | None: ...

    def is_ready(self) -> bool:
        try:
            resp = httpx.head(f"http://localhost:{self.port}/api", timeout=3)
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
        if cls.port:
            lines.append("    ports:")
            lines.append(f"      - {host_port or cls.port}:{cls.port}")
        return "\n".join(lines)


class ArrClient(BaseClient):
    """Shared client for *arr services (Sonarr, Radarr, Prowlarr)."""

    def __init__(self, port: int, auth: AuthCreds, config_path: Path, api_version: str):
        super().__init__(port, auth)
        self.config_path = config_path
        self.api_version = api_version

    @cached_property
    def api_key(self) -> str | None:
        if self.config_path.exists():
            try:
                tree = ET.parse(self.config_path)
                key_el = tree.find("ApiKey")
                if key_el is not None and key_el.text:
                    return key_el.text
            except ET.ParseError:
                pass
        return None

    @cached_property
    def http(self) -> httpx.Client:
        return httpx.Client(
            base_url=f"http://localhost:{self.port}",
            headers={"X-Api-Key": self.api_key} if self.api_key else {},
        )

    def _api(self, path: str) -> str:
        return f"/api/{self.api_version}/{path}"

    def get_config(self, section: str) -> dict:
        resp = self.http.get(self._api(f"config/{section}"))
        resp.raise_for_status()
        return resp.json()

    def update_config(self, section: str, updates: dict) -> None:
        config = self.get_config(section)
        config.update(updates)
        self.http.put(
            self._api(f"config/{section}/{config['id']}"), json=config
        ).raise_for_status()

    def list_items(self, endpoint: str) -> list:
        resp = self.http.get(self._api(endpoint))
        resp.raise_for_status()
        return resp.json()

    def create_item(self, endpoint: str, payload: dict) -> httpx.Response:
        resp = self.http.post(self._api(endpoint), json=payload)
        resp.raise_for_status()
        return resp


class BaseArrService(BaseService):
    """Base for *arr services that use API key auth from config.xml."""

    api_version: str = "v3"
    client: ArrClient

    def create_client(self) -> ArrClient:
        return ArrClient(
            self.port,
            self.auth,
            config_path=(self.env.config_dir / self.name / "config.xml"),
            api_version=self.api_version,
        )


@dataclass
class ServiceEntry:
    """A service and its patches in the registry."""

    service: type[BaseService]
    group: str  # "core" | "arr" | "optional"
    patches: list[type[Patch]] = field(default_factory=list)

    @property
    def required(self) -> bool:
        return self.group != "optional"
