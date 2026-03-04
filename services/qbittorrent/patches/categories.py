"""qBittorrent categories patch.

Categories use media-type names (tv, movies) matching TRaSH conventions.
https://trash-guides.info/Downloaders/qBittorrent/How-to-add-categories/
"""

from __future__ import annotations

from ...base import Patch
from ..service import QBittorrentService


class SetCategories(Patch):
    key = "categories"
    name = "Categories"
    description = "Create download categories for arr apps"
    target_class = QBittorrentService
    mandatory = True

    _categories = [
        {"name": "movies", "save_path": "/data/torrents/movies/"},
        {"name": "tv", "save_path": "/data/torrents/tv/"},
    ]

    def is_applied(self) -> bool:
        existing = self.target.client.get("/api/v2/torrents/categories").json()
        return all(cat["name"] in existing for cat in self._categories)

    def apply(self) -> None:
        existing = self.target.client.get("/api/v2/torrents/categories").json()
        for cat in self._categories:
            if cat["name"] not in existing:
                self.target.client.post(
                    "/api/v2/torrents/createCategory",
                    data={"category": cat["name"], "savePath": cat["save_path"]},
                )
