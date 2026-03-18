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
    # Full /data access needed for hardlinks between /data/torrents and /data/media
    # https://trash-guides.info/File-and-Folder-Structure/Hardlinks-and-Instant-Moves/
    media_volumes = ["${DATA_DIR}:/data"]
    host_dirs = ["media/movies"]

    root_folder = "/data/media/movies"
