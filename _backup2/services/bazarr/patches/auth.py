"""Bazarr authentication patch."""

from __future__ import annotations

import hashlib

from ...base import Patch
from ._helpers import bazarr_settings


class SetAuth(Patch[bool]):
    key = "auth"
    name = "Authentication"
    description = "Admin credentials for web UI"
    type = "bool"
    default = True
    hidden = True
    guide_url = "https://wiki.bazarr.media/Getting-Started/Setup-Guide/"

    def push(self) -> None:
        username = self.shared_auth["username"]
        password = self.shared_auth["password"]
        pw_hash = hashlib.md5(password.encode()).hexdigest()
        bazarr_settings(
            self.client,
            **{
                "settings-auth-type": "form",
                "settings-auth-username": username,
                "settings-auth-password": pw_hash,
            },
        )
