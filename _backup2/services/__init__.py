"""Service registry — single list of all service classes."""

from __future__ import annotations

from .base import Patch as Patch, BaseService, Infra
from .bazarr import BazarrService
from .jellyfin import JellyfinService
from .prowlarr import ProwlarrService
from .qbittorrent import QBittorrentService
from .radarr import RadarrService
from .recyclarr import RecyclarrService
from .sonarr import SonarrService


# All services in setup order.
# qBittorrent must come before arr services (they connect to it as download client).
ALL_SERVICES: list[dict] = [
    {"service": SonarrService, "group": "arr"},
    {"service": RadarrService, "group": "arr"},
    {"service": JellyfinService, "group": "optional"},
    {"service": QBittorrentService, "group": "core", "required": True},
    {"service": ProwlarrService, "group": "core", "required": True},
    {"service": BazarrService, "group": "optional"},
    {"service": RecyclarrService, "group": "optional"},
]

DEFAULT_SELECTED: set[str] = {
    entry["service"].name
    for entry in ALL_SERVICES
    if entry.get("default_selected", True)
}


def get_services(names: set[str], infra: Infra) -> list[BaseService]:
    """Instantiate and return services that have configurable patches.

    Preserves ALL_SERVICES order.
    """
    return [
        entry["service"](infra)
        for entry in ALL_SERVICES
        if entry["service"].name in names and entry["service"].patches()
    ]
