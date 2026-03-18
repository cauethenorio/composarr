"""Specialized client for Jellyfin."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

import httpx

from services.base import BaseClient

if TYPE_CHECKING:
    from services.base import AuthCreds


class JellyfinClient(BaseClient):
    """
    https://api.jellyfin.org/
    """

    def __init__(self, port: int, auth: AuthCreds):
        super().__init__(port, auth)
        self.httpx_client_kwargs = {
            "base_url": f"http://localhost:{port}",
            "headers": {
                "Authorization": (
                    'MediaBrowser Client="composarr", Device="server", '
                    'DeviceId="composarr-setup", Version="1.0"'
                )
            },
        }
        self._http = httpx.Client(**self.httpx_client_kwargs)

    @property
    def http(self) -> httpx.Client:
        return self._http

    @contextmanager
    def authenticated(self):
        """Yield self with a fresh authenticated httpx.Client swapped in."""
        with httpx.Client(**self.httpx_client_kwargs) as http:
            resp = http.post(
                "/Users/AuthenticateByName",
                json={"Username": self.auth.username, "Pw": self.auth.password},
            )
            resp.raise_for_status()
            http.headers["X-MediaBrowser-Token"] = resp.json()["AccessToken"]
            prev = self._http
            self._http = http
            try:
                yield self
            finally:
                self._http = prev

    # -- Unauthenticated methods (use default _http) --

    def login(self, username: str, password: str) -> str | None:
        """Login attempt. Returns token or None. Does NOT mutate client state."""
        try:
            resp = self.http.post(
                "/Users/AuthenticateByName",
                json={"Username": username, "Pw": password},
            )
            if resp.status_code == 200:
                return resp.json().get("AccessToken")
        except Exception:
            pass
        return None

    def run_wizard(self, username: str, password: str) -> None:
        """Complete startup wizard and create admin user."""
        self.http.post(
            "/Startup/Configuration",
            json={
                "UICulture": "en-US",
                "MetadataCountryCode": "US",
                "PreferredMetadataLanguage": "en",
            },
        ).raise_for_status()
        # GET initializes the user manager and creates the default user in the
        # database. Without this, POST crashes with 500 because the server's
        # _userManager.Users.First() finds no users.
        self.http.get("/Startup/User")
        self.http.post(
            "/Startup/User", json={"Name": username, "Password": password}
        ).raise_for_status()
        self.http.post(
            "/Startup/RemoteAccess",
            json={
                "EnableRemoteAccess": True,
                "EnableAutomaticPortMapping": False,
            },
        ).raise_for_status()
        self.http.post("/Startup/Complete").raise_for_status()

    # -- Authenticated methods (need authenticated() context) --

    def get_libraries(self) -> list:
        resp = self.http.get("/Library/VirtualFolders")
        resp.raise_for_status()
        return resp.json()

    def create_library(
        self, name: str, collection_type: str, path: str, options: dict
    ) -> None:
        self.http.post(
            "/Library/VirtualFolders",
            params={
                "name": name,
                "collectionType": collection_type,
                "refreshLibrary": "true",
            },
            json={
                "LibraryOptions": {
                    **options,
                    "PathInfos": [{"Path": path}],
                }
            },
        ).raise_for_status()

    def create_api_key(self, app_name: str) -> str:
        """Create an API key for an external app. Returns the token."""
        self.http.post("/Auth/Keys", params={"app": app_name}).raise_for_status()
        resp = self.http.get("/Auth/Keys")
        resp.raise_for_status()
        for key in resp.json().get("Items", []):
            if key.get("AppName") == app_name:
                return key["AccessToken"]
        raise RuntimeError(f"Could not create Jellyfin API key for {app_name}")
