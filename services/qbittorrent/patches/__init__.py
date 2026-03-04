from .credentials import SetCredentials
from .bittorrent_prefs import SetBitTorrentPrefs
from .categories import SetCategories
from .connection_prefs import SetConnectionPrefs
from .download_prefs import SetDownloadPrefs
from .save_path import SetSavePath
from .speed_prefs import SetSpeedPrefs

ALL_PATCHES = [
    SetCredentials,
    SetSavePath,
    SetCategories,
    SetDownloadPrefs,
    SetConnectionPrefs,
    SetBitTorrentPrefs,
    SetSpeedPrefs,
]

__all__ = ["ALL_PATCHES"]
