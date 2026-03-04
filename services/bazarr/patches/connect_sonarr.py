"""Bazarr -> Sonarr connection patch."""

from __future__ import annotations

from ...base import Patch
from ...sonarr.service import SonarrService
from ..service import BazarrService


class ConnectSonarr(Patch):
    key = "connect_sonarr"
    name = "Sonarr Connection"
    description = "Connect to Sonarr for TV show subtitles"
    target_class = BazarrService
    mandatory = True

    target: BazarrService

    def __init__(self, *args, sonarr: SonarrService, **kwargs):
        super().__init__(*args, **kwargs)
        self.sonarr = sonarr

    def is_applied(self) -> bool:
        settings = self.target.client.get_settings()
        general = settings.get("general", {})
        return general.get("use_sonarr") is True

    def apply(self) -> None:
        api_key = self.sonarr.client.read_api_key()
        self.target.client.update_settings(
            {
                "settings-general-use_sonarr": True,
                "settings-sonarr-ip": "sonarr",
                "settings-sonarr-port": self.sonarr.port,
                "settings-sonarr-base_url": "/",
                "settings-sonarr-ssl": False,
                "settings-sonarr-apikey": api_key,
                "settings-sonarr-full_update": "Daily",
            }
        )
