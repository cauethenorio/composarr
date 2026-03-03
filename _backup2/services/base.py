"""Base classes for service definitions."""

from __future__ import annotations

import time
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Generic, TypeVar

import httpx


@dataclass
class Infra:
    """Infrastructure context resolved from .env."""

    config_dir: Path
    media_dir: Path
    output_dir: Path
    puid: str
    pgid: str
    tz: str


def _resolve_nested(d: dict, dotted_key: str) -> Any:
    """Resolve a dotted key like 'auth.username' from a nested dict."""
    parts = dotted_key.split(".")
    current = d
    for part in parts:
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _set_nested(d: dict, dotted_key: str, value: Any) -> None:
    """Set a value in a nested dict using a dotted key."""
    parts = dotted_key.split(".")
    current = d
    for part in parts[:-1]:
        current = current.setdefault(part, {})
    current[parts[-1]] = value


T = TypeVar("T")


class Patch(ABC, Generic[T]):
    """A configurable setting on a service.

    Each Patch has a desired state (from YAML) and a current state (from the
    live service), and can be pushed or pulled.

    Metadata attributes (key, name, description, type, default, depends_on,
    hidden, choices, guide_url) are class-level — no instantiation needed for UI.
    """

    key: str
    name: str
    description: str
    type: str  # "str", "int", "bool", "list", "password", "multi_choice"
    default: T
    depends_on: set[str] = set()
    hidden: bool = False
    choices: list[Any] | None = None
    guide_url: str | None = None

    def __init__(
        self,
        client: httpx.Client,
        infra: Infra,
        shared_auth: dict[str, str],
        saved_config: dict[str, Any],
        services: dict[str, "BaseService"] | None = None,
    ):
        self.client = client
        self.infra = infra
        self.shared_auth = shared_auth
        self._saved_config = saved_config
        self.services = services or {}

    @property
    def desired(self) -> T:
        """Read desired value from saved config, falling back to default."""
        val = _resolve_nested(self._saved_config, self.key)
        return val if val is not None else self.default

    @property
    def current(self) -> T:
        """Read current value from the live service. Override in subclasses."""
        return self.default

    @property
    def is_dirty(self) -> bool:
        return self.current != self.desired

    @abstractmethod
    def push(self) -> None:
        """Push desired state to the live service."""
        ...

    def pull(self) -> None:
        """Save current state back to config dict."""
        _set_nested(self._saved_config, self.key, self.current)



class BaseSetAuth(Patch[bool]):
    """Base for *arr auth configuration (GET/PUT /api/{version}/config/host).

    Concrete subclasses are pure declarations — override ``api_version`` if needed.
    """

    key = "auth"
    name = "Authentication"
    description = "Admin credentials for web UI"
    type = "bool"
    default = True
    hidden = True
    api_version: str = "v3"

    @property
    def current(self) -> bool:
        config = self.client.get(f"/api/{self.api_version}/config/host").json()
        return config.get("authenticationMethod") != "none"

    def push(self) -> None:
        username = self.shared_auth["username"]
        password = self.shared_auth["password"]
        config = self.client.get(f"/api/{self.api_version}/config/host").json()
        config["authenticationMethod"] = "forms"
        config["authenticationRequired"] = "enabled"
        config["username"] = username
        config["password"] = password
        config["passwordConfirmation"] = password
        self.client.put(
            f"/api/{self.api_version}/config/host/{config['id']}", json=config
        )


class BaseSetRootFolders(Patch[list]):
    """Base for *arr root folder management (list existing, create missing).

    Subclasses set ``description`` and ``default``.
    """

    key = "root_folders"
    name = "Root Folders"
    type = "list"
    api_version: str = "v3"

    @property
    def current(self) -> list[str]:
        folders = self.client.get(f"/api/{self.api_version}/rootfolder").json()
        return [f["path"] for f in folders] if folders else []

    def push(self) -> None:
        existing = self.client.get(f"/api/{self.api_version}/rootfolder").json()
        existing_paths = {f["path"] for f in existing} if existing else set()
        for path in self.desired:
            if path not in existing_paths:
                self.client.post(
                    f"/api/{self.api_version}/rootfolder", json={"path": path}
                )


