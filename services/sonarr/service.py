"""Sonarr service — TV show management and automation."""

from __future__ import annotations

from ..base import BaseArrService


class SonarrService(BaseArrService):
    name = "sonarr"
    display_name = "Sonarr"
    description = (
        "Finds and downloads TV shows automatically, keeping up with new episodes"
    )
    image = "lscr.io/linuxserver/sonarr:4.0.16"
    port = 8989
    url = "https://sonarr.tv"
    depends_on = ["qbittorrent"]
    # Full /data access needed for hardlinks between /data/torrents and /data/media
    # https://trash-guides.info/File-and-Folder-Structure/Hardlinks-and-Instant-Moves/
    media_volumes = ["${DATA_DIR}:/data"]
    host_dirs = ["media/tv"]

    root_folder = "/data/media/tv"
