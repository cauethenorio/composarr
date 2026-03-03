"""Radarr service — movie management and automation."""

from __future__ import annotations

from ..base import BaseArrService, Patch


class RadarrService(BaseArrService):
    name = "radarr"
    display_name = "Radarr"
    description = "Finds and downloads movies automatically in the quality you want"
    image = "lscr.io/linuxserver/radarr:6.0.4"
    port = 7878
    url = "https://radarr.video"
    depends_on = ["qbittorrent"]
    needs_media = True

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
