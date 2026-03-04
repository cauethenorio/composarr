"""qBittorrent BitTorrent preferences patch.

https://trash-guides.info/Downloaders/qBittorrent/Basic-Setup/
"""

from __future__ import annotations

from ._prefs import QbtPrefsPatch


class SetBitTorrentPrefs(QbtPrefsPatch):
    key = "bittorrent_prefs"
    name = "BitTorrent Preferences"
    description = "Enable encryption, anonymous mode, and seeding limits"
    _prefs = {
        "encryption": 0,
        "anonymous_mode": False,
        "add_trackers_enabled": False,
        "max_ratio_enabled": False,
        "max_seeding_time_enabled": False,
    }
