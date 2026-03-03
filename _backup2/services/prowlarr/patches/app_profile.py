"""Prowlarr app profile patch — minimum seeders for public trackers."""

from __future__ import annotations

from ...base import Patch


class SetAppProfile(Patch[bool]):
    """Create a 'Public Trackers' app profile with higher minimum seeders."""

    key = "app_profile"
    name = "App Profile"
    description = "Minimum seeders filter for public trackers (rejects fakes)"
    type = "bool"
    default = True
    hidden = True
    guide_url = "https://trash-guides.info/Prowlarr/prowlarr-setup-limited-api/"
    api_version = "v1"

    PROFILE_NAME = "Public Trackers"
    MIN_SEEDERS = 25

    @property
    def current(self) -> int | None:
        profiles = self.client.get(f"/api/{self.api_version}/appprofile").json()
        for p in profiles:
            if p["name"] == self.PROFILE_NAME:
                return p["minimumSeeders"]
        return None

    def push(self) -> None:
        profiles = self.client.get(f"/api/{self.api_version}/appprofile").json()
        for p in profiles:
            if p["name"] == self.PROFILE_NAME:
                return  # already exists

        self.client.post(f"/api/{self.api_version}/appprofile", json={
            "name": self.PROFILE_NAME,
            "enableRss": True,
            "enableInteractiveSearch": True,
            "enableAutomaticSearch": True,
            "minimumSeeders": self.MIN_SEEDERS,
        })
