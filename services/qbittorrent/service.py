"""qBittorrent service — torrent download client."""

from __future__ import annotations

import httpx

from ..base import BaseService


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
    media_volumes = ["${MEDIA_DIR}/torrents:/data/torrents"]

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
