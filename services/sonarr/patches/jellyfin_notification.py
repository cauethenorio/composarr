"""Sonarr Jellyfin notification patch — triggers library scan on import/rename."""

from __future__ import annotations

from ...base import Patch
from ...jellyfin.service import JellyfinService
from ..service import SonarrService


class SetJellyfinNotification(Patch):
    key = "jellyfin_notification"
    name = "Jellyfin Notification"
    description = "Notify Jellyfin on import and rename"
    target_class = SonarrService

    target: SonarrService

    def __init__(self, *args, jellyfin: JellyfinService, **kwargs):
        super().__init__(*args, **kwargs)
        self.jellyfin = jellyfin

    def is_applied(self) -> bool:
        existing = self.target.client.list_items("notification")
        return any(n.get("implementation") == "MediaBrowser" for n in existing)

    def apply(self) -> None:
        self.jellyfin.client.login(self.auth["username"], self.auth["password"])
        api_key = self.jellyfin.client.create_api_key("Sonarr")

        self.target.client.create_item(
            "notification",
            {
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
                    {"name": "port", "value": self.jellyfin.port},
                    {"name": "useSsl", "value": False},
                    {"name": "apiKey", "value": api_key},
                    {"name": "sendNotifications", "value": True},
                    {"name": "updateLibrary", "value": True},
                ],
                "tags": [],
            },
        )
