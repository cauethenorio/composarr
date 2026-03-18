"""qBittorrent speed preferences patch.

https://trash-guides.info/Downloaders/qBittorrent/Basic-Setup/
"""

from __future__ import annotations

from .preferences import PreferencesPatch


class SetSpeedPrefs(PreferencesPatch):
    key = "speed_prefs"
    name = "Speed Preferences"
    description = "Configure rate limiting for uTP and LAN peers"
    _prefs = {
        "limit_utp_rate": True,
        "limit_tcp_overhead": False,
        "limit_lan_peers": True,
    }