class BaseSetDownloadClient(Patch[bool]):
    """Base for *arr qBittorrent download client registration.

    Subclasses set ``_category_field`` and ``_category_value``.
    """

    key = "download_client"
    name = "qBittorrent"
    description = "Automatic: connects qBittorrent as download client"
    type = "bool"
    default = True
    depends_on = {"qbittorrent"}
    api_version: str = "v3"
    _category_field: str
    _category_value: str

    @property
    def current(self) -> bool:
        existing = self.client.get(
            f"/api/{self.api_version}/downloadclient"
        ).json()
        return any(c.get("implementation") == "QBittorrent" for c in existing)

    def push(self) -> None:
        existing = self.client.get(
            f"/api/{self.api_version}/downloadclient"
        ).json()
        if any(c.get("implementation") == "QBittorrent" for c in existing):
            return
        self.client.post(
            f"/api/{self.api_version}/downloadclient",
            json={
                "enable": True,
                "protocol": "torrent",
                "priority": 1,
                "removeCompletedDownloads": True,
                "removeFailedDownloads": True,
                "name": "qBittorrent",
                "implementation": "QBittorrent",
                "configContract": "QBittorrentSettings",
                "fields": [
                    {"name": "host", "value": "qbittorrent"},
                    {"name": "port", "value": 8080},
                    {"name": "useSsl", "value": False},
                    {"name": "urlBase", "value": ""},
                    {"name": "username", "value": self.shared_auth["username"]},
                    {"name": "password", "value": self.shared_auth["password"]},
                    {
                        "name": self._category_field,
                        "value": self._category_value,
                    },
                    {"name": "initialState", "value": 0},
                    {"name": "sequentialOrder", "value": False},
                    {"name": "firstAndLast", "value": False},
                    {"name": "contentLayout", "value": 0},
                ],
                "tags": [],
            },
        )


class BaseSetNaming(Patch[bool]):
    """Hidden patch for configuring *arr naming schemes (TRaSH-recommended).

    Subclasses must override ``naming_config()`` to return the naming payload.
    """

    key = "naming"
    name = "Naming Scheme"
    description = "TRaSH-recommended file and folder naming"
    type = "bool"
    default = True
    hidden = True
    api_version: str = "v3"

    def naming_config(self) -> dict:
        """Return the naming configuration payload. Subclasses must override."""
        raise NotImplementedError

    @property
    def current(self) -> bool:
        return self.client.get(f"/api/{self.api_version}/config/naming").json()

    def push(self) -> None:
        config = self.client.get(f"/api/{self.api_version}/config/naming").json()
        config.update(self.naming_config())
        self.client.put(
            f"/api/{self.api_version}/config/naming/{config['id']}", json=config
        )


class BaseSetQualityDefs(Patch[bool]):
    """Hidden patch for quality definition sizes (TRaSH-recommended).

    Subclasses must override ``quality_sizes()`` to return a mapping of
    quality name -> (min, preferred, max) tuples.
    """

    key = "quality_defs"
    name = "Quality Definitions"
    description = "TRaSH-recommended min file sizes to reject fake releases"
    type = "bool"
    default = True
    hidden = True
    api_version: str = "v3"

    def quality_sizes(self) -> dict[str, tuple[float, float, float]]:
        """Return quality name -> (min, preferred, max). Subclasses must override."""
        raise NotImplementedError

    def push(self) -> None:
        defs = self.client.get(f"/api/{self.api_version}/qualitydefinition").json()
        sizes = self.quality_sizes()
        for qd in defs:
            name = qd.get("quality", {}).get("name", "")
            if name in sizes:
                min_size, preferred, max_size = sizes[name]
                qd["minSize"] = min_size
                qd["preferredSize"] = preferred
                qd["maxSize"] = max_size
        self.client.put(
            f"/api/{self.api_version}/qualitydefinition/update", json=defs
        )


