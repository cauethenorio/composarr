"""Recyclarr config patches — generate config files per service."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import yaml

from ...base import Patch


def _read_api_key(env, service_name: str) -> str | None:
    config_path = env.config_dir / service_name / "config.xml"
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


def _configs_dir(env):
    return env.config_dir / "recyclarr" / "configs"


class SyncSonarr(Patch):
    key = "sync_sonarr"
    name = "Sync Sonarr"
    description = "TRaSH quality profiles and custom formats for Sonarr"
    target = "recyclarr"
    depends_on = {"sonarr"}
    mandatory = True

    def _config_path(self):
        return _configs_dir(self.env) / "sonarr.yml"

    def is_applied(self) -> bool:
        path = self._config_path()
        if not path.exists():
            return False
        config = yaml.safe_load(path.read_text()) or {}
        sonarr = config.get("sonarr", {}).get("sonarr", {})
        return sonarr.get("api_key", "").lower() not in ("", "put your api key here")

    def apply(self) -> None:
        api_key = _read_api_key(self.env, "sonarr")
        if not api_key:
            return

        config = {
            "sonarr": {
                "sonarr": {
                    "base_url": "http://sonarr:8989",
                    "api_key": api_key,
                    "delete_old_custom_formats": True,
                    "quality_definition": {"type": "series"},
                    "quality_profiles": [
                        {
                            "trash_id": "bef99584217af744e404220a62571e16",
                            "reset_unmatched_scores": {"enabled": True},
                        },
                    ],
                    "media_naming": {
                        "series": "jellyfin-tvdb",
                        "season": "default",
                        "episodes": {
                            "rename": True,
                            "standard": "default",
                            "daily": "default",
                            "anime": "default",
                        },
                    },
                    "media_management": {
                        "propers_and_repacks": "do_not_prefer",
                    },
                },
            },
        }

        path = self._config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.dump(config, default_flow_style=False, sort_keys=False))


class SyncRadarr(Patch):
    key = "sync_radarr"
    name = "Sync Radarr"
    description = "TRaSH quality profiles and custom formats for Radarr"
    target = "recyclarr"
    depends_on = {"radarr"}
    mandatory = True

    def _config_path(self):
        return _configs_dir(self.env) / "radarr.yml"

    def is_applied(self) -> bool:
        path = self._config_path()
        if not path.exists():
            return False
        config = yaml.safe_load(path.read_text()) or {}
        radarr = config.get("radarr", {}).get("radarr", {})
        return radarr.get("api_key", "").lower() not in ("", "put your api key here")

    def apply(self) -> None:
        api_key = _read_api_key(self.env, "radarr")
        if not api_key:
            return

        config = {
            "radarr": {
                "radarr": {
                    "base_url": "http://radarr:7878",
                    "api_key": api_key,
                    "delete_old_custom_formats": True,
                    "quality_definition": {"type": "movie"},
                    "quality_profiles": [
                        {
                            "trash_id": "d1d67249d3890e49bc12e275d989a7e9",
                            "reset_unmatched_scores": {"enabled": True},
                        },
                    ],
                    "media_naming": {
                        "folder": "jellyfin-tmdb",
                        "movie": {
                            "rename": True,
                            "standard": "jellyfin-tmdb",
                        },
                    },
                    "media_management": {
                        "propers_and_repacks": "do_not_prefer",
                    },
                },
            },
        }

        path = self._config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.dump(config, default_flow_style=False, sort_keys=False))
