"""Sonarr media management patch — hardlinks, extras, repack handling."""

from __future__ import annotations

from ...base import Patch


class SetMediaManagement(Patch):
    key = "media_management"
    name = "Media Management"
    description = "Enable hardlinks, import extras, let Custom Formats handle repacks"
    target = "sonarr"
    mandatory = True

    def is_applied(self) -> bool:
        config = self.client.get("/api/v3/config/mediamanagement").json()
        return (
            config.get("copyUsingHardlinks") is True
            and config.get("importExtraFiles") is True
            and config.get("downloadPropersAndRepacks") == "doNotPrefer"
        )

    def apply(self) -> None:
        config = self.client.get("/api/v3/config/mediamanagement").json()
        config["downloadPropersAndRepacks"] = "doNotPrefer"
        config["copyUsingHardlinks"] = True
        config["importExtraFiles"] = True
        config["extraFileExtensions"] = "srt,nfo,sub,idx,ass,ssa"
        self.client.put(
            f"/api/v3/config/mediamanagement/{config['id']}", json=config
        )
