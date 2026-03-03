"""Sonarr authentication patch — sets forms auth with shared credentials."""

from __future__ import annotations

from ...base import Patch
from ..service import SonarrService


class SetAuth(Patch):
    key = "auth"
    name = "Authentication"
    description = "Admin credentials for web UI"
    target = SonarrService
    mandatory = True

    def is_applied(self) -> bool:
        config = self.client.get("/api/v3/config/host").json()
        return config.get("authenticationMethod") != "none"

    def apply(self) -> None:
        username = self.auth["username"]
        password = self.auth["password"]
        config = self.client.get("/api/v3/config/host").json()
        config["authenticationMethod"] = "forms"
        config["authenticationRequired"] = "enabled"
        config["username"] = username
        config["password"] = password
        config["passwordConfirmation"] = password
        self.client.put(
            f"/api/v3/config/host/{config['id']}", json=config
        )
