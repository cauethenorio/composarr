"""Radarr naming scheme patch (TRaSH-recommended)."""

from __future__ import annotations

from ...base import BaseSetNaming


class SetNaming(BaseSetNaming):
    guide_url = "https://trash-guides.info/Radarr/Radarr-recommended-naming-scheme/"

    def naming_config(self) -> dict:
        return {
            "renameMovies": True,
            "replaceIllegalCharacters": True,
            "standardMovieFormat": (
                "{Movie CleanTitle} {(Release Year)} [tmdbid-{TmdbId}] - "
                "{Edition Tags }"
                "{[Custom Formats]}{[Quality Full]}"
                "{[Mediainfo AudioCodec}{ Mediainfo AudioChannels]}"
                "{[MediaInfo VideoDynamicRangeType]}"
                "{[Mediainfo VideoCodec]}{-Release Group}"
            ),
            "movieFolderFormat": (
                "{Movie CleanTitle} ({Release Year}) [tmdbid-{TmdbId}]"
            ),
        }
