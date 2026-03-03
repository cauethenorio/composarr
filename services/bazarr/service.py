"""Bazarr service — subtitle management."""

from __future__ import annotations

import time

import httpx
import yaml

from ..base import BaseService


class BazarrService(BaseService):
    name = "bazarr"
    display_name = "Bazarr"
    description = "Automatically finds and downloads subtitles for your movies and shows"
    image = "lscr.io/linuxserver/bazarr:1.5.6"
    port = 6767
    url = "https://www.bazarr.media"
    depends_on = ["sonarr"]
    # Restricted to /data/media — subtitle manager only needs library access
    # https://trash-guides.info/File-and-Folder-Structure/How-to-set-up/Docker/
    media_volumes = ["${MEDIA_DIR}/media:/data/media"]

    def create_client(self) -> httpx.Client:
        api_key = self.read_api_key()
        headers = {"X-API-KEY": api_key} if api_key else {}
        return httpx.Client(base_url=self.base_url, headers=headers)

    def read_api_key(self) -> str | None:
        """Read API key from Bazarr's config/config.yaml (YAML, not XML)."""
        config_path = self.env.config_dir / "bazarr" / "config" / "config.yaml"
        for _ in range(10):
            if config_path.exists():
                try:
                    data = yaml.safe_load(config_path.read_text())
                    key = data.get("auth", {}).get("apikey")
                    if key:
                        return key
                except Exception:
                    pass
            time.sleep(2)
        return None
