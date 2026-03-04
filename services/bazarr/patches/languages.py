"""Bazarr subtitle languages patch — configures language profiles."""

from __future__ import annotations

import json

from ...base import Patch
from ..service import BazarrService

DEFAULT_LANGUAGE_CODES = ["en", "pb"]


class SetLanguages(Patch):
    key = "languages"
    name = "Subtitle Languages"
    description = "Set subtitle languages"
    target_class = BazarrService

    target: BazarrService

    def is_applied(self) -> bool:
        settings = self.target.client.get_settings()
        general = settings.get("general", {})
        return (
            general.get("serie_default_enabled") is True
            and general.get("movie_default_enabled") is True
        )

    def apply(self) -> None:
        # first enable languages
        self.target.client.update_settings(
            {"languages-enabled": DEFAULT_LANGUAGE_CODES}
        )

        # Create a default language profile
        items = [
            {
                "id": i + 1,
                "language": code,
                "hi": False,
                "forced": False,
                "audio_exclude": False,
                "audio_only_include": False,
            }
            for i, code in enumerate(DEFAULT_LANGUAGE_CODES)
        ]
        profile = json.dumps(
            [
                {
                    "profileId": 1,
                    "name": "Default",
                    "items": items,
                    "cutoff": None,
                    "mustContain": [],
                    "mustNotContain": [],
                    "originalFormat": False,
                }
            ]
        )
        self.target.client.update_settings({"languages-profiles": profile})

        # Set profile as default for both series and movies
        self.target.client.update_settings(
            {
                "settings-general-serie_default_enabled": True,
                "settings-general-serie_default_profile": "1",
                "settings-general-movie_default_enabled": True,
                "settings-general-movie_default_profile": "1",
            }
        )
