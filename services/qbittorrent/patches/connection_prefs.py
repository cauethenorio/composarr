"""qBittorrent connection preferences patch.

https://trash-guides.info/Downloaders/qBittorrent/Basic-Setup/
"""

from __future__ import annotations

from .preferences import PreferencesPatch


class SetConnectionPrefs(PreferencesPatch):
    key = "connection_prefs"
    name = "Connection Preferences"
    description = "Disable UPnP, random port, and CSRF for *arr integration"
    _prefs = {
        "upnp": False,
        "random_port": False,
        "web_ui_csrf_protection_enabled": False,
    }
