"""qBittorrent connection preferences patch."""

from __future__ import annotations

from ._prefs import _QbtPrefsPatch


class SetConnectionPrefs(_QbtPrefsPatch):
    key = "connection_prefs"
    name = "Connection Preferences"
    description = "Disable UPnP, random port, and CSRF for *arr integration"
    guide_url = "https://trash-guides.info/Downloaders/qBittorrent/Basic-Setup/#connection"
    _prefs = {
        "upnp": False,
        "random_port": False,
        "web_ui_csrf_protection_enabled": False,
    }
