"""Prowlarr indexer management patch — adds public torrent indexers."""

from __future__ import annotations

from ...base import Patch
from ... import ui
from ..service import ProwlarrService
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

DEFAULT_INDEXERS = ["eztv", "yts", "limetorrents", "thepiratebay", "nyaasi"]


class SetIndexers(Patch):
    key = "indexers"
    name = "Indexers"
    description = "Add public indexers to search"
    target_class = ProwlarrService

    target: ProwlarrService

    def _get_profile_id(self) -> int:
        profiles = self.target.client.list_items("appprofile")
        for p in profiles:
            if p["name"] == SetAppProfile.PROFILE_NAME:
                return p["id"]
        return 1

    def _get_existing_definitions(self) -> list[str]:
        indexers = self.target.client.list_items("indexer")
        return [
            field["value"]
            for idx in indexers
            for field in idx.get("fields", [])
            if field.get("name") == "definitionFile"
        ]

    def is_applied(self) -> bool:
        existing = self._get_existing_definitions()
        return all(d in existing for d in DEFAULT_INDEXERS)

    def apply(self) -> None:
        existing = self._get_existing_definitions()
        profile_id = self._get_profile_id()

        for definition in DEFAULT_INDEXERS:
            if definition in existing:
                continue
            display = definition
            for idx in POPULAR_INDEXERS:
                if idx["name"] == definition:
                    display = idx["display_name"]
                    break
            try:
                self.target.client.create_item(
                    "indexer",
                    {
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
            except Exception as e:
                ui.print_patch_error(f"Add indexer {definition}", str(e).split("\n")[0])
