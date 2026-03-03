"""Sonarr media management patch — hardlinks and extras."""

from __future__ import annotations

from ...base import Patch


class SetMediaManagement(Patch):
    key = "media_management"
    name = "Media Management"
    description = "Enable hardlinks and import extra files (subtitles, nfo)"
    target = "sonarr"
    mandatory = True

    def is_applied(self) -> bool:
        config = self.client.get("/api/v3/config/mediamanagement").json()
        return (
            config.get("copyUsingHardlinks") is True
            and config.get("importExtraFiles") is True
        )

    def apply(self) -> None:
        config = self.client.get("/api/v3/config/mediamanagement").json()
        config["copyUsingHardlinks"] = True
        config["importExtraFiles"] = True
        config["extraFileExtensions"] = "srt,nfo,sub,idx,ass,ssa"
        self.client.put(
            f"/api/v3/config/mediamanagement/{config['id']}", json=config
        )
