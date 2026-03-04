"""Sonarr Jellyfin notification patch — triggers library scan on import/rename."""

from __future__ import annotations

from ... import jellyfin
from ...base import Patch
from ...jellyfin.service import JellyfinService
from ..service import SonarrService


class SetJellyfinNotification(Patch):
    key = "jellyfin_notification"
    name = "Jellyfin Notification"
    description = "Notify Jellyfin on import and rename"
    target_class = SonarrService

    def __init__(self, *args, jellyfin: JellyfinService, **kwargs):
        super().__init__(*args, **kwargs)
        self.jellyfin = jellyfin

    def is_applied(self) -> bool:
        existing = self.target.client.get("/api/v3/notification").json()
        return any(n.get("implementation") == "MediaBrowser" for n in existing)

    def apply(self) -> None:
        if self.is_applied():
            return

        # Get a Jellyfin API key for Sonarr to use
        jf_client = self.jellyfin.client
        jf_client.post("/Auth/Keys", params={"app": "Sonarr"})
        keys_resp = jf_client.get("/Auth/Keys")
        api_key = None
        if keys_resp.status_code == 200:
            for key_info in keys_resp.json().get("Items", []):
                if key_info.get("AppName") == "Sonarr":
                    api_key = key_info.get("AccessToken")
                    break

        if not api_key:
            raise RuntimeError("Could not create Jellyfin API key for Sonarr")

        self.target.client.post(
            "/api/v3/notification",
            json={
                "name": "Jellyfin",
                "implementation": "MediaBrowser",
                "implementationName": "Emby / Jellyfin",
                "configContract": "MediaBrowserSettings",
                "onGrab": False,
                "onDownload": True,
                "onUpgrade": True,
                "onRename": True,
                "onSeriesDelete": True,
                "onEpisodeFileDelete": True,
                "fields": [
                    {"name": "host", "value": "jellyfin"},
                    {"name": "port", "value": jellyfin.port},
                    {"name": "useSsl", "value": False},
                    {"name": "apiKey", "value": api_key},
                    {"name": "sendNotifications", "value": True},
                    {"name": "updateLibrary", "value": True},
                ],
                "tags": [],
            },
        )
