"""Specialized httpx client for Bazarr."""

from __future__ import annotations

import time
from pathlib import Path

import yaml

from services.base import BaseClient


class BazarrClient(BaseClient):
    def __init__(self, port: int, config_dir: Path):
        api_key = self._read_api_key(config_dir)
        headers = {"X-API-KEY": api_key} if api_key else {}
        super().__init__(port=port, headers=headers)

    def get_settings(self) -> dict:
        resp = self.get("/api/system/settings")
        resp.raise_for_status()
        return resp.json()

    def update_settings(self, form_data: dict) -> None:
        self.post("/api/system/settings", data=form_data).raise_for_status()

    @staticmethod
    def _read_api_key(config_dir: Path) -> str | None:
        """Read API key from Bazarr's config/config.yaml (YAML, not XML)."""
        config_path = config_dir / "bazarr" / "config" / "config.yaml"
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
