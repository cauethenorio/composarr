"""Prowlarr app sync patch — register Sonarr/Radarr for indexer sync."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from ...base import Patch

_SYNC_APPS = [
    {
        "name": "Sonarr",
        "service_name": "sonarr",
        "impl": "Sonarr",
        "contract": "SonarrSettings",
        "url": "http://sonarr:8989",
        "sync_categories": [5000, 5010, 5020, 5030, 5040, 5045, 5050, 5090],
        "extra_fields": [
            {"name": "animeSyncCategories", "value": [5070]},
            {"name": "syncAnimeStandardFormatSearch", "value": True},
        ],
    },
    {
        "name": "Radarr",
        "service_name": "radarr",
        "impl": "Radarr",
        "contract": "RadarrSettings",
        "url": "http://radarr:7878",
        "sync_categories": [2000, 2010, 2020, 2030, 2040, 2045, 2050, 2060, 2070, 2080, 2090],
        "extra_fields": [],
    },
]


class SyncApps(Patch[bool]):
    key = "sync_apps"
    name = "App Sync"
    description = "Register Sonarr/Radarr so indexers auto-sync to them"
    type = "bool"
    default = True
    hidden = True
    api_version = "v1"

    def _read_api_key(self, service_name: str) -> str | None:
        """Read API key from the service's config.xml."""
        config_path = self.infra.config_dir / service_name / "config.xml"
        if not config_path.exists():
            return None
        tree = ET.parse(config_path)
        key_el = tree.find("ApiKey")
        if key_el is None or not key_el.text:
            return None
        return key_el.text

    @property
    def current(self) -> list[str]:
        resp = self.client.get(f"/api/{self.api_version}/applications")
        apps = resp.json() if resp.status_code == 200 else []
        return [a["implementation"] for a in apps]

    def push(self) -> None:
        existing = self.current

        for app in _SYNC_APPS:
            if app["impl"] in existing:
                continue

            api_key = self._read_api_key(app["service_name"])
            if api_key is None:
                continue

            fields = [
                {"name": "prowlarrUrl", "value": "http://prowlarr:9696"},
                {"name": "baseUrl", "value": app["url"]},
                {"name": "apiKey", "value": api_key},
                {"name": "syncCategories", "value": app["sync_categories"]},
            ] + app["extra_fields"]

            self.client.post(
                f"/api/{self.api_version}/applications",
                json={
                    "name": app["name"],
                    "syncLevel": "fullSync",
                    "implementation": app["impl"],
                    "implementationName": app["name"],
                    "configContract": app["contract"],
                    "fields": fields,
                    "tags": [],
                },
            )
