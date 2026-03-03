"""Bazarr subtitle languages patch."""

from __future__ import annotations

import json

from ...base import Patch
from ._helpers import bazarr_settings

COMMON_LANGUAGES = [
    {"code3": "eng", "code2": "en", "name": "English"},
    {"code3": "spa", "code2": "es", "name": "Spanish"},
    {"code3": "fre", "code2": "fr", "name": "French"},
    {"code3": "ger", "code2": "de", "name": "German"},
    {"code3": "por", "code2": "pt", "name": "Portuguese"},
    {"code3": "ita", "code2": "it", "name": "Italian"},
    {"code3": "dut", "code2": "nl", "name": "Dutch"},
    {"code3": "pol", "code2": "pl", "name": "Polish"},
    {"code3": "rus", "code2": "ru", "name": "Russian"},
    {"code3": "jpn", "code2": "ja", "name": "Japanese"},
    {"code3": "chi", "code2": "zh", "name": "Chinese"},
    {"code3": "kor", "code2": "ko", "name": "Korean"},
    {"code3": "ara", "code2": "ar", "name": "Arabic"},
]


class SetLanguages(Patch[list]):
    key = "languages"
    name = "Subtitle Languages"
    description = "Languages to search subtitles for"
    type = "multi_choice"
    default = ["en"]
    choices = COMMON_LANGUAGES
    guide_url = "https://trash-guides.info/Bazarr/Setup-Guide/"

    def push(self) -> None:
        selected = self.desired if isinstance(self.desired, list) else [self.desired]
        lang_codes = []
        for code in selected:
            for lang in COMMON_LANGUAGES:
                if lang["code2"] == code or lang["code3"] == code:
                    lang_codes.append(lang["code3"])
                    break

        bazarr_settings(
            self.client,
            **{"settings-general-enabled_providers": json.dumps(lang_codes)},
        )

        items = [
            {"id": i + 1, "language": code, "hi": False,
             "forced": False, "audio_exclude": False}
            for i, code in enumerate(lang_codes)
        ]
        profile = json.dumps([{
            "profileId": 1,
            "name": "Default",
            "items": items,
            "cutoff": None,
            "mustContain": [],
            "mustNotContain": [],
            "originalFormat": False,
        }])
        bazarr_settings(
            self.client, **{"languages-profiles": profile}
        )

        bazarr_settings(
            self.client,
            **{
                "settings-general-serie_default_enabled": "True",
                "settings-general-serie_default_profile": "1",
                "settings-general-movie_default_enabled": "True",
                "settings-general-movie_default_profile": "1",
            },
        )
