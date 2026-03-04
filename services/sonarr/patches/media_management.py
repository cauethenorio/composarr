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

    def is_applied(self) -> bool:
        config = self.target.client.get("/api/v3/config/mediamanagement").json()
        return (
            config.get("copyUsingHardlinks") is True
            and config.get("importExtraFiles") is True
        )

    def apply(self) -> None:
        config = self.target.client.get("/api/v3/config/mediamanagement").json()
        config["copyUsingHardlinks"] = True
        config["importExtraFiles"] = True
        config["extraFileExtensions"] = "srt,nfo,sub,idx,ass,ssa"
        self.target.client.put(
            f"/api/v3/config/mediamanagement/{config['id']}", json=config
        )
