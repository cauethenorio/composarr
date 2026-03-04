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

    target: JellyfinService

    def is_applied(self) -> bool:
        token = self.target.client.login(
            self.auth["username"],
            self.auth["password"],
        )
        return token is not None

    def apply(self) -> None:
        self.target.client.run_wizard(self.auth["username"], self.auth["password"])
        self.target.client.login(self.auth["username"], self.auth["password"])
