"""Bazarr authentication patch — sets forms auth with shared credentials."""

from __future__ import annotations

from ...base import Patch
from ..service import BazarrService


class SetCredentials(Patch):
    key = "auth"
    name = "Authentication"
    description = "Set admin credentials for web UI"
    target_class = BazarrService
    mandatory = True

    target: BazarrService

    def is_applied(self) -> bool:
        settings = self.target.client.get_settings()
        auth = settings.get("auth", {})
        return auth.get("type") == "form"

    def apply(self) -> None:
        self.target.client.update_settings(
            {
                "settings-auth-type": "form",
                "settings-auth-username": self.auth.username,
                "settings-auth-password": self.auth.password,
            }
        )
