"""Bazarr -> Sonarr connection patch."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from ...base import Patch


class ConnectSonarr(Patch):
    key = "connect_sonarr"
    name = "Sonarr Connection"
    description = "Wire Bazarr to Sonarr for TV show subtitles"
    target = "bazarr"
    depends_on = {"sonarr"}
    mandatory = True

    def is_applied(self) -> bool:
        resp = self.client.get("/api/system/settings")
        settings = resp.json()
        general = settings.get("general", {})
        return general.get("use_sonarr") is True

    def apply(self) -> None:
        api_key = self._read_sonarr_api_key()
        self.client.post(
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
        config_path = self.env.config_dir / "sonarr" / "config.xml"
        if not config_path.exists():
            return None
        try:
            tree = ET.parse(config_path)
            key_el = tree.find("ApiKey")
            return key_el.text if key_el is not None else None
        except ET.ParseError:
            return None
