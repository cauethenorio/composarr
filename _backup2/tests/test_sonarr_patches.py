"""Tests for Sonarr patches."""

from __future__ import annotations

from unittest.mock import MagicMock

import httpx

from services.sonarr.patches import SetNaming, SetQualityDefs, SetMediaManagement
from services.sonarr.service import SonarrService
from services.base import BaseSetNaming, BaseSetQualityDefs, BaseSetMediaManagement, Infra


class TestSetNaming:
    def test_inherits_base(self):
        assert issubclass(SetNaming, BaseSetNaming)

    def test_class_attributes(self):
        assert SetNaming.key == "naming"
        assert SetNaming.hidden is True
        assert SetNaming.guide_url is not None
        assert "trash-guides.info/Sonarr" in SetNaming.guide_url

    def test_naming_config_returns_required_fields(self):
        """Verify naming_config returns all TRaSH fields."""
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        instance = SetNaming(client=client, infra=infra, shared_auth={}, saved_config={})
        config = instance.naming_config()
        assert config["renameEpisodes"] is True
        assert config["replaceIllegalCharacters"] is True
        assert config["multiEpisodeStyle"] == 5
        assert "standardEpisodeFormat" in config
        assert "dailyEpisodeFormat" in config
        assert "animeEpisodeFormat" in config
        assert config["seriesFolderFormat"] == "{Series TitleYear} [tvdbid-{TvdbId}]"
        assert config["seasonFolderFormat"] == "Season {season:00}"
        assert config["specialsFolderFormat"] == "Specials"

    def test_push_calls_api(self):
        """Verify push() GETs naming config and PUTs updated."""
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = {"id": 1, "renameEpisodes": False}
        instance = SetNaming(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()
        client.get.assert_called_once_with("/api/v3/config/naming")
        client.put.assert_called_once()
        call_args = client.put.call_args
        assert "/api/v3/config/naming/1" in call_args.args
        assert call_args.kwargs["json"]["renameEpisodes"] is True


class TestSetQualityDefs:
    def test_inherits_base(self):
        assert issubclass(SetQualityDefs, BaseSetQualityDefs)

    def test_class_attributes(self):
        assert SetQualityDefs.key == "quality_defs"
        assert SetQualityDefs.hidden is True
        assert SetQualityDefs.guide_url is not None
        assert "trash-guides.info/Sonarr" in SetQualityDefs.guide_url

    def test_quality_sizes_returns_entries(self):
        """Verify quality_sizes has expected entries."""
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        instance = SetQualityDefs(client=client, infra=infra, shared_auth={}, saved_config={})
        sizes = instance.quality_sizes()
        assert "HDTV-720p" in sizes
        assert "WEBDL-1080p" in sizes
        assert "Bluray-2160p Remux" in sizes
        # Check tuple format (min, preferred, max)
        assert len(sizes["HDTV-720p"]) == 3

    def test_push_updates_quality_definitions(self):
        """Verify push() GETs defs and PUTs updated ones."""
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = [
            {"quality": {"name": "HDTV-720p"}, "minSize": 0, "preferredSize": 0, "maxSize": 0},
            {"quality": {"name": "Unknown"}, "minSize": 0, "preferredSize": 0, "maxSize": 0},
        ]
        instance = SetQualityDefs(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()
        client.get.assert_called_once_with("/api/v3/qualitydefinition")
        client.put.assert_called_once()
        call_args = client.put.call_args
        assert "/api/v3/qualitydefinition/update" in call_args.args
        # Check that HDTV-720p was updated
        updated = call_args.kwargs["json"]
        hdtv = [d for d in updated if d["quality"]["name"] == "HDTV-720p"][0]
        assert hdtv["minSize"] == 10
        assert hdtv["preferredSize"] == 995


class TestSetMediaManagement:
    def test_inherits_base(self):
        assert issubclass(SetMediaManagement, BaseSetMediaManagement)

    def test_class_attributes(self):
        assert SetMediaManagement.hidden is True
        assert SetMediaManagement.key == "media_management"

    def test_push_sets_correct_values(self):
        """Verify push() sets hardlinks, extras, and repacks config."""
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = {"id": 1, "copyUsingHardlinks": False}
        instance = SetMediaManagement(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()
        call_args = client.put.call_args
        payload = call_args.kwargs["json"]
        assert payload["copyUsingHardlinks"] is True
        assert payload["importExtraFiles"] is True
        assert payload["downloadPropersAndRepacks"] == "doNotPrefer"


class TestSonarrServicePatches:
    def test_patches_order(self):
        patches = SonarrService.patches()
        keys = [p.key for p in patches]
        assert keys == [
            "auth", "root_folders", "download_client",
            "naming", "quality_defs", "media_management",
            "jellyfin_notification",
        ]

    def test_patches_count(self):
        assert len(SonarrService.patches()) == 7

    def test_patches_returns_expected(self):
        assert len(SonarrService.patches()) == 7
