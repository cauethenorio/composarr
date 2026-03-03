"""Prowlarr indexer management patch."""

from __future__ import annotations

from ...base import Patch
from .app_profile import SetAppProfile

POPULAR_INDEXERS = [
    {"name": "eztv", "display_name": "EZTV", "description": "TV torrents"},
    {"name": "yts", "display_name": "YTS", "description": "Movie torrents (YIFY)"},
    {"name": "1337x", "display_name": "1337x", "description": "General torrents"},
    {
        "name": "thepiratebay",
        "display_name": "The Pirate Bay",
        "description": "General torrents",
    },
    {
        "name": "limetorrents",
        "display_name": "LimeTorrents",
        "description": "General torrents",
    },
    {"name": "nyaasi", "display_name": "Nyaa.si", "description": "Anime torrents"},
]


class SetIndexers(Patch[list]):
    key = "indexers"
    name = "Indexers"
    description = "Public indexers (torrent sites) to search"
    type = "multi_choice"
    default = ["eztv", "yts"]
    choices = POPULAR_INDEXERS
    api_version = "v1"

    def _get_profile_id(self) -> int:
        """Look up the 'Public Trackers' profile ID, fall back to 1."""
        profiles = self.client.get(f"/api/{self.api_version}/appprofile").json()
        for p in profiles:
            if p["name"] == SetAppProfile.PROFILE_NAME:
                return p["id"]
        return 1

    @property
    def current(self) -> list[str]:
        resp = self.client.get(f"/api/{self.api_version}/indexer")
        indexers = resp.json() if resp.status_code == 200 else []
        return [
            field["value"]
            for idx in indexers
            for field in idx.get("fields", [])
            if field.get("name") == "definitionFile"
        ]

    def push(self) -> None:
        existing = self.current
        profile_id = self._get_profile_id()
        for definition in self.desired:
            if definition in existing:
                continue
            # Find display name from POPULAR_INDEXERS
            display = definition
            for idx in POPULAR_INDEXERS:
                if idx["name"] == definition:
                    display = idx["display_name"]
                    break
            self.client.post(
                f"/api/{self.api_version}/indexer",
                json={
                    "name": display,
                    "enable": True,
                    "priority": 25,
                    "appProfileId": profile_id,
                    "implementation": "Cardigann",
                    "configContract": "CardigannSettings",
                    "protocol": "torrent",
                    "fields": [
                        {"name": "definitionFile", "value": definition},
                    ],
                    "tags": [],
                },
            )
