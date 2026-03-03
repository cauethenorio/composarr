"""Prowlarr service — indexer manager for Sonarr and Radarr."""

from __future__ import annotations

from ..base import BaseArrService, Patch


class ProwlarrService(BaseArrService):
    name = "prowlarr"
    display_name = "Prowlarr"
    description = "Searches across multiple sources to find content for Sonarr and Radarr"
    image = "lscr.io/linuxserver/prowlarr:2.3.0"
    port = 9696
    url = "https://prowlarr.com"
    depends_on = []
    needs_media = False
    api_version = "v1"

    @classmethod
    def patches(cls) -> list[type[Patch]]:
        from .patches import SetAuth, SetAppProfile, SetIndexers, SyncApps

        return [SetAuth, SetAppProfile, SetIndexers, SyncApps]
