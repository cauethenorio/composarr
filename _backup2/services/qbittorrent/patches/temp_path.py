"""qBittorrent temporary/incomplete download path patch."""

from __future__ import annotations

from ._prefs import QbtPrefPatch


class SetTempPath(QbtPrefPatch[str]):
    key = "temp_path"
    name = "Incomplete Path"
    description = "Temporary path for incomplete downloads"
    type = "str"
    default = "/data/downloads/incomplete/"
    _remote_key = "temp_path"
    _extra_prefs = {"temp_path_enabled": True}
