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

    target: RadarrService

    _desired_config = {
        "copyUsingHardlinks": True,
        "importExtraFiles": True,
        "extraFileExtensions": "srt,nfo,sub,idx,ass,ssa",
    }

    def is_applied(self) -> bool:
        config = self.target.client.get_config("mediamanagement")
        return all(config.get(k) == v for k, v in self._desired_config.items())

    def apply(self) -> None:
        self.target.client.update_config("mediamanagement", self._desired_config)
