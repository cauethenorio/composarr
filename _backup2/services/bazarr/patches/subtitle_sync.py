"""Bazarr subtitle sync patch."""

from __future__ import annotations

from ...base import Patch
from ._helpers import bazarr_settings


class SetSubtitleSync(Patch[bool]):
    key = "subtitle_sync"
    name = "Subtitle Sync"
    description = "Auto-sync subtitles with TRaSH-recommended thresholds"
    type = "bool"
    default = True
    hidden = True
    guide_url = "https://trash-guides.info/Bazarr/Setup-Guide/"

    def push(self) -> None:
        bazarr_settings(
            self.client,
            **{
                "settings-subsync-use_subsync": "True",
                "settings-subsync-use_subsync_threshold": "True",
                "settings-subsync-subsync_threshold": "96",
                "settings-subsync-use_subsync_movie_threshold": "True",
                "settings-subsync-subsync_movie_threshold": "86",
                "settings-general-minimum_score": "90",
                "settings-general-minimum_score_movie": "80",
            },
        )
