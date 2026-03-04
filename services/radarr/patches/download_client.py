"""Radarr download client (qBittorrent) patch."""

from __future__ import annotations

from ...base import Patch
from ...qbittorrent.service import QBittorrentService
from ..service import RadarrService


class SetDownloadClient(Patch):
    key = "download_client"
    name = "qBittorrent"
    description = "Connect qBittorrent as download client"
    target_class = RadarrService

    def __init__(self, *args, qbittorrent: QBittorrentService, **kwargs):
        super().__init__(*args, **kwargs)
        self.qbittorrent = qbittorrent

    def is_applied(self) -> bool:
        existing = self.target.client.get("/api/v3/downloadclient").json()
        return any(c.get("implementation") == "QBittorrent" for c in existing)

    def apply(self) -> None:
        if self.is_applied():
            return
        self.target.client.post(
            "/api/v3/downloadclient",
            json={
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
                    {"name": "port", "value": 8080},
                    {"name": "useSsl", "value": False},
                    {"name": "urlBase", "value": ""},
                    {"name": "username", "value": self.auth["username"]},
                    {"name": "password", "value": self.auth["password"]},
                    # Category must match qBittorrent category name
                    # https://trash-guides.info/Downloaders/qBittorrent/How-to-add-categories/
                    {"name": "movieCategory", "value": "movies"},
                    {"name": "initialState", "value": 0},
                    {"name": "sequentialOrder", "value": False},
                    {"name": "firstAndLast", "value": False},
                    {"name": "contentLayout", "value": 0},
                ],
                "tags": [],
            },
        )
