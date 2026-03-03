"""qBittorrent download preferences patch."""

from __future__ import annotations

from ._prefs import QbtPrefsPatch


class SetDownloadPrefs(QbtPrefsPatch):
    key = "download_prefs"
    name = "Download Preferences"
    description = "Automatic torrent management and content layout"
    target = "qbittorrent"
    _prefs = {"auto_tmm_enabled": True, "torrent_content_layout": "Original"}
