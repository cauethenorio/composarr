"""qBittorrent service — torrent download client."""

from __future__ import annotations

import httpx

from ..base import BaseService, Patch
from .patches import (
    SetAuth,
    SetBitTorrentPrefs,
    SetCategories,
    SetConnectionPrefs,
    SetDownloadPrefs,
    SetSavePath,
    SetSpeedPrefs,
    SetTempPath,
)


class QBittorrentService(BaseService):
    name = "qbittorrent"
    display_name = "qBittorrent"
    description = "Downloads files from the internet when requested by other services"
    image = "lscr.io/linuxserver/qbittorrent:5.1.4"
    port = 8080
    url = "https://www.qbittorrent.org"
    depends_on = []
    needs_media = True

    def create_client(self) -> httpx.Client:
        """qBittorrent uses cookie auth — return bare client."""
        return httpx.Client(base_url=self.base_url)

    def authenticate(self, client: httpx.Client, auth: dict[str, str]) -> bool:
        """Cookie auth — POST login and let httpx store the session cookie."""
        username = auth.get("username", "admin")
        password = auth.get("password", "")
        try:
            resp = client.post(
                "/api/v2/auth/login",
                data={"username": username, "password": password},
            )
            return resp.text.strip() == "Ok."
        except Exception:
            return False

    def read_api_key(self) -> str | None:
        """qBittorrent doesn't use API keys."""
        return "__cookie_auth__"

    @classmethod
    def patches(cls) -> list[type[Patch]]:
        return [
            SetAuth,
            SetSavePath,
            SetTempPath,
            SetDownloadPrefs,
            SetConnectionPrefs,
            SetBitTorrentPrefs,
            SetSpeedPrefs,
            SetCategories,
        ]
