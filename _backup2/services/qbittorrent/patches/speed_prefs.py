"""qBittorrent speed preferences patch."""

from __future__ import annotations

from ._prefs import _QbtPrefsPatch


class SetSpeedPrefs(_QbtPrefsPatch):
    key = "speed_prefs"
    name = "Speed Preferences"
    description = "Rate limiting for uTP, TCP overhead, and LAN peers"
    guide_url = "https://trash-guides.info/Downloaders/qBittorrent/Basic-Setup/#speed"
    _prefs = {
        "limit_utp_rate": True,
        "limit_tcp_overhead": False,
        "limit_lan_peers": True,
    }
