"""Tests for qBittorrent preference patches and service patch order."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import httpx

from services.base import Infra
from services.qbittorrent.patches import (
    SetAuth,
    SetBitTorrentPrefs,
    SetCategories,
    SetConnectionPrefs,
    SetDownloadPrefs,
    SetSavePath,
    SetSpeedPrefs,
    SetTempPath,
)
from services.qbittorrent.service import QBittorrentService


# ---------------------------------------------------------------------------
# TestSetDownloadPrefs
# ---------------------------------------------------------------------------


class TestSetDownloadPrefs:
    def test_key(self) -> None:
        assert SetDownloadPrefs.key == "download_prefs"

    def test_hidden(self) -> None:
        assert SetDownloadPrefs.hidden is True

    def test_guide_url(self) -> None:
        assert SetDownloadPrefs.guide_url is not None
        assert "trash-guides.info" in SetDownloadPrefs.guide_url

    def test_name_and_description(self) -> None:
        assert SetDownloadPrefs.name == "Download Preferences"
        assert SetDownloadPrefs.description == "Automatic torrent management and content layout"

    def test_type_and_default(self) -> None:
        assert SetDownloadPrefs.type == "bool"
        assert SetDownloadPrefs.default is True

    def test_prefs_values(self) -> None:
        assert SetDownloadPrefs._prefs == {
            "auto_tmm_enabled": True,
            "torrent_content_layout": "Original",
        }

    def test_push_posts_preferences(self) -> None:
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        instance = SetDownloadPrefs(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()

        client.post.assert_called_once_with(
            "/api/v2/app/setPreferences",
            data={"json": json.dumps({"auto_tmm_enabled": True, "torrent_content_layout": "Original"})},
        )


# ---------------------------------------------------------------------------
# TestSetConnectionPrefs
# ---------------------------------------------------------------------------


class TestSetConnectionPrefs:
    def test_key(self) -> None:
        assert SetConnectionPrefs.key == "connection_prefs"

    def test_hidden(self) -> None:
        assert SetConnectionPrefs.hidden is True

    def test_guide_url(self) -> None:
        assert SetConnectionPrefs.guide_url is not None
        assert "trash-guides.info" in SetConnectionPrefs.guide_url

    def test_name_and_description(self) -> None:
        assert SetConnectionPrefs.name == "Connection Preferences"
        assert SetConnectionPrefs.description == "Disable UPnP, random port, and CSRF for *arr integration"

    def test_type_and_default(self) -> None:
        assert SetConnectionPrefs.type == "bool"
        assert SetConnectionPrefs.default is True

    def test_prefs_values(self) -> None:
        assert SetConnectionPrefs._prefs == {
            "upnp": False,
            "random_port": False,
            "web_ui_csrf_protection_enabled": False,
        }

    def test_push_posts_preferences(self) -> None:
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        instance = SetConnectionPrefs(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()

        client.post.assert_called_once_with(
            "/api/v2/app/setPreferences",
            data={"json": json.dumps({"upnp": False, "random_port": False, "web_ui_csrf_protection_enabled": False})},
        )


# ---------------------------------------------------------------------------
# TestSetBitTorrentPrefs
# ---------------------------------------------------------------------------


class TestSetBitTorrentPrefs:
    def test_key(self) -> None:
        assert SetBitTorrentPrefs.key == "bittorrent_prefs"

    def test_hidden(self) -> None:
        assert SetBitTorrentPrefs.hidden is True

    def test_guide_url(self) -> None:
        assert SetBitTorrentPrefs.guide_url is not None
        assert "trash-guides.info" in SetBitTorrentPrefs.guide_url

    def test_name_and_description(self) -> None:
        assert SetBitTorrentPrefs.name == "BitTorrent Preferences"
        assert SetBitTorrentPrefs.description == "Encryption, anonymous mode, tracker and seeding settings"

    def test_type_and_default(self) -> None:
        assert SetBitTorrentPrefs.type == "bool"
        assert SetBitTorrentPrefs.default is True

    def test_prefs_values(self) -> None:
        assert SetBitTorrentPrefs._prefs == {
            "encryption": 0,
            "anonymous_mode": False,
            "add_trackers_enabled": False,
            "max_ratio_enabled": False,
            "max_seeding_time_enabled": False,
        }

    def test_push_posts_preferences(self) -> None:
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        instance = SetBitTorrentPrefs(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()

        client.post.assert_called_once_with(
            "/api/v2/app/setPreferences",
            data={"json": json.dumps({
                "encryption": 0,
                "anonymous_mode": False,
                "add_trackers_enabled": False,
                "max_ratio_enabled": False,
                "max_seeding_time_enabled": False,
            })},
        )


# ---------------------------------------------------------------------------
# TestSetSpeedPrefs
# ---------------------------------------------------------------------------


class TestSetSpeedPrefs:
    def test_key(self) -> None:
        assert SetSpeedPrefs.key == "speed_prefs"

    def test_hidden(self) -> None:
        assert SetSpeedPrefs.hidden is True

    def test_guide_url(self) -> None:
        assert SetSpeedPrefs.guide_url is not None
        assert "trash-guides.info" in SetSpeedPrefs.guide_url

    def test_name_and_description(self) -> None:
        assert SetSpeedPrefs.name == "Speed Preferences"
        assert SetSpeedPrefs.description == "Rate limiting for uTP, TCP overhead, and LAN peers"

    def test_type_and_default(self) -> None:
        assert SetSpeedPrefs.type == "bool"
        assert SetSpeedPrefs.default is True

    def test_prefs_values(self) -> None:
        assert SetSpeedPrefs._prefs == {
            "limit_utp_rate": True,
            "limit_tcp_overhead": False,
            "limit_lan_peers": True,
        }

    def test_push_posts_preferences(self) -> None:
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        instance = SetSpeedPrefs(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()

        client.post.assert_called_once_with(
            "/api/v2/app/setPreferences",
            data={"json": json.dumps({"limit_utp_rate": True, "limit_tcp_overhead": False, "limit_lan_peers": True})},
        )


# ---------------------------------------------------------------------------
# TestQBittorrentServicePatchOrder
# ---------------------------------------------------------------------------


class TestQBittorrentServicePatchOrder:
    def test_patches_returns_correct_order(self) -> None:
        patches = QBittorrentService.patches()
        assert patches == [
            SetAuth,
            SetSavePath,
            SetTempPath,
            SetDownloadPrefs,
            SetConnectionPrefs,
            SetBitTorrentPrefs,
            SetSpeedPrefs,
            SetCategories,
        ]

    def test_patches_count(self) -> None:
        assert len(QBittorrentService.patches()) == 8

    def test_patches_returns_expected(self) -> None:
        assert len(QBittorrentService.patches()) == 8
