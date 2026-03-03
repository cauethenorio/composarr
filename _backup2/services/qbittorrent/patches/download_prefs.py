"""qBittorrent download preferences patch."""

from __future__ import annotations

from ._prefs import _QbtPrefsPatch


class SetDownloadPrefs(_QbtPrefsPatch):
    key = "download_prefs"
    name = "Download Preferences"
    description = "Automatic torrent management and content layout"
    guide_url = "https://trash-guides.info/Downloaders/qBittorrent/Basic-Setup/#downloads"
    _prefs = {"auto_tmm_enabled": True, "torrent_content_layout": "Original"}
