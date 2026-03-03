"""Radarr download client (qBittorrent) patch."""

from __future__ import annotations

from ...base import BaseSetDownloadClient


class SetDownloadClient(BaseSetDownloadClient):
    _category_field = "movieCategory"
    _category_value = "radarr"
