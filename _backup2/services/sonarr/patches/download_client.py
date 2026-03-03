"""Sonarr download client (qBittorrent) patch."""

from __future__ import annotations

from ...base import BaseSetDownloadClient


class SetDownloadClient(BaseSetDownloadClient):
    _category_field = "tvCategory"
    _category_value = "sonarr"
