"""Radarr quality definition sizes patch (TRaSH-recommended)."""

from __future__ import annotations

from ...base import Patch

QUALITY_SIZES: dict[str, tuple[float, float, float]] = {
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


class SetQualityDefs(Patch):
    key = "quality_defs"
    name = "Quality Definitions"
    description = "TRaSH-recommended min file sizes to reject fake releases"
    target = "radarr"
    mandatory = True

    def is_applied(self) -> bool:
        defs = self.client.get("/api/v3/qualitydefinition").json()
        for qd in defs:
            name = qd.get("quality", {}).get("name", "")
            if name in QUALITY_SIZES:
                min_size, preferred, max_size = QUALITY_SIZES[name]
                if (
                    qd.get("minSize") != min_size
                    or qd.get("preferredSize") != preferred
                    or qd.get("maxSize") != max_size
                ):
                    return False
        return True

    def apply(self) -> None:
        defs = self.client.get("/api/v3/qualitydefinition").json()
        for qd in defs:
            name = qd.get("quality", {}).get("name", "")
            if name in QUALITY_SIZES:
                min_size, preferred, max_size = QUALITY_SIZES[name]
                qd["minSize"] = min_size
                qd["preferredSize"] = preferred
                qd["maxSize"] = max_size
        self.client.put("/api/v3/qualitydefinition/update", json=defs)
