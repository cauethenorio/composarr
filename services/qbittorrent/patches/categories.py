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

    target: QBittorrentService

    _categories = [
        {"name": "movies", "save_path": "/data/torrents/movies/"},
        {"name": "tv", "save_path": "/data/torrents/tv/"},
    ]

    def is_applied(self) -> bool:
        existing = self.target.client.get_categories()
        return all(cat["name"] in existing for cat in self._categories)

    def apply(self) -> None:
        existing = self.target.client.get_categories()
        for cat in self._categories:
            if cat["name"] not in existing:
                self.target.client.create_category(cat["name"], cat["save_path"])
