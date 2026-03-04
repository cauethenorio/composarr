"""Sonarr media management patch — hardlinks and extras."""

from __future__ import annotations

from ...base import Patch
from ..service import SonarrService


class SetMediaManagement(Patch):
    key = "media_management"
    name = "Media Management"
    description = "Enable hardlinks and import extra files"
    target_class = SonarrService
    mandatory = True

    target: SonarrService

    def is_applied(self) -> bool:
        config = self.target.client.get_config("mediamanagement")
        return (
            config.get("copyUsingHardlinks") is True
            and config.get("importExtraFiles") is True
        )

    def apply(self) -> None:
        self.target.client.update_config(
            "mediamanagement",
            {
                "copyUsingHardlinks": True,
                "importExtraFiles": True,
                "extraFileExtensions": "srt,nfo,sub,idx,ass,ssa",
            },
        )
