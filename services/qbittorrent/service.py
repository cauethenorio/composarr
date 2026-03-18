"""qBittorrent service — torrent download client."""

from __future__ import annotations

from ..base import BaseService
from .client import QBittorrentClient


class QBittorrentService(BaseService):
    name = "qbittorrent"
    display_name = "qBittorrent"
    description = "Downloads files from the internet when requested by other services"
    image = "lscr.io/linuxserver/qbittorrent:5.1.4"
    port = 8080
    url = "https://www.qbittorrent.org"
    depends_on = []
    # Restricted to /data/torrents — download client doesn't need media library access
    # https://trash-guides.info/File-and-Folder-Structure/How-to-set-up/Docker/
    media_volumes = ["${DATA_DIR}/torrents:/data/torrents"]
    host_dirs = ["torrents", "torrents/tv", "torrents/movies"]

    client: QBittorrentClient

    def create_client(self) -> QBittorrentClient:
        return QBittorrentClient(port=self.port, auth=self.auth)
