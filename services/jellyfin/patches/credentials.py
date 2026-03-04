"""Jellyfin credentials patch — runs startup wizard and creates admin user."""

from __future__ import annotations

from ...base import Patch
from ..service import JellyfinService


class SetCredentials(Patch):
    key = "credentials"
    name = "Credentials"
    description = "Create admin user and enable remote access"
    target_class = JellyfinService
    mandatory = True

    def is_applied(self) -> bool:
        resp = self.target.client.post(
            "/Users/AuthenticateByName",
            json={
                "Username": self.auth["username"],
                "Pw": self.auth["password"],
            },
        )
        return resp.status_code == 200

    def apply(self) -> None:
        self.target.client.post(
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
        self.target.client.get("/Startup/User")
        self.target.client.post(
            "/Startup/User",
            json={
                "Name": self.auth["username"],
                "Password": self.auth["password"],
            },
        ).raise_for_status()
        self.target.client.post(
            "/Startup/RemoteAccess",
            json={
                "EnableRemoteAccess": True,
                "EnableAutomaticPortMapping": False,
            },
        ).raise_for_status()
        self.target.client.post("/Startup/Complete").raise_for_status()
