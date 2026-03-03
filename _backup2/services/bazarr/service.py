"""Bazarr service — subtitle management."""

from __future__ import annotations

import time

import httpx
import yaml

from ..base import BaseService, Patch


class BazarrService(BaseService):
    name = "bazarr"
    display_name = "Bazarr"
    description = "Automatically finds and downloads subtitles for your movies and shows"
    image = "lscr.io/linuxserver/bazarr:1.5.6"
    port = 6767
    url = "https://www.bazarr.media"
    depends_on = ["sonarr"]
    needs_media = True

    @classmethod
    def patches(cls) -> list[type[Patch]]:
        from .patches import (
            SetAuth,
            ConnectSonarr,
            ConnectRadarr,
            SetLanguages,
            SetProviders,
            SetSubtitleSync,
        )

        return [
            SetAuth,
            ConnectSonarr,
            ConnectRadarr,
            SetLanguages,
            SetProviders,
            SetSubtitleSync,
        ]

    def create_client(self) -> httpx.Client:
        api_key = self.read_api_key()
        headers = {"X-API-KEY": api_key} if api_key else {}
        return httpx.Client(base_url=self.base_url, headers=headers)

    def read_api_key(self) -> str | None:
        """Read API key from Bazarr's config.yaml."""
        config_path = self.infra.config_dir / "bazarr" / "config" / "config.yaml"
        for _ in range(10):
            if config_path.exists():
                data = yaml.safe_load(config_path.read_text())
                auth = data.get("auth", {})
                key = auth.get("apikey")
                if key:
                    return key
            time.sleep(2)
        return None
