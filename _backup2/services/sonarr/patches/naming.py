"""Sonarr naming scheme patch (TRaSH-recommended)."""

from __future__ import annotations

from ...base import BaseSetNaming


class SetNaming(BaseSetNaming):
    guide_url = "https://trash-guides.info/Sonarr/Sonarr-recommended-naming-scheme/"

    def naming_config(self) -> dict:
        return {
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
        }
