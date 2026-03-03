from .auth import SetAuth
from .bittorrent_prefs import SetBitTorrentPrefs
from .categories import SetCategories
from .connection_prefs import SetConnectionPrefs
from .download_prefs import SetDownloadPrefs
from .save_path import SetSavePath
from .speed_prefs import SetSpeedPrefs
from .temp_path import SetTempPath

__all__ = [
    "SetAuth",
    "SetBitTorrentPrefs",
    "SetCategories",
    "SetConnectionPrefs",
    "SetDownloadPrefs",
    "SetSavePath",
    "SetSpeedPrefs",
    "SetTempPath",
]
