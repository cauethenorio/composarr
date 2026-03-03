"""qBittorrent speed preferences patch.

https://trash-guides.info/Downloaders/qBittorrent/Basic-Setup/
"""

from __future__ import annotations

from ._prefs import QbtPrefsPatch


class SetSpeedPrefs(QbtPrefsPatch):
    key = "speed_prefs"
    name = "Speed Preferences"
    description = "Rate limiting for uTP, TCP overhead, and LAN peers"
    target = "qbittorrent"
    _prefs = {
        "limit_utp_rate": True,
        "limit_tcp_overhead": False,
        "limit_lan_peers": True,
    }
