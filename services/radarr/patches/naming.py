"""Radarr naming scheme patch (TRaSH-recommended)."""

from __future__ import annotations

from ...base import Patch


class SetNaming(Patch):
    key = "naming"
    name = "Naming Scheme"
    description = "TRaSH-recommended file and folder naming"
    target = "radarr"
    mandatory = True

    _naming_config = {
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

    def is_applied(self) -> bool:
        config = self.client.get("/api/v3/config/naming").json()
        return all(config.get(k) == v for k, v in self._naming_config.items())

    def apply(self) -> None:
        config = self.client.get("/api/v3/config/naming").json()
        config.update(self._naming_config)
        self.client.put(
            f"/api/v3/config/naming/{config['id']}", json=config
        )
