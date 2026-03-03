"""qBittorrent categories patch."""

from __future__ import annotations

from ...base import Patch


class SetCategories(Patch):
    key = "categories"
    name = "Categories"
    description = "Download categories for arr apps (auto-managed)"
    target = "qbittorrent"
    mandatory = True

    _categories = [
        {"name": "radarr", "save_path": "/data/downloads/torrents/radarr/"},
        {"name": "sonarr", "save_path": "/data/downloads/torrents/sonarr/"},
    ]

    def is_applied(self) -> bool:
        existing = self.client.get("/api/v2/torrents/categories").json()
        return all(cat["name"] in existing for cat in self._categories)

    def apply(self) -> None:
        existing = self.client.get("/api/v2/torrents/categories").json()
        for cat in self._categories:
            if cat["name"] not in existing:
                self.client.post(
                    "/api/v2/torrents/createCategory",
                    data={"category": cat["name"], "savePath": cat["save_path"]},
                )
