"""qBittorrent BitTorrent preferences patch.

https://trash-guides.info/Downloaders/qBittorrent/Basic-Setup/
"""

from __future__ import annotations

from .preferences import PreferencesPatch


class SetBitTorrentPrefs(PreferencesPatch):
    key = "bittorrent_prefs"
    name = "BitTorrent Preferences"
    description = "Enable encryption, anonymous mode, and seeding limits"

    # https://trash-guides.info/Downloaders/qBittorrent/Basic-Setup/#bittorrent
    _prefs = {
        # Prefer encryption — better peer connectivity than forcing
        "encryption": 0,
        # Disable anonymous mode — better speeds, especially private trackers
        "anonymous_mode": False,
        # Disable auto-add trackers — critical for private/semi-private trackers
        "add_trackers_enabled": False,
        # Disable max ratio limit — let *arr apps manage removal
        "max_ratio_enabled": False,
        # Disable max seeding time — let *arr apps manage removal
        "max_seeding_time_enabled": False,
    }
