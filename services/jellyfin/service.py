"""Jellyfin service — personal media server."""

from __future__ import annotations

from ..base import BaseService
from .client import JellyfinClient


class JellyfinService(BaseService):
    name = "jellyfin"
    display_name = "Jellyfin"
    description = (
        "Watch your movies and shows from any device — like a personal Netflix"
    )
    image = "lscr.io/linuxserver/jellyfin:10.11.6"
    port = 8096
    url = "https://jellyfin.org"
    depends_on = []
    # Restricted to /data/media — media server only needs library access
    # https://trash-guides.info/File-and-Folder-Structure/How-to-set-up/Docker/
    media_volumes = ["${DATA_DIR}/media:/data/media"]
    host_dirs = ["media"]

    # help patches to properly
    client: JellyfinClient

    def create_client(self) -> JellyfinClient:
        return JellyfinClient(port=self.port, auth=self.auth)
