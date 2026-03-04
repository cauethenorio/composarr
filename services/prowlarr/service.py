"""Prowlarr service — indexer manager for Sonarr and Radarr."""

from __future__ import annotations

from ..base import BaseArrService


class ProwlarrService(BaseArrService):
    name = "prowlarr"
    display_name = "Prowlarr"
    description = (
        "Searches across multiple sources to find content for Sonarr and Radarr"
    )
    image = "lscr.io/linuxserver/prowlarr:2.3.0"
    port = 9696
    url = "https://prowlarr.com"
    depends_on = []
    media_volumes = []
    api_version = "v1"
