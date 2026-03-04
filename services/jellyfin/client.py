"""Specialized httpx client for Jellyfin."""

from __future__ import annotations


from services.base import BaseClient

_MEDIA_BROWSER_AUTH = (
    'MediaBrowser Client="composarr", Device="server", '
    'DeviceId="composarr-setup", Version="1.0"'
)


class JellyfinClient(BaseClient):
    def __init__(self, port: int):
        super().__init__(port=port, headers={"Authorization": _MEDIA_BROWSER_AUTH})

    def login(self, username: str, password: str) -> str | None:
        """Login and set token header. Returns token or None."""
        try:
            resp = self.post(
                "/Users/AuthenticateByName", json={"Username": username, "Pw": password}
            )
            if resp.status_code == 200:
                token = resp.json().get("AccessToken")
                if token:
                    self.headers["X-MediaBrowser-Token"] = token
                return token
        except Exception:
            pass
        return None

    def run_wizard(self, username: str, password: str) -> None:
        """Complete startup wizard and create admin user."""
        self.post(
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
        self.get("/Startup/User")
        self.post(
            "/Startup/User", json={"Name": username, "Password": password}
        ).raise_for_status()
        self.post(
            "/Startup/RemoteAccess",
            json={
                "EnableRemoteAccess": True,
                "EnableAutomaticPortMapping": False,
            },
        ).raise_for_status()
        self.post("/Startup/Complete").raise_for_status()

    def get_libraries(self) -> list:
        resp = self.get("/Library/VirtualFolders")
        resp.raise_for_status()
        return resp.json()

    def create_library(
        self, name: str, collection_type: str, paths: list[str], options: dict
    ) -> None:
        self.post(
            "/Library/VirtualFolders",
            params={
                "name": name,
                "collectionType": collection_type,
                "refreshLibrary": "false",
            },
            json={"LibraryOptions": options, "PathInfos": [{"Path": p} for p in paths]},
        ).raise_for_status()

    def create_api_key(self, app_name: str) -> str:
        """Create an API key for an external app. Returns the token."""
        self.post("/Auth/Keys", params={"app": app_name}).raise_for_status()
        resp = self.get("/Auth/Keys")
        resp.raise_for_status()
        for key in resp.json().get("Items", []):
            if key.get("AppName") == app_name:
                return key["AccessToken"]
        raise RuntimeError(f"Could not create Jellyfin API key for {app_name}")
