"""Recyclarr config patches — generate config files per service."""

from __future__ import annotations

from abc import abstractmethod

import yaml

from ...base import Patch
from ...radarr.service import RadarrService
from ...sonarr.service import SonarrService
from ..service import RecyclarrService


class BaseSync(Patch):
    target_class = RecyclarrService
    mandatory = True
    preferred_ratio = 0
    config_filename: str
    section_key: str
    quality_type: str
    profile_trash_id: str

    def _config_path(self):
        return self.env.config_dir / "recyclarr" / "configs" / self.config_filename

    def _build_config(self) -> dict | None:
        api_key = self._api_key()
        if not api_key:
            return None
        inner = {
            **self._base_config(api_key),
            **self._extra_config(),
        }
        return {self.section_key: {self.section_key: inner}}

    def is_applied(self) -> bool:
        path = self._config_path()
        if not path.exists():
            return False
        expected = self._build_config()
        if expected is None:
            return False
        current = yaml.safe_load(path.read_text()) or {}
        return current == expected

    def apply(self) -> None:
        config = self._build_config()
        if config is None:
            return
        path = self._config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.dump(config, default_flow_style=False, sort_keys=False))

    def _base_config(self, api_key: str) -> dict:
        return {
            "base_url": self._base_url(),
            "api_key": api_key,
            "delete_old_custom_formats": True,
            "quality_definition": {
                "type": self.quality_type,
                "preferred_ratio": self.preferred_ratio,
            },
            "quality_profiles": [
                {
                    "trash_id": self.profile_trash_id,
                    "reset_unmatched_scores": {"enabled": True},
                },
            ],
            "media_management": {
                "propers_and_repacks": "do_not_prefer",
            },
        }

    @abstractmethod
    def _base_url(self) -> str: ...

    @abstractmethod
    def _api_key(self) -> str: ...

    @abstractmethod
    def _extra_config(self) -> dict: ...


class SyncSonarr(BaseSync):
    key = "sync_sonarr"
    name = "Sync Sonarr"
    description = "Sync TRaSH quality profiles to Sonarr"
    config_filename = "sonarr.yml"
    section_key = "sonarr"
    quality_type = "series"
    profile_trash_id = "72dae194fc92bf828f32cde7744e51a1"

    def __init__(self, *args, sonarr: SonarrService, **kwargs):
        super().__init__(*args, **kwargs)
        self.sonarr = sonarr

    def _base_url(self):
        return f"http://{self.sonarr.name}:{self.sonarr.port}"

    def _api_key(self):
        return self.sonarr.client.api_key

    def _extra_config(self) -> dict:
        return {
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
        }


class SyncRadarr(BaseSync):
    key = "sync_radarr"
    name = "Sync Radarr"
    description = "Sync TRaSH quality profiles to Radarr"
    config_filename = "radarr.yml"
    section_key = "radarr"
    quality_type = "movie"
    profile_trash_id = "d1d67249d3890e49bc12e275d989a7e9"

    def __init__(self, *args, radarr: RadarrService, **kwargs):
        super().__init__(*args, **kwargs)
        self.radarr = radarr

    def _base_url(self):
        return f"http://{self.radarr.name}:{self.radarr.port}"

    def _api_key(self):
        return self.radarr.client.api_key

    def _extra_config(self) -> dict:
        return {
            "media_naming": {
                "folder": "jellyfin-tmdb",
                "movie": {
                    "rename": True,
                    "standard": "jellyfin-tmdb",
                },
            },
        }
