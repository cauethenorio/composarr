"""Bazarr -> Sonarr connection patch."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from ...base import Patch
from ._helpers import bazarr_settings


class ConnectSonarr(Patch[bool]):
    key = "connect_sonarr"
    name = "Sonarr Connection"
    description = "Wire Bazarr to Sonarr for TV show subtitles"
    type = "bool"
    default = True
    depends_on = {"sonarr"}
    hidden = True
    guide_url = "https://wiki.bazarr.media/Getting-Started/Setup-Guide/"

    def push(self) -> None:
        api_key = self._read_provider_api_key()
        bazarr_settings(
            self.client,
            **{
                "settings-general-use_sonarr": "True",
                "settings-sonarr-ip": "sonarr",
                "settings-sonarr-port": "8989",
                "settings-sonarr-base_url": "/",
                "settings-sonarr-ssl": "False",
                "settings-sonarr-apikey": api_key or "",
                "settings-sonarr-full_update": "Daily",
            },
        )

    def _read_provider_api_key(self) -> str | None:
        config_path = self.infra.config_dir / "sonarr" / "config.xml"
        if not config_path.exists():
            return None
        tree = ET.parse(config_path)
        key_el = tree.find("ApiKey")
        return key_el.text if key_el is not None else None
