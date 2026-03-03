"""Recyclarr service — TRaSH Guides custom format and quality profile sync."""

from __future__ import annotations

import httpx

from ..base import BaseService, Patch


class RecyclarrService(BaseService):
    name = "recyclarr"
    display_name = "Recyclarr"
    description = "Syncs TRaSH Guides quality profiles and custom formats to Sonarr/Radarr"
    image = "ghcr.io/recyclarr/recyclarr:latest"
    port = 0
    url = "https://recyclarr.dev"
    depends_on = ["sonarr", "radarr"]
    needs_media = False

    @classmethod
    def patches(cls) -> list[type[Patch]]:
        return []

    def create_client(self) -> httpx.Client:
        raise NotImplementedError("Recyclarr is config-file driven, no API client")

    def is_ready(self) -> bool:
        return True  # run-once container, always "ready"

    @classmethod
    def compose_block(cls, host_port: int | None = None) -> str:
        return "\n".join([
            f"  # {cls.display_name} — {cls.description}",
            f"  # {cls.url}",
            f"  {cls.name}:",
            "    <<: *common",
            f"    image: {cls.image}",
            "    volumes:",
            f"      - ${{CONFIG_DIR}}/{cls.name}:/config",
        ])
