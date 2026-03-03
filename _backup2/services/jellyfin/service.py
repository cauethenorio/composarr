"""Jellyfin service — personal media server."""

from __future__ import annotations

import httpx

from ..base import BaseService, Patch


_MEDIA_BROWSER_AUTH = (
    'MediaBrowser Client="composarr", Device="server", '
    'DeviceId="composarr-setup", Version="1.0"'
)


class JellyfinService(BaseService):
    name = "jellyfin"
    display_name = "Jellyfin"
    description = "Watch your movies and shows from any device — like a personal Netflix"
    image = "lscr.io/linuxserver/jellyfin:10.11.6"
    port = 8096
    url = "https://jellyfin.org"
    depends_on = []
    needs_media = True

    @classmethod
    def patches(cls) -> list[type[Patch]]:
        from .patches import SetLibraries

        return [SetLibraries]

    def create_client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": _MEDIA_BROWSER_AUTH},
        )

    def authenticate(self, client: httpx.Client, auth: dict[str, str]) -> bool:
        """Complete startup wizard if needed, then authenticate for API token."""
        username = auth.get("username", "admin")
        password = auth.get("password", "")

        # Check if wizard is already done by trying to authenticate
        token = self._try_login(client, username, password)
        if token:
            client.headers["X-MediaBrowser-Token"] = token
            return True

        # Run startup wizard
        self._run_wizard(client, username, password)

        # Now authenticate
        token = self._try_login(client, username, password)
        if token:
            client.headers["X-MediaBrowser-Token"] = token
            return True

        return False

    def _run_wizard(
        self, client: httpx.Client, username: str, password: str
    ) -> None:
        client.post(
            "/Startup/Configuration",
            json={
                "UICulture": "en-US",
                "MetadataCountryCode": "US",
                "PreferredMetadataLanguage": "en",
            },
        )
        client.post(
            "/Startup/User",
            json={"Name": username, "Password": password},
        )
        client.post(
            "/Startup/RemoteAccess",
            json={
                "EnableRemoteAccess": True,
                "EnableAutomaticPortMapping": False,
            },
        )
        client.post("/Startup/Complete")

    def _try_login(
        self, client: httpx.Client, username: str, password: str
    ) -> str | None:
        try:
            resp = client.post(
                "/Users/AuthenticateByName",
                json={"Username": username, "Pw": password},
            )
            if resp.status_code == 200:
                return resp.json().get("AccessToken")
        except Exception:
            pass
        return None
