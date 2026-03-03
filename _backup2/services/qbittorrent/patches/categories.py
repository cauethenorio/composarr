"""qBittorrent categories patch."""

from __future__ import annotations

from ...base import Patch


class SetCategories(Patch[list]):
    key = "categories"
    name = "Categories"
    description = "Download categories for arr apps (auto-managed)"
    type = "list"
    default = [
        {"name": "radarr", "save_path": "/data/downloads/torrents/radarr/"},
        {"name": "sonarr", "save_path": "/data/downloads/torrents/sonarr/"},
    ]
    hidden = True

    @property
    def current(self) -> list[dict]:
        resp = self.client.get("/api/v2/torrents/categories").json()
        return [
            {"name": name, "save_path": info.get("savePath", "")}
            for name, info in resp.items()
        ]

    def push(self) -> None:
        existing = self.client.get("/api/v2/torrents/categories").json()
        for cat in self.desired:
            if cat["name"] not in existing:
                self.client.post(
                    "/api/v2/torrents/createCategory",
                    data={"category": cat["name"], "savePath": cat["save_path"]},
                )
