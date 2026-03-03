"""Service registry — single source of truth for all services and patches."""

from .base import ServiceEntry
from .qbittorrent import QBittorrentService, ALL_PATCHES as qbt_patches
from .sonarr import SonarrService, ALL_PATCHES as sonarr_patches
from .radarr import RadarrService, ALL_PATCHES as radarr_patches
from .prowlarr import ProwlarrService, ALL_PATCHES as prowlarr_patches
from .bazarr import BazarrService, ALL_PATCHES as bazarr_patches
from .jellyfin import JellyfinService, ALL_PATCHES as jellyfin_patches
from .recyclarr import RecyclarrService, ALL_PATCHES as recyclarr_patches

ALL_SERVICES: list[ServiceEntry] = [
    ServiceEntry(QBittorrentService, "core", qbt_patches),
    ServiceEntry(ProwlarrService, "core", prowlarr_patches),
    ServiceEntry(SonarrService, "arr", sonarr_patches),
    ServiceEntry(RadarrService, "arr", radarr_patches),
    ServiceEntry(JellyfinService, "optional", jellyfin_patches),
    ServiceEntry(BazarrService, "optional", bazarr_patches),
    ServiceEntry(RecyclarrService, "optional", recyclarr_patches),
]
