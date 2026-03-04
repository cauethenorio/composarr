"""Bazarr subtitle sync patch — TRaSH-recommended sync thresholds."""

from __future__ import annotations

from ...base import Patch
from ..service import BazarrService


class SetSubtitleSync(Patch):
    key = "subtitle_sync"
    name = "Subtitle Sync"
    description = "Enable subtitle auto-sync with TRaSH thresholds"
    target_class = BazarrService
    mandatory = True

    def is_applied(self) -> bool:
        resp = self.target.client.get("/api/system/settings")
        settings = resp.json()
        subsync = settings.get("subsync", {})
        general = settings.get("general", {})
        return (
            subsync.get("use_subsync") is True
            and subsync.get("use_subsync_threshold") is True
            and str(subsync.get("subsync_threshold")) == "96"
            and subsync.get("use_subsync_movie_threshold") is True
            and str(subsync.get("subsync_movie_threshold")) == "86"
            and str(general.get("minimum_score")) == "90"
            and str(general.get("minimum_score_movie")) == "80"
        )

    def apply(self) -> None:
        self.target.client.post(
            "/api/system/settings",
            data={
                "settings-subsync-use_subsync": "True",
                "settings-subsync-use_subsync_threshold": "True",
                "settings-subsync-subsync_threshold": "96",
                "settings-subsync-use_subsync_movie_threshold": "True",
                "settings-subsync-subsync_movie_threshold": "86",
                "settings-general-minimum_score": "90",
                "settings-general-minimum_score_movie": "80",
            },
        )
