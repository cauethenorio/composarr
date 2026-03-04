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

    def __init__(self, *args, sonarr: SonarrService, **kwargs):
        super().__init__(*args, **kwargs)
        self.sonarr = sonarr

    def is_applied(self) -> bool:
        resp = self.target.client.get("/api/system/settings")
        settings = resp.json()
        general = settings.get("general", {})
        return general.get("use_sonarr") is True

    def apply(self) -> None:
        api_key = self._read_sonarr_api_key()
        self.target.client.post(
            "/api/system/settings",
            data={
                "settings-general-use_sonarr": "True",
                "settings-sonarr-ip": "sonarr",
                "settings-sonarr-port": "8989",
                "settings-sonarr-base_url": "/",
                "settings-sonarr-ssl": "False",
                "settings-sonarr-apikey": api_key or "",
                "settings-sonarr-full_update": "Daily",
            },
        )

    def _read_sonarr_api_key(self) -> str | None:
        return self.sonarr.read_api_key()
