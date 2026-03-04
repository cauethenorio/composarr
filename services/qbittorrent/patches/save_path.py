"""qBittorrent save path patch.

https://trash-guides.info/Downloaders/qBittorrent/Paths/
"""

from __future__ import annotations

from ._prefs import QbtPrefPatch


class SetSavePath(QbtPrefPatch):
    key = "save_path"
    name = "Download Path"
    description = "Set default save path for downloads"

    _remote_key = "save_path"
    _value = "/data/torrents"
