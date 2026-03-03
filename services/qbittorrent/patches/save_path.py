"""qBittorrent save path patch.

https://trash-guides.info/Downloaders/qBittorrent/Paths/
"""

from __future__ import annotations

from ._prefs import QbtPrefPatch


class SetSavePath(QbtPrefPatch):
    key = "save_path"
    name = "Download Path"
    description = "Default save path for completed downloads"
    target = "qbittorrent"
    _remote_key = "save_path"
    _value = "/data/torrents/"
