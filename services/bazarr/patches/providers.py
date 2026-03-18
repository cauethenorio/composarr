"""Bazarr subtitle providers patch — enables free subtitle sources."""

from __future__ import annotations

import json

from ...base import Patch
from ..service import BazarrService


class SetProviders(Patch):
    key = "providers"
    name = "Subtitle Providers"
    description = "Enable free subtitle providers"
    target_class = BazarrService
    mandatory = True

    target: BazarrService
    default_providers = ["gestdown", "podnapisi", "opensubtitlescom", "yifysubtitles"]

    def is_applied(self) -> bool:
        settings = self.target.client.get_settings()
        general = settings.get("general", {})
        enabled = general.get("enabled_providers")
        if not enabled:
            return False
        if isinstance(enabled, str):
            try:
                enabled = json.loads(enabled)
            except (json.JSONDecodeError, TypeError):
                return False
        return all(p in enabled for p in self.default_providers)

    def apply(self) -> None:
        self.target.client.update_settings(
            {
                "settings-general-enabled_providers": [
                    ",".join(self.default_providers),
                    *self.default_providers,
                ],
            }
        )
