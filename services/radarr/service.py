"""Radarr service — movie management and automation."""

from __future__ import annotations

from ..base import BaseArrService


class RadarrService(BaseArrService):
    name = "radarr"
    display_name = "Radarr"
    description = "Finds and downloads movies automatically in the quality you want"
    image = "lscr.io/linuxserver/radarr:6.0.4"
    port = 7878
    url = "https://radarr.video"
    depends_on = ["qbittorrent"]
    needs_media = True
    api_version = "v3"
