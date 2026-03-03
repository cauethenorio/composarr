"""Bazarr -> Radarr connection patch."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from ...base import Patch


class ConnectRadarr(Patch):
    key = "connect_radarr"
    name = "Radarr Connection"
    description = "Wire Bazarr to Radarr for movie subtitles"
    target = "bazarr"
    depends_on = {"radarr"}
    mandatory = True

    def is_applied(self) -> bool:
        resp = self.client.get("/api/system/settings")
        settings = resp.json()
        general = settings.get("general", {})
        return general.get("use_radarr") is True

    def apply(self) -> None:
        api_key = self._read_radarr_api_key()
        self.client.post(
            "/api/system/settings",
            data={
                "settings-general-use_radarr": "True",
                "settings-radarr-ip": "radarr",
                "settings-radarr-port": "7878",
                "settings-radarr-base_url": "/",
                "settings-radarr-ssl": "False",
                "settings-radarr-apikey": api_key or "",
                "settings-radarr-full_update": "Daily",
            },
        )

    def _read_radarr_api_key(self) -> str | None:
        config_path = self.env.config_dir / "radarr" / "config.xml"
        if not config_path.exists():
            return None
        try:
            tree = ET.parse(config_path)
            key_el = tree.find("ApiKey")
            return key_el.text if key_el is not None else None
        except ET.ParseError:
            return None
