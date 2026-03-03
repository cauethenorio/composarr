from .service import QBittorrentService
from .patches import (
    SetAuth,
    SetBitTorrentPrefs,
    SetCategories,
    SetConnectionPrefs,
    SetDownloadPrefs,
    SetSavePath,
    SetSpeedPrefs,
    SetTempPath,
)

__all__ = [
    "QBittorrentService",
    "SetAuth",
    "SetBitTorrentPrefs",
    "SetCategories",
    "SetConnectionPrefs",
    "SetDownloadPrefs",
    "SetSavePath",
    "SetSpeedPrefs",
    "SetTempPath",
]
