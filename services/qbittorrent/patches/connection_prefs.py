"""qBittorrent connection preferences patch.

https://trash-guides.info/Downloaders/qBittorrent/Basic-Setup/
"""

from __future__ import annotations

from ._prefs import QbtPrefsPatch


class SetConnectionPrefs(QbtPrefsPatch):
    key = "connection_prefs"
    name = "Connection Preferences"
    description = "Disable UPnP, random port, and CSRF for *arr integration"
    target = "qbittorrent"
    _prefs = {
        "upnp": False,
        "random_port": False,
        "web_ui_csrf_protection_enabled": False,
    }
