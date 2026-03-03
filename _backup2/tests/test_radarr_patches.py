"""Tests for Radarr patches."""

from __future__ import annotations

from unittest.mock import MagicMock

import httpx

from services.radarr.patches import (
    SetRootFolders, SetDownloadClient,
    SetNaming, SetQualityDefs, SetMediaManagement,
)
from services.radarr.service import RadarrService
from services.base import BaseSetNaming, BaseSetQualityDefs, BaseSetMediaManagement, Infra


class TestSetRootFolders:
    def test_class_attributes(self):
        assert SetRootFolders.key == "root_folders"
        assert SetRootFolders.type == "list"
        assert SetRootFolders.default == ["/data/movies"]

    def test_current_returns_paths(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = [{"path": "/data/movies"}]
        instance = SetRootFolders(client=client, infra=infra, shared_auth={}, saved_config={})
        assert instance.current == ["/data/movies"]

    def test_push_creates_missing_folders(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = []
        instance = SetRootFolders(
            client=client, infra=infra, shared_auth={},
            saved_config={"root_folders": ["/data/movies"]},
        )
        instance.push()
        client.post.assert_called_once_with("/api/v3/rootfolder", json={"path": "/data/movies"})

    def test_push_skips_existing(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = [{"path": "/data/movies"}]
        instance = SetRootFolders(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()
        client.post.assert_not_called()


class TestSetDownloadClient:
    def test_class_attributes(self):
        assert SetDownloadClient.key == "download_client"
        assert SetDownloadClient.hidden is False
        assert SetDownloadClient.depends_on == {"qbittorrent"}

    def test_push_creates_qbittorrent_client(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = []
        instance = SetDownloadClient(
            client=client, infra=infra,
            shared_auth={"username": "admin", "password": "pass"},
            saved_config={},
        )
        instance.push()
        client.post.assert_called_once()
        call_args = client.post.call_args
        payload = call_args.kwargs["json"]
        assert payload["implementation"] == "QBittorrent"
        # Radarr uses movieCategory, not tvCategory
        fields = {f["name"]: f["value"] for f in payload["fields"]}
        assert fields["movieCategory"] == "radarr"

    def test_push_skips_if_exists(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = [{"implementation": "QBittorrent"}]
        instance = SetDownloadClient(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()
        client.post.assert_not_called()


class TestSetNaming:
    def test_inherits_base(self):
        assert issubclass(SetNaming, BaseSetNaming)

    def test_guide_url(self):
        assert "trash-guides.info/Radarr" in SetNaming.guide_url

    def test_naming_config_has_movie_fields(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        instance = SetNaming(client=client, infra=infra, shared_auth={}, saved_config={})
        config = instance.naming_config()
        assert config["renameMovies"] is True
        assert config["replaceIllegalCharacters"] is True
        assert "standardMovieFormat" in config
        assert "movieFolderFormat" in config

    def test_push_calls_api(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = {"id": 1, "renameMovies": False}
        instance = SetNaming(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()
        client.put.assert_called_once()
        assert "/api/v3/config/naming/1" in client.put.call_args.args


class TestSetQualityDefs:
    def test_inherits_base(self):
        assert issubclass(SetQualityDefs, BaseSetQualityDefs)

    def test_guide_url(self):
        assert "trash-guides.info/Radarr" in SetQualityDefs.guide_url

    def test_quality_sizes_has_entries(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        instance = SetQualityDefs(client=client, infra=infra, shared_auth={}, saved_config={})
        sizes = instance.quality_sizes()
        assert "HDTV-720p" in sizes
        assert "WEBDL-1080p" in sizes
        assert "Remux-2160p" in sizes
        assert len(sizes) == 11


class TestSetMediaManagement:
    def test_inherits_base(self):
        assert issubclass(SetMediaManagement, BaseSetMediaManagement)

    def test_class_attributes(self):
        assert SetMediaManagement.hidden is True
        assert SetMediaManagement.key == "media_management"


class TestRadarrServicePatches:
    def test_patches_order(self):
        patches = RadarrService.patches()
        keys = [p.key for p in patches]
        assert keys == [
            "auth", "root_folders", "download_client",
            "naming", "quality_defs", "media_management",
            "jellyfin_notification",
        ]

    def test_patches_count(self):
        assert len(RadarrService.patches()) == 7

    def test_patches_returns_expected(self):
        assert len(RadarrService.patches()) == 7
