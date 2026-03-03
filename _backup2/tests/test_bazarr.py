"""Tests for Bazarr service and patches."""

from __future__ import annotations

from unittest.mock import MagicMock

import httpx

from services.base import BaseService, Infra, Patch
from services.bazarr.service import BazarrService
from services.bazarr.patches import (
    SetAuth, ConnectSonarr, ConnectRadarr,
    SetLanguages, SetProviders, SetSubtitleSync,
)


class TestBazarrService:
    def test_inherits_base_service(self):
        """Bazarr should NOT extend BaseArrService (uses YAML, not XML)."""
        assert issubclass(BazarrService, BaseService)
        from services.base import BaseArrService
        assert not issubclass(BazarrService, BaseArrService)

    def test_class_attributes(self):
        assert BazarrService.name == "bazarr"
        assert BazarrService.port == 6767
        assert BazarrService.depends_on == ["sonarr"]

    def test_patches_order(self):
        patches = BazarrService.patches()
        keys = [p.key for p in patches]
        assert keys == [
            "auth", "connect_sonarr", "connect_radarr",
            "languages", "providers", "subtitle_sync",
        ]

    def test_patches_count(self):
        assert len(BazarrService.patches()) == 6

    def test_patches_returns_expected(self):
        assert len(BazarrService.patches()) == 6


class TestSetAuth:
    def test_class_attributes(self):
        assert SetAuth.key == "auth"
        assert SetAuth.hidden is True
        assert SetAuth.type == "bool"

    def test_is_patch(self):
        assert issubclass(SetAuth, Patch)

    def test_push_posts_auth_settings(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        instance = SetAuth(
            client=client, infra=infra,
            shared_auth={"username": "admin", "password": "pass"},
            saved_config={},
        )
        instance.push()
        client.post.assert_called_once()


class TestConnectSonarr:
    def test_is_patch_with_depends_on(self):
        assert issubclass(ConnectSonarr, Patch)
        assert ConnectSonarr.depends_on == {"sonarr"}
        assert ConnectSonarr.hidden is True

    def test_class_attributes(self):
        assert ConnectSonarr.key == "connect_sonarr"
        assert ConnectSonarr.guide_url is not None


class TestConnectRadarr:
    def test_is_patch_with_depends_on(self):
        assert issubclass(ConnectRadarr, Patch)
        assert ConnectRadarr.depends_on == {"radarr"}
        assert ConnectRadarr.hidden is True

    def test_class_attributes(self):
        assert ConnectRadarr.key == "connect_radarr"
        assert ConnectRadarr.guide_url is not None


class TestSetLanguages:
    def test_class_attributes(self):
        assert SetLanguages.key == "languages"
        assert SetLanguages.type == "multi_choice"
        assert SetLanguages.default == ["en"]
        assert SetLanguages.hidden is False

    def test_has_language_choices(self):
        assert len(SetLanguages.choices) >= 5


class TestSetProviders:
    def test_class_attributes(self):
        assert SetProviders.key == "providers"
        assert SetProviders.hidden is True
        assert SetProviders.guide_url is not None

    def test_has_default_providers(self):
        assert len(SetProviders._DEFAULT_PROVIDERS) >= 3


class TestSetSubtitleSync:
    def test_class_attributes(self):
        assert SetSubtitleSync.key == "subtitle_sync"
        assert SetSubtitleSync.hidden is True
        assert SetSubtitleSync.guide_url is not None
