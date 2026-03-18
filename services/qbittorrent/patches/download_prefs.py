"""qBittorrent download preferences patch.

https://trash-guides.info/Downloaders/qBittorrent/Basic-Setup/
"""

from __future__ import annotations

from .preferences import PreferencesPatch


class SetDownloadPrefs(PreferencesPatch):
    key = "download_prefs"
    name = "Download Preferences"
    description = "Enable automatic torrent management"
    _prefs = {"auto_tmm_enabled": True, "torrent_content_layout": "Original"}
