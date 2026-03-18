"""qBittorrent save path patch.

https://trash-guides.info/Downloaders/qBittorrent/Paths/
"""

from __future__ import annotations

from .preferences import PreferencesPatch


class SetSavePath(PreferencesPatch):
    key = "save_path"
    name = "Download Path"
    description = "Set default save path for downloads"

    _prefs = {"save_path": "/data/torrents"}
