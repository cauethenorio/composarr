"""Bazarr service — subtitle management."""

from __future__ import annotations


from ..base import BaseService
from .client import BazarrClient


class BazarrService(BaseService):
    name = "bazarr"
    display_name = "Bazarr"
    description = (
        "Automatically finds and downloads subtitles for your movies and shows"
    )
    image = "lscr.io/linuxserver/bazarr:1.5.6"
    port = 6767
    url = "https://www.bazarr.media"
    depends_on = ["sonarr"]
    # Restricted to /data/media — subtitle manager only needs library access
    # https://trash-guides.info/File-and-Folder-Structure/How-to-set-up/Docker/
    media_volumes = ["${MEDIA_DIR}/media:/data/media"]

    client: BazarrClient

    def create_client(self) -> BazarrClient:
        return BazarrClient(port=self.port, config_dir=self.env.config_dir)
