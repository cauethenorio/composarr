"""Radarr quality definition sizes patch (TRaSH-recommended)."""

from __future__ import annotations

from ...base import BaseSetQualityDefs


class SetQualityDefs(BaseSetQualityDefs):
    guide_url = "https://trash-guides.info/Radarr/Radarr-Quality-Settings-File-Size/"

    def quality_sizes(self) -> dict[str, tuple[float, float, float]]:
        return {
            "HDTV-720p": (17.1, 1999, 2000),
            "WEBDL-720p": (12.5, 1999, 2000),
            "Bluray-720p": (25.7, 1999, 2000),
            "HDTV-1080p": (33.8, 1999, 2000),
            "WEBDL-1080p": (12.5, 1999, 2000),
            "Bluray-1080p": (50.8, 1999, 2000),
            "Remux-1080p": (102, 1999, 2000),
            "HDTV-2160p": (85, 1999, 2000),
            "WEBDL-2160p": (34.5, 1999, 2000),
            "Bluray-2160p": (102, 1999, 2000),
            "Remux-2160p": (187.4, 1999, 2000),
        }
