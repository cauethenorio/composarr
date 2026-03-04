"""Bazarr -> Radarr connection patch."""

from __future__ import annotations

from ...base import Patch
from ...radarr.service import RadarrService
from ..service import BazarrService


class ConnectRadarr(Patch):
    key = "connect_radarr"
    name = "Radarr Connection"
    description = "Connect to Radarr for movie subtitles"
    target_class = BazarrService
    mandatory = True

    target: BazarrService

    def __init__(self, *args, radarr: RadarrService, **kwargs):
        super().__init__(*args, **kwargs)
        self.radarr = radarr

    def is_applied(self) -> bool:
        settings = self.target.client.get_settings()
        general = settings.get("general", {})
        return general.get("use_radarr") is True

    def apply(self) -> None:
        api_key = self.radarr.client.read_api_key()
        self.target.client.update_settings(
            {
                "settings-general-use_radarr": True,
                "settings-radarr-ip": "radarr",
                "settings-radarr-port": self.radarr.port,
                "settings-radarr-base_url": "/",
                "settings-radarr-ssl": False,
                "settings-radarr-apikey": api_key or "",
                "settings-radarr-full_update": "Daily",
            }
        )
