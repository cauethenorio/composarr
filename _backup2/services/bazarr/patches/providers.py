"""Bazarr subtitle providers patch."""

from __future__ import annotations

import json

from ...base import Patch
from ._helpers import bazarr_settings


class SetProviders(Patch[bool]):
    key = "providers"
    name = "Subtitle Providers"
    description = "Free subtitle providers enabled by default"
    type = "bool"
    default = True
    hidden = True
    guide_url = "https://trash-guides.info/Bazarr/Setup-Guide/"

    _DEFAULT_PROVIDERS = ["gestdown", "podnapisi", "opensubtitlescom"]

    def push(self) -> None:
        providers = json.dumps(self._DEFAULT_PROVIDERS)
        bazarr_settings(
            self.client,
            **{"settings-general-enabled_providers": providers},
        )
