"""Prowlarr authentication patch — sets forms auth with shared credentials."""

from __future__ import annotations

from ...base import Patch
from ..service import ProwlarrService


class SetCredentials(Patch):
    key = "auth"
    name = "Authentication"
    description = "Set admin credentials for web UI"
    target_class = ProwlarrService
    mandatory = True

    target: ProwlarrService

    def is_applied(self) -> bool:
        config = self.target.client.get_config("host")
        return config.get("authenticationMethod") != "none"

    def apply(self) -> None:
        username = self.auth["username"]
        password = self.auth["password"]
        self.target.client.update_config(
            "host",
            {
                "authenticationMethod": "forms",
                "authenticationRequired": "enabled",
                "username": username,
                "password": password,
                "passwordConfirmation": password,
            },
        )
