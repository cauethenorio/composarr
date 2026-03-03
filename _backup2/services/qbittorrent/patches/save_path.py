"""qBittorrent save path patch."""

from __future__ import annotations

from ._prefs import QbtPrefPatch


class SetSavePath(QbtPrefPatch[str]):
    key = "save_path"
    name = "Download Path"
    description = "Default save path for completed downloads"
    type = "str"
    default = "/data/downloads/torrents/"
    _remote_key = "save_path"
