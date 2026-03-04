"""Prowlarr app sync patch — register Sonarr/Radarr for indexer sync."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Any

from ...base import Patch
from ...radarr.service import RadarrService
from ...sonarr.service import SonarrService
from ..service import ProwlarrService


@dataclass
class _SyncAppSpec:
    name: str
    service_name: str
    impl: str
    contract: str
    url: str
    sync_categories: list[int]
    extra_fields: list[dict[str, Any]] = field(default_factory=list)


_SYNC_APPS = [
    _SyncAppSpec(
        name="Sonarr",
        service_name="sonarr",
        impl="Sonarr",
        contract="SonarrSettings",
        url="http://sonarr:8989",
        sync_categories=[5000, 5010, 5020, 5030, 5040, 5045, 5050, 5090],
        extra_fields=[
            {"name": "animeSyncCategories", "value": [5070]},
            {"name": "syncAnimeStandardFormatSearch", "value": True},
        ],
    ),
    _SyncAppSpec(
        name="Radarr",
        service_name="radarr",
        impl="Radarr",
        contract="RadarrSettings",
        url="http://radarr:7878",
        sync_categories=[
            2000,
            2010,
            2020,
            2030,
            2040,
            2045,
            2050,
            2060,
            2070,
            2080,
            2090,
        ],
    ),
]


class SyncApps(Patch):
    key = "sync_apps"
    name = "App Sync"
    description = "Register Sonarr and Radarr for indexer sync"
    target_class = ProwlarrService
    mandatory = True

    target: ProwlarrService

    def __init__(self, *args, sonarr: SonarrService, radarr: RadarrService, **kwargs):
        super().__init__(*args, **kwargs)
        self.sonarr = sonarr
        self.radarr = radarr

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

    def _get_existing_impls(self) -> list[str]:
        apps = self.target.client.list_items("applications")
        return [a["implementation"] for a in apps]

    def is_applied(self) -> bool:
        existing = self._get_existing_impls()
        return all(app.impl in existing for app in _SYNC_APPS)

    def apply(self) -> None:
        existing = self._get_existing_impls()

        for app in _SYNC_APPS:
            if app.impl in existing:
                continue

            api_key = self._read_api_key(app.service_name)
            if api_key is None:
                continue

            fields = [
                {"name": "prowlarrUrl", "value": "http://prowlarr:9696"},
                {"name": "baseUrl", "value": app.url},
                {"name": "apiKey", "value": api_key},
                {"name": "syncCategories", "value": app.sync_categories},
            ] + app.extra_fields

            self.target.client.create_item(
                "applications",
                {
                    "name": app.name,
                    "syncLevel": "fullSync",
                    "implementation": app.impl,
                    "implementationName": app.name,
                    "configContract": app.contract,
                    "fields": fields,
                    "tags": [],
                },
            )
