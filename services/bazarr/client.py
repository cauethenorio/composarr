"""Specialized client for Bazarr."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

import httpx
import yaml

from services.base import BaseClient

if TYPE_CHECKING:
    from services.base import AuthCreds


class BazarrClient(BaseClient):
    def __init__(self, port: int, auth: AuthCreds, config_dir: Path):
        super().__init__(port, auth)
        self.config_dir = config_dir

    @cached_property
    def api_key(self) -> str | None:
        config_path = self.config_dir / "bazarr" / "config" / "config.yaml"
        if not config_path.exists():
            return None
        try:
            data = yaml.safe_load(config_path.read_text())
            return data["auth"]["apikey"]
        except (yaml.YAMLError, KeyError, TypeError):
            return None

    @cached_property
    def http(self) -> httpx.Client:
        return httpx.Client(
            base_url=f"http://localhost:{self.port}",
            headers={"X-API-KEY": self.api_key},
        )

    def get_settings(self) -> dict:
        resp = self.http.get("/api/system/settings")
        resp.raise_for_status()
        return resp.json()

    def update_settings(self, form_data: dict) -> None:
        self.http.post("/api/system/settings", data=form_data).raise_for_status()
