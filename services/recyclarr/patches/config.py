"""Recyclarr config patch — generate recyclarr.yml with Sonarr/Radarr connections."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import yaml

from ...base import Patch


_SONARR_CONFIG = {
    "base_url": "http://sonarr:8989",
    "delete_old_custom_formats": True,
    "quality_definition": {"type": "series"},
    "quality_profiles": [
        {
            "trash_id": "bef99584217af744e404220a62571e16",
            "reset_unmatched_scores": {"enabled": True},
        },
    ],
}

_RADARR_CONFIG = {
    "base_url": "http://radarr:7878",
    "delete_old_custom_formats": True,
    "quality_definition": {"type": "movie"},
    "quality_profiles": [
        {
            "trash_id": "d1d67249d3890e49bc12e275d989a7e9",
            "reset_unmatched_scores": {"enabled": True},
        },
    ],
}


class SetConfig(Patch):
    key = "config"
    name = "Recyclarr Config"
    description = "Generate recyclarr.yml with Sonarr/Radarr connections and TRaSH quality profiles"
    target = "recyclarr"
    depends_on = {"sonarr", "radarr"}
    mandatory = True

    def _config_path(self):
        return self.env.config_dir / "recyclarr" / "recyclarr.yml"

    def _read_api_key(self, service_name: str) -> str | None:
        config_path = self.env.config_dir / service_name / "config.xml"
        if not config_path.exists():
            return None
        try:
            tree = ET.parse(config_path)
            key_el = tree.find("ApiKey")
            if key_el is None or not key_el.text:
                return None
            return key_el.text
        except ET.ParseError:
            return None

    def is_applied(self) -> bool:
        return self._config_path().exists()

    def apply(self) -> None:
        sonarr_key = self._read_api_key("sonarr")
        radarr_key = self._read_api_key("radarr")

        config: dict = {}

        if sonarr_key:
            config["sonarr"] = {
                "main": {**_SONARR_CONFIG, "api_key": sonarr_key},
            }

        if radarr_key:
            config["radarr"] = {
                "main": {**_RADARR_CONFIG, "api_key": radarr_key},
            }

        path = self._config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.dump(config, default_flow_style=False, sort_keys=False))
