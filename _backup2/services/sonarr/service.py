"""Sonarr service — TV show management and automation."""

from __future__ import annotations

from ..base import BaseArrService, Patch


class SonarrService(BaseArrService):
    name = "sonarr"
    display_name = "Sonarr"
    description = "Finds and downloads TV shows automatically, keeping up with new episodes"
    image = "lscr.io/linuxserver/sonarr:4.0.16"
    port = 8989
    url = "https://sonarr.tv"
    depends_on = ["qbittorrent"]
    needs_media = True
    api_version = "v3"

    @classmethod
    def patches(cls) -> list[type[Patch]]:
        from .patches import (
            SetAuth,
            SetRootFolders,
            SetDownloadClient,
            SetNaming,
            SetQualityDefs,
            SetMediaManagement,
            SetJellyfinNotification,
        )

        return [
            SetAuth,
            SetRootFolders,
            SetDownloadClient,
            SetNaming,
            SetQualityDefs,
            SetMediaManagement,
            SetJellyfinNotification,
        ]
