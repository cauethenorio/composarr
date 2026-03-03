"""Sonarr Jellyfin notification patch — triggers library scan on import/rename."""

from __future__ import annotations

from ...base import Patch


class SetJellyfinNotification(Patch):
    key = "jellyfin_notification"
    name = "Jellyfin Notification"
    description = "Notifies Jellyfin to scan library on import/rename"
    target = "sonarr"
    depends_on = {"jellyfin"}

    def is_applied(self) -> bool:
        existing = self.client.get("/api/v3/notification").json()
        return any(n.get("implementation") == "MediaBrowser" for n in existing)

    def apply(self) -> None:
        if self.is_applied():
            return

        # Get a Jellyfin API key for Sonarr to use
        jf_service = self.services["jellyfin"]
        jf_client = jf_service.client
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

        self.client.post(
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
                    {"name": "port", "value": 8096},
                    {"name": "useSsl", "value": False},
                    {"name": "apiKey", "value": api_key},
                    {"name": "sendNotifications", "value": True},
                    {"name": "updateLibrary", "value": True},
                ],
                "tags": [],
            },
        )
