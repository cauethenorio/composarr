"""Sonarr naming scheme patch — TRaSH-recommended episode/series naming."""

from __future__ import annotations

from ...base import Patch


class SetNaming(Patch):
    key = "naming"
    name = "Naming Scheme"
    description = "TRaSH-recommended file and folder naming"
    target = "sonarr"
    mandatory = True

    def is_applied(self) -> bool:
        config = self.client.get("/api/v3/config/naming").json()
        return config.get("renameEpisodes") is True

    def apply(self) -> None:
        config = self.client.get("/api/v3/config/naming").json()
        config.update({
            "renameEpisodes": True,
            "replaceIllegalCharacters": True,
            "multiEpisodeStyle": 5,
            "standardEpisodeFormat": (
                "{Series TitleYear} - S{season:00}E{episode:00} - "
                "{Episode CleanTitle} [{Custom Formats}]"
                "{[Quality Full]}{[Mediainfo AudioCodec}"
                "{ Mediainfo AudioChannels]}"
                "{[MediaInfo VideoDynamicRangeType]}"
                "{[Mediainfo VideoCodec]}{-Release Group}"
            ),
            "dailyEpisodeFormat": (
                "{Series TitleYear} - {Air-Date} - "
                "{Episode CleanTitle} [{Custom Formats}]"
                "{[Quality Full]}{[Mediainfo AudioCodec}"
                "{ Mediainfo AudioChannels]}"
                "{[MediaInfo VideoDynamicRangeType]}"
                "{[Mediainfo VideoCodec]}{-Release Group}"
            ),
            "animeEpisodeFormat": (
                "{Series TitleYear} - S{season:00}E{episode:00} - "
                "{absolute:000} - {Episode CleanTitle} [{Custom Formats}]"
                "{[Quality Full]}{[Mediainfo AudioCodec}"
                "{ Mediainfo AudioChannels]}"
                "{MediaInfo AudioLanguages}"
                "{[MediaInfo VideoDynamicRangeType]}"
                "[{Mediainfo VideoCodec}{ Mediainfo VideeBitDepth}bit]"
                "{-Release Group}"
            ),
            "seriesFolderFormat": "{Series TitleYear} [tvdbid-{TvdbId}]",
            "seasonFolderFormat": "Season {season:00}",
            "specialsFolderFormat": "Specials",
        })
        self.client.put(
            f"/api/v3/config/naming/{config['id']}", json=config
        )
