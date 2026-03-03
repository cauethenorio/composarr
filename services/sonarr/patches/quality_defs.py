"""Sonarr quality definition sizes patch — TRaSH-recommended min sizes."""

from __future__ import annotations

from ...base import Patch

QUALITY_SIZES: dict[str, tuple[float, float, float]] = {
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


class SetQualityDefs(Patch):
    key = "quality_defs"
    name = "Quality Definitions"
    description = "TRaSH-recommended min file sizes to reject fake releases"
    target = "sonarr"
    mandatory = True

    def is_applied(self) -> bool:
        defs = self.client.get("/api/v3/qualitydefinition").json()
        for qd in defs:
            name = qd.get("quality", {}).get("name", "")
            if name in QUALITY_SIZES:
                expected_min, expected_pref, expected_max = QUALITY_SIZES[name]
                if (
                    qd.get("minSize") != expected_min
                    or qd.get("preferredSize") != expected_pref
                    or qd.get("maxSize") != expected_max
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
