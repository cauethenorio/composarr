"""Specialized client for qBittorrent."""

from __future__ import annotations

import json
from contextlib import contextmanager
from typing import TYPE_CHECKING

import httpx

from services.base import BaseClient

if TYPE_CHECKING:
    from services.base import AuthCreds


class QBittorrentClient(BaseClient):
    def __init__(self, port: int, auth: AuthCreds):
        super().__init__(port, auth)
        self._http = httpx.Client(base_url=f"http://localhost:{port}")

    @property
    def http(self) -> httpx.Client:
        return self._http

    @contextmanager
    def authenticated(self, username: str | None = None, password: str | None = None):
        creds = {
            "username": username if username else self.auth.username,
            "password": password if password else self.auth.password,
        }

        """Yield self with a fresh logged-in httpx.Client swapped in."""
        with httpx.Client(base_url=f"http://localhost:{self.port}") as http:
            resp = http.post("/api/v2/auth/login", data=creds)

            if resp.text.strip() != "Ok.":
                raise RuntimeError("qBittorrent login failed")

            prev = self._http
            self._http = http

            try:
                yield self
            finally:
                self._http = prev

    # -- Unauthenticated methods --

    def login(self, username: str, password: str) -> bool:
        """Login attempt on the default http client. Sets cookies on success."""
        try:
            resp = self.http.post(
                "/api/v2/auth/login",
                data={"username": username, "password": password},
            )
            return resp.text.strip() == "Ok."
        except Exception:
            return False

    # -- Authenticated methods --

    def get_preferences(self) -> dict:
        resp = self.http.get("/api/v2/app/preferences")
        resp.raise_for_status()
        return resp.json()

    def set_preferences(self, prefs: dict) -> None:
        self.http.post(
            "/api/v2/app/setPreferences", data={"json": json.dumps(prefs)}
        ).raise_for_status()

    def get_categories(self) -> dict:
        resp = self.http.get("/api/v2/torrents/categories")
        resp.raise_for_status()
        return resp.json()

    def create_category(self, name: str, save_path: str) -> None:
        self.http.post(
            "/api/v2/torrents/createCategory",
            data={"category": name, "savePath": save_path},
        ).raise_for_status()
