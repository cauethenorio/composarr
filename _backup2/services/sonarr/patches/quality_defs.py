"""Sonarr quality definition sizes patch (TRaSH-recommended)."""

from __future__ import annotations

from ...base import BaseSetQualityDefs


class SetQualityDefs(BaseSetQualityDefs):
    guide_url = "https://trash-guides.info/Sonarr/Sonarr-Quality-Settings-File-Size/"

    def quality_sizes(self) -> dict[str, tuple[float, float, float]]:
        return {
            "HDTV-720p": (10, 995, 1000),
            "HDTV-1080p": (15, 995, 1000),
            "WEBRip-720p": (10, 995, 1000),
            "WEBDL-720p": (10, 995, 1000),
            "Bluray-720p": (17.1, 995, 1000),
            "WEBRip-1080p": (15, 995, 1000),
            "WEBDL-1080p": (15, 995, 1000),
            "Bluray-1080p": (50.4, 995, 1000),
            "Bluray-1080p Remux": (69.1, 995, 1000),
            "HDTV-2160p": (25, 995, 1000),
            "WEBRip-2160p": (25, 995, 1000),
            "WEBDL-2160p": (25, 995, 1000),
            "Bluray-2160p": (94.6, 995, 1000),
            "Bluray-2160p Remux": (187.4, 995, 1000),
        }
