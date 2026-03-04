"""Prowlarr app profile patch — minimum seeders for public trackers."""

from __future__ import annotations

from ...base import Patch
from ..service import ProwlarrService


class SetAppProfile(Patch):
    key = "app_profile"
    name = "App Profile"
    description = "Set minimum seeders filter for public trackers"
    target_class = ProwlarrService
    mandatory = True

    target: ProwlarrService

    PROFILE_NAME = "Public Trackers"
    MIN_SEEDERS = 25

    def is_applied(self) -> bool:
        profiles = self.target.client.list_items("appprofile")
        return any(p["name"] == self.PROFILE_NAME for p in profiles)

    def apply(self) -> None:
        if self.is_applied():
            return
        self.target.client.create_item(
            "appprofile",
            {
                "name": self.PROFILE_NAME,
                "enableRss": True,
                "enableInteractiveSearch": True,
                "enableAutomaticSearch": True,
                "minimumSeeders": self.MIN_SEEDERS,
            },
        )
