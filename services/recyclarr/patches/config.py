"""Recyclarr config patches — generate config files per service."""

from __future__ import annotations

import yaml

from ...base import Patch
from ...radarr.service import RadarrService
from ...sonarr.service import SonarrService
from ..service import RecyclarrService


def _configs_dir(env):
    return env.config_dir / "recyclarr" / "configs"


class SyncSonarr(Patch):
    key = "sync_sonarr"
    name = "Sync Sonarr"
    description = "TRaSH quality profiles and custom formats for Sonarr"
    target = RecyclarrService
    mandatory = True

    def __init__(self, *args, sonarr: SonarrService, **kwargs):
        super().__init__(*args, **kwargs)
        self.sonarr = sonarr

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
        api_key = self.sonarr.read_api_key()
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
    target = RecyclarrService
    mandatory = True

    def __init__(self, *args, radarr: RadarrService, **kwargs):
        super().__init__(*args, **kwargs)
        self.radarr = radarr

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
        api_key = self.radarr.read_api_key()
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
