"""Radarr media management patch."""

from __future__ import annotations

from ...base import Patch


class SetMediaManagement(Patch):
    key = "media_management"
    name = "Media Management"
    description = "Enable hardlinks, import extras, let Custom Formats handle repacks"
    target = "radarr"
    mandatory = True

    _desired_config = {
        "downloadPropersAndRepacks": "doNotPrefer",
        "copyUsingHardlinks": True,
        "importExtraFiles": True,
        "extraFileExtensions": "srt,nfo,sub,idx,ass,ssa",
    }

    def is_applied(self) -> bool:
        config = self.client.get("/api/v3/config/mediamanagement").json()
        return all(config.get(k) == v for k, v in self._desired_config.items())

    def apply(self) -> None:
        config = self.client.get("/api/v3/config/mediamanagement").json()
        config.update(self._desired_config)
        self.client.put(
            f"/api/v3/config/mediamanagement/{config['id']}", json=config
        )
