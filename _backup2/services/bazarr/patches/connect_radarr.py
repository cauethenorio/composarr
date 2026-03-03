"""Bazarr -> Radarr connection patch."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from ...base import Patch
from ._helpers import bazarr_settings


class ConnectRadarr(Patch[bool]):
    key = "connect_radarr"
    name = "Radarr Connection"
    description = "Wire Bazarr to Radarr for movie subtitles"
    type = "bool"
    default = True
    depends_on = {"radarr"}
    hidden = True
    guide_url = "https://wiki.bazarr.media/Getting-Started/Setup-Guide/"

    def push(self) -> None:
        api_key = self._read_provider_api_key()
        bazarr_settings(
            self.client,
            **{
                "settings-general-use_radarr": "True",
                "settings-radarr-ip": "radarr",
                "settings-radarr-port": "7878",
                "settings-radarr-base_url": "/",
                "settings-radarr-ssl": "False",
                "settings-radarr-apikey": api_key or "",
                "settings-radarr-full_update": "Daily",
            },
        )

    def _read_provider_api_key(self) -> str | None:
        config_path = self.infra.config_dir / "radarr" / "config.xml"
        if not config_path.exists():
            return None
        tree = ET.parse(config_path)
        key_el = tree.find("ApiKey")
        return key_el.text if key_el is not None else None
