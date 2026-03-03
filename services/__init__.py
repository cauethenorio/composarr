"""Service registry — single source of truth for all services and patches."""

from .qbittorrent import QBittorrentService, ALL_PATCHES as qbt_patches
from .sonarr import SonarrService, ALL_PATCHES as sonarr_patches
from .radarr import RadarrService, ALL_PATCHES as radarr_patches
from .prowlarr import ProwlarrService, ALL_PATCHES as prowlarr_patches
from .bazarr import BazarrService, ALL_PATCHES as bazarr_patches
from .jellyfin import JellyfinService, ALL_PATCHES as jellyfin_patches
from .recyclarr import RecyclarrService

ALL_SERVICES: list[dict] = [
    {
        "service": QBittorrentService,
        "group": "core",
        "required": True,
        "patches": qbt_patches,
    },
    {
        "service": ProwlarrService,
        "group": "core",
        "required": True,
        "patches": prowlarr_patches,
    },
    {
        "service": SonarrService,
        "group": "arr",
        "patches": sonarr_patches,
    },
    {
        "service": RadarrService,
        "group": "arr",
        "patches": radarr_patches,
    },
    {
        "service": JellyfinService,
        "group": "optional",
        "patches": jellyfin_patches,
    },
    {
        "service": BazarrService,
        "group": "optional",
        "patches": bazarr_patches,
    },
    {
        "service": RecyclarrService,
        "group": "optional",
        "patches": [],
    },
]