class BaseSetMediaManagement(Patch[bool]):
    """Hidden patch for media management — same config for Sonarr and Radarr.

    Enables hardlinks, imports extras, lets Custom Formats handle repacks.
    """

    key = "media_management"
    name = "Media Management"
    description = "Enable hardlinks, import extras, let Custom Formats handle repacks"
    type = "bool"
    default = True
    hidden = True
    api_version: str = "v3"
    guide_url = "https://trash-guides.info/Sonarr/Sonarr-recommended-naming-scheme/"

    def push(self) -> None:
        config = self.client.get(
            f"/api/{self.api_version}/config/mediamanagement"
        ).json()
        config["downloadPropersAndRepacks"] = "doNotPrefer"
        config["copyUsingHardlinks"] = True
        config["importExtraFiles"] = True
        config["extraFileExtensions"] = "srt,nfo,sub,idx,ass,ssa"
        self.client.put(
            f"/api/{self.api_version}/config/mediamanagement/{config['id']}",
            json=config,
        )


class BaseService(ABC):
    """Abstract base class for all media stack services.

    Subclasses define service metadata as class attributes and implement
    create_client() and patches().
    """

    # Required — every subclass must define these
    name: str
    display_name: str
    description: str
    image: str
    port: int
    url: str  # project homepage

    # Optional — sensible defaults
    depends_on: list[str] = []
    needs_media: bool = True
    api_version: str = "v3"

    def __init__(self, infra: Infra):
        self.infra = infra

    @classmethod
    @abstractmethod
    def patches(cls) -> list[type[Patch]]:
        """Return list of Patch subclasses for this service."""
        ...

    @abstractmethod
    def create_client(self) -> httpx.Client:
        """Create a configured httpx.Client for this service."""
        ...

    def authenticate(self, client: httpx.Client, auth: dict[str, str]) -> bool:
        """Authenticate the client for API access. Returns True on success.

        Override in subclasses that need session auth (e.g. qBittorrent cookie auth).
        Default implementation is a no-op that always succeeds.
        """
        return True

    @property
    def base_url(self) -> str:
        return f"http://localhost:{self.port}"

    def is_ready(self) -> bool:
        """Check if the service is responding."""
        try:
            resp = httpx.head(self.base_url, timeout=3)
            return resp.status_code < 500
        except httpx.HTTPError:
            return False

    def wait_until_ready(self, timeout: int = 60) -> bool:
        """Poll the service until it responds or timeout."""
        start = time.time()
        while (time.time() - start) < timeout:
            if self.is_ready():
                return True
            time.sleep(2)
        return False

    @classmethod
    def compose_block(cls, host_port: int | None = None) -> str:
        """Generate the docker-compose YAML block for this service."""
        hp = host_port if host_port is not None else cls.port
        lines = [
            f"  # {cls.display_name} — {cls.description}",
            f"  # {cls.url}",
            f"  {cls.name}:",
            "    <<: *common",
            f"    image: {cls.image}",
            "    volumes:",
            f"      - ${{CONFIG_DIR}}/{cls.name}:/config",
        ]
        if cls.needs_media:
            lines.append("      - ${MEDIA_DIR}:/data")
        lines.extend(
            [
                "    ports:",
                f"      - {hp}:{cls.port}",
            ]
        )
        return "\n".join(lines)


class BaseArrService(BaseService):
    """Base for *arr services (Sonarr, Radarr, Prowlarr, Bazarr).

    Provides create_client() that reads API key from config.xml
    and bakes it into httpx.Client headers.
    """

    @classmethod
    def patches(cls) -> list[type[Patch]]:
        return []

    def create_client(self) -> httpx.Client:
        api_key = self.read_api_key()
        headers = {"X-Api-Key": api_key} if api_key else {}
        return httpx.Client(base_url=self.base_url, headers=headers)

    def read_api_key(self) -> str | None:
        """Read API key from the service's config.xml."""
        config_path = self.infra.config_dir / self.name / "config.xml"
        for _ in range(10):
            if config_path.exists():
                tree = ET.parse(config_path)
                key = tree.find("ApiKey")
                if key is not None and key.text:
                    return key.text
            time.sleep(2)
        return None
