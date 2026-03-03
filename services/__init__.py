"""Service registry — single source of truth for all services and patches."""

from .qbittorrent import QBittorrentService
from .qbittorrent.patches import (
    SetAuth as SetQbtAuth,
    SetSavePath, SetTempPath, SetCategories,
    SetDownloadPrefs, SetConnectionPrefs, SetBitTorrentPrefs, SetSpeedPrefs,
)
from .sonarr import SonarrService
from .sonarr.patches import (
    SetAuth as SetSonarrAuth, SetRootFolders as SetSonarrRootFolders,
    SetDownloadClient as SetSonarrDownloadClient, SetNaming as SetSonarrNaming,
    SetQualityDefs as SetSonarrQualityDefs,
    SetMediaManagement as SetSonarrMediaMgmt,
    SetJellyfinNotification,
)
from .radarr import RadarrService
from .radarr.patches import (
    SetAuth as SetRadarrAuth, SetRootFolders as SetRadarrRootFolders,
    SetDownloadClient as SetRadarrDownloadClient, SetNaming as SetRadarrNaming,
    SetQualityDefs as SetRadarrQualityDefs,
    SetMediaManagement as SetRadarrMediaMgmt,
)
from .prowlarr import ProwlarrService
from .prowlarr.patches import (
    SetAuth as SetProwlarrAuth, SetAppProfile, SetIndexers, SyncApps,
)
from .bazarr import BazarrService
from .bazarr.patches import (
    SetAuth as SetBazarrAuth, ConnectSonarr, ConnectRadarr,
    SetLanguages, SetProviders, SetSubtitleSync,
)
from .jellyfin import JellyfinService
from .jellyfin.patches import SetLibraries
from .recyclarr import RecyclarrService

ALL_SERVICES: list[dict] = [
    {
        "service": QBittorrentService,
        "group": "core",
        "required": True,
        "patches": [
            SetQbtAuth, SetSavePath, SetTempPath, SetCategories,
            SetDownloadPrefs, SetConnectionPrefs, SetBitTorrentPrefs, SetSpeedPrefs,
        ],
    },
    {
        "service": ProwlarrService,
        "group": "core",
        "required": True,
        "patches": [SetProwlarrAuth, SetAppProfile, SetIndexers, SyncApps],
    },
    {
        "service": SonarrService,
        "group": "arr",
        "patches": [
            SetSonarrAuth, SetSonarrRootFolders, SetSonarrDownloadClient,
            SetSonarrNaming, SetSonarrQualityDefs, SetSonarrMediaMgmt,
            SetJellyfinNotification,
        ],
    },
    {
        "service": RadarrService,
        "group": "arr",
        "patches": [
            SetRadarrAuth, SetRadarrRootFolders, SetRadarrDownloadClient,
            SetRadarrNaming, SetRadarrQualityDefs, SetRadarrMediaMgmt,
        ],
    },
    {
        "service": JellyfinService,
        "group": "optional",
        "patches": [SetLibraries],
    },
    {
        "service": BazarrService,
        "group": "optional",
        "patches": [
            SetBazarrAuth, ConnectSonarr, ConnectRadarr,
            SetLanguages, SetProviders, SetSubtitleSync,
        ],
    },
    {
        "service": RecyclarrService,
        "group": "optional",
        "patches": [],
    },
]
