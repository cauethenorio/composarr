"""Bazarr authentication patch — sets forms auth with shared credentials."""

from __future__ import annotations

import hashlib

from ...base import Patch
from ..service import BazarrService


class SetAuth(Patch):
    key = "auth"
    name = "Authentication"
    description = "Set admin credentials for web UI"
    target_class = BazarrService
    mandatory = True

    def is_applied(self) -> bool:
        resp = self.target.client.get("/api/system/settings")
        settings = resp.json()
        auth = settings.get("auth", {})
        return auth.get("type") == "form"

    def apply(self) -> None:
        username = self.auth["username"]
        password = self.auth["password"]
        pw_hash = hashlib.md5(password.encode()).hexdigest()
        self.target.client.post(
            "/api/system/settings",
            data={
                "settings-auth-type": "form",
                "settings-auth-username": username,
                "settings-auth-password": pw_hash,
            },
        )
