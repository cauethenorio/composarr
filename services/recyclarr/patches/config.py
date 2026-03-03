"""Recyclarr config patches — generate recyclarr.yml sections per service."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import yaml

from ...base import Patch


def _config_path(env):
    return env.config_dir / "recyclarr" / "recyclarr.yml"


def _read_config(env) -> dict:
    path = _config_path(env)
    if path.exists():
        return yaml.safe_load(path.read_text()) or {}
    return {}


def _write_config(env, config: dict) -> None:
    path = _config_path(env)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.dump(config, default_flow_style=False, sort_keys=False))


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


class SyncSonarr(Patch):
    key = "sync_sonarr"
    name = "Sync Sonarr"
    description = "TRaSH quality profiles and custom formats for Sonarr"
    target = "recyclarr"
    depends_on = {"sonarr"}
    mandatory = True

    def is_applied(self) -> bool:
        return "sonarr" in _read_config(self.env)

    def apply(self) -> None:
        api_key = _read_api_key(self.env, "sonarr")
        if not api_key:
            return

        config = _read_config(self.env)
        config["sonarr"] = {
            "main": {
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
            },
        }
        _write_config(self.env, config)


class SyncRadarr(Patch):
    key = "sync_radarr"
    name = "Sync Radarr"
    description = "TRaSH quality profiles and custom formats for Radarr"
    target = "recyclarr"
    depends_on = {"radarr"}
    mandatory = True

    def is_applied(self) -> bool:
        return "radarr" in _read_config(self.env)

    def apply(self) -> None:
        api_key = _read_api_key(self.env, "radarr")
        if not api_key:
            return

        config = _read_config(self.env)
        config["radarr"] = {
            "main": {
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
            },
        }
        _write_config(self.env, config)
