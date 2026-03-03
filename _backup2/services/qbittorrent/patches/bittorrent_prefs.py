"""qBittorrent BitTorrent preferences patch."""

from __future__ import annotations

from ._prefs import _QbtPrefsPatch


class SetBitTorrentPrefs(_QbtPrefsPatch):
    key = "bittorrent_prefs"
    name = "BitTorrent Preferences"
    description = "Encryption, anonymous mode, tracker and seeding settings"
    guide_url = "https://trash-guides.info/Downloaders/qBittorrent/Basic-Setup/#bittorrent"
    _prefs = {
        "encryption": 0,
        "anonymous_mode": False,
        "add_trackers_enabled": False,
        "max_ratio_enabled": False,
        "max_seeding_time_enabled": False,
    }
