"""Radarr media management patch — hardlinks and extras."""

from __future__ import annotations

from ...base import Patch
from ..service import RadarrService


class SetMediaManagement(Patch):
    key = "media_management"
    name = "Media Management"
    description = "Enable hardlinks and import extra files"
    target_class = RadarrService
    mandatory = True

    _desired_config = {
        "copyUsingHardlinks": True,
        "importExtraFiles": True,
        "extraFileExtensions": "srt,nfo,sub,idx,ass,ssa",
    }

    def is_applied(self) -> bool:
        config = self.target.client.get("/api/v3/config/mediamanagement").json()
        return all(config.get(k) == v for k, v in self._desired_config.items())

    def apply(self) -> None:
        config = self.target.client.get("/api/v3/config/mediamanagement").json()
        config.update(self._desired_config)
        self.target.client.put(
            f"/api/v3/config/mediamanagement/{config['id']}", json=config
        )
