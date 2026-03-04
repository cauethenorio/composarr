"""Sonarr download client patch — registers qBittorrent."""

from __future__ import annotations

from ...base import Patch
from ...qbittorrent.service import QBittorrentService
from ..service import SonarrService


class SetDownloadClient(Patch):
    key = "download_client"
    name = "qBittorrent"
    description = "Connect qBittorrent as download client"
    target_class = SonarrService

    target: SonarrService

    def __init__(self, *args, qbittorrent: QBittorrentService, **kwargs):
        super().__init__(*args, **kwargs)
        self.qbittorrent = qbittorrent

    def is_applied(self) -> bool:
        existing = self.target.client.list_items("downloadclient")
        return any(c.get("implementation") == "QBittorrent" for c in existing)

    def apply(self) -> None:
        if self.is_applied():
            return

        self.target.client.create_item(
            "downloadclient",
            {
                "enable": True,
                "protocol": "torrent",
                "priority": 1,
                "removeCompletedDownloads": True,
                "removeFailedDownloads": True,
                "name": "qBittorrent",
                "implementation": "QBittorrent",
                "configContract": "QBittorrentSettings",
                "fields": [
                    {"name": "host", "value": "qbittorrent"},
                    {"name": "port", "value": self.qbittorrent.port},
                    {"name": "useSsl", "value": False},
                    {"name": "urlBase", "value": ""},
                    {"name": "username", "value": self.auth["username"]},
                    {"name": "password", "value": self.auth["password"]},
                    # Category must match qBittorrent category name
                    # https://trash-guides.info/Downloaders/qBittorrent/How-to-add-categories/
                    {"name": "tvCategory", "value": "tv"},
                    {"name": "initialState", "value": 0},
                    {"name": "sequentialOrder", "value": False},
                    {"name": "firstAndLast", "value": False},
                    {"name": "contentLayout", "value": 0},
                ],
                "tags": [],
            },
        ).raise_for_status()
