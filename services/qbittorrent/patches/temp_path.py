"""qBittorrent temporary/incomplete download path patch."""

from __future__ import annotations

from ._prefs import QbtPrefPatch


class SetTempPath(QbtPrefPatch):
    key = "temp_path"
    name = "Incomplete Path"
    description = "Temporary path for incomplete downloads"
    target = "qbittorrent"
    _remote_key = "temp_path"
    _value = "/data/downloads/incomplete/"
    _extra_prefs = {"temp_path_enabled": True}
