"""Specialized httpx client for qBittorrent."""

from __future__ import annotations

import json

from services.base import BaseClient


class QBittorrentClient(BaseClient):
    def __init__(self, port: int):
        super().__init__(port=port)

    def login(self, username: str, password: str) -> bool:
        try:
            resp = self.post(
                "/api/v2/auth/login", data={"username": username, "password": password}
            )
            return resp.text.strip() == "Ok."
        except Exception:
            return False

    def get_preferences(self) -> dict:
        resp = self.get("/api/v2/app/preferences")
        resp.raise_for_status()
        return resp.json()

    def set_preferences(self, prefs: dict) -> None:
        self.post(
            "/api/v2/app/setPreferences", data={"json": json.dumps(prefs)}
        ).raise_for_status()

    def get_categories(self) -> dict:
        resp = self.get("/api/v2/torrents/categories")
        resp.raise_for_status()
        return resp.json()

    def create_category(self, name: str, save_path: str) -> None:
        self.post(
            "/api/v2/torrents/createCategory",
            data={"category": name, "savePath": save_path},
        ).raise_for_status()
