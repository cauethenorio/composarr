"""Bazarr subtitle providers patch — enables free subtitle sources."""

from __future__ import annotations

import json

from ...base import Patch
from ..service import BazarrService

_DEFAULT_PROVIDERS = ["gestdown", "podnapisi", "opensubtitlescom"]


class SetProviders(Patch):
    key = "providers"
    name = "Subtitle Providers"
    description = "Enable free subtitle providers"
    target_class = BazarrService
    mandatory = True

    def is_applied(self) -> bool:
        resp = self.target.client.get("/api/system/settings")
        settings = resp.json()
        general = settings.get("general", {})
        enabled = general.get("enabled_providers")
        if not enabled:
            return False
        if isinstance(enabled, str):
            try:
                enabled = json.loads(enabled)
            except (json.JSONDecodeError, TypeError):
                return False
        return all(p in enabled for p in _DEFAULT_PROVIDERS)

    def apply(self) -> None:
        self.target.client.post(
            "/api/system/settings",
            data={
                "settings-general-enabled_providers": json.dumps(
                    _DEFAULT_PROVIDERS
                ),
            },
        )
