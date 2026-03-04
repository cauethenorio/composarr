"""Recyclarr service — TRaSH Guides custom format and quality profile sync."""

from __future__ import annotations

from ..base import BaseClient, BaseService


class RecyclarrService(BaseService):
    name = "recyclarr"
    display_name = "Recyclarr"
    description = (
        "Syncs TRaSH Guides quality profiles and custom formats to Sonarr/Radarr"
    )
    image = "ghcr.io/recyclarr/recyclarr:latest"
    port = None
    url = "https://recyclarr.dev"
    depends_on = ["sonarr", "radarr"]
    media_volumes = []

    def create_client(self):
        return None

    def is_ready(self) -> bool:
        return True  # run-once container, always "ready"
