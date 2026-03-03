"""Tests for Prowlarr patches and integration with Setup/Sync flows."""

from __future__ import annotations

from pathlib import Path

import yaml

from flow.core import FlowContext
from flow.setup import CollectSettingsStep, SaveSettingsStep
from services.prowlarr.patches import POPULAR_INDEXERS, SetAppProfile, SetAuth, SetIndexers, SyncApps
from services.prowlarr.service import ProwlarrService


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _write_compose_and_env(output_dir: Path, services: set[str]) -> None:
    compose_data = {"services": {name: {"image": f"test/{name}"} for name in services}}
    (output_dir / "docker-compose.yml").write_text(yaml.dump(compose_data))
    (output_dir / ".env").write_text(
        "PUID=1000\nPGID=1000\nTZ=UTC\nCONFIG_DIR=./config\nMEDIA_DIR=/mnt/data\n"
    )


# ---------------------------------------------------------------------------
# TestSetIndexers
# ---------------------------------------------------------------------------


class TestSetIndexers:
    def test_class_attributes(self) -> None:
        assert SetIndexers.key == "indexers"
        assert SetIndexers.type == "multi_choice"
        assert SetIndexers.choices is POPULAR_INDEXERS
        assert SetIndexers.default == ["eztv", "yts"]

    def test_choices_structure(self) -> None:
        for choice in SetIndexers.choices:
            assert "name" in choice
            assert "display_name" in choice
            assert "description" in choice

    def test_choices_count(self) -> None:
        assert len(SetIndexers.choices) == 6


# ---------------------------------------------------------------------------
# TestSyncApps
# ---------------------------------------------------------------------------


class TestSyncApps:
    def test_hidden(self) -> None:
        assert SyncApps.hidden is True

    def test_class_attributes(self) -> None:
        assert SyncApps.key == "sync_apps"
        assert SyncApps.type == "bool"
        assert SyncApps.default is True


# ---------------------------------------------------------------------------
# TestProwlarrService
# ---------------------------------------------------------------------------


class TestSetAuth:
    def test_class_attributes(self) -> None:
        assert SetAuth.key == "auth"
        assert SetAuth.type == "bool"
        assert SetAuth.hidden is True


class TestProwlarrService:
    def test_patches_returns_all(self) -> None:
        patches = ProwlarrService.patches()
        assert patches == [SetAuth, SetAppProfile, SetIndexers, SyncApps]


# ---------------------------------------------------------------------------
# TestCollectSettingsStepWithProwlarr
# ---------------------------------------------------------------------------


class TestCollectSettingsStepWithProwlarr:
    def test_includes_indexers_field(self, tmp_output_dir: Path) -> None:
        _write_compose_and_env(tmp_output_dir, {"prowlarr"})
        step = CollectSettingsStep(output_dir=tmp_output_dir)

        fields = step.inputs(FlowContext(output_dir=tmp_output_dir))
        by_key = {f.key: f for f in fields}

        assert "setting.prowlarr.indexers" in by_key
        field = by_key["setting.prowlarr.indexers"]
        assert field.type == "multi_choice"
        assert field.choices is POPULAR_INDEXERS

    def test_excludes_hidden_sync_apps(self, tmp_output_dir: Path) -> None:
        _write_compose_and_env(tmp_output_dir, {"prowlarr"})
        step = CollectSettingsStep(output_dir=tmp_output_dir)

        fields = step.inputs(FlowContext(output_dir=tmp_output_dir))
        keys = {f.key for f in fields}

        assert "setting.prowlarr.sync_apps" not in keys


# ---------------------------------------------------------------------------
# TestSaveSettingsStepSetConversion
# ---------------------------------------------------------------------------


class TestSaveSettingsStepSetConversion:
    def test_converts_sets_to_sorted_lists(self, tmp_output_dir: Path) -> None:
        step = SaveSettingsStep()

        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("selected_services", {"prowlarr"})
        ctx.set("shared_auth", {"username": "admin", "password": "secret"})
        ctx.set("service_settings", {
            "prowlarr": {"indexers": {"yts", "eztv", "1337x"}},
        })

        list(step.execute(ctx))

        data = yaml.safe_load((tmp_output_dir / "composarr-settings.yaml").read_text())
        indexers = data["services"]["prowlarr"]["indexers"]
        assert isinstance(indexers, list)
        assert indexers == ["1337x", "eztv", "yts"]


# ---------------------------------------------------------------------------
# TestSetAppProfile
# ---------------------------------------------------------------------------


class TestSetAppProfile:
    def test_class_attributes(self) -> None:
        assert SetAppProfile.key == "app_profile"
        assert SetAppProfile.hidden is True
        assert SetAppProfile.guide_url is not None
        assert "trash-guides.info" in SetAppProfile.guide_url

    def test_profile_name(self) -> None:
        assert SetAppProfile.PROFILE_NAME == "Public Trackers"

    def test_min_seeders(self) -> None:
        assert SetAppProfile.MIN_SEEDERS == 25

    def test_current_returns_seeders_count(self) -> None:
        from unittest.mock import MagicMock
        import httpx
        from services.base import Infra
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = [
            {"name": "Public Trackers", "minimumSeeders": 25}
        ]
        instance = SetAppProfile(client=client, infra=infra, shared_auth={}, saved_config={})
        assert instance.current == 25

    def test_current_returns_none_when_missing(self) -> None:
        from unittest.mock import MagicMock
        import httpx
        from services.base import Infra
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = []
        instance = SetAppProfile(client=client, infra=infra, shared_auth={}, saved_config={})
        assert instance.current is None

    def test_push_creates_profile(self) -> None:
        from unittest.mock import MagicMock
        import httpx
        from services.base import Infra
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = []
        instance = SetAppProfile(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()
        client.post.assert_called_once()
        payload = client.post.call_args.kwargs["json"]
        assert payload["name"] == "Public Trackers"
        assert payload["minimumSeeders"] == 25

    def test_push_skips_if_exists(self) -> None:
        from unittest.mock import MagicMock
        import httpx
        from services.base import Infra
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value.json.return_value = [
            {"name": "Public Trackers", "minimumSeeders": 25}
        ]
        instance = SetAppProfile(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()
        client.post.assert_not_called()


# ---------------------------------------------------------------------------
# TestSetIndexersProfileLookup
# ---------------------------------------------------------------------------


class TestSetIndexersProfileLookup:
    def test_get_profile_id_finds_public_trackers(self) -> None:
        from unittest.mock import MagicMock, patch
        import httpx
        from services.base import Infra
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        instance = SetIndexers(client=client, infra=infra, shared_auth={}, saved_config={})
        # Mock the profile lookup
        with patch.object(client, 'get') as mock_get:
            mock_get.return_value.json.return_value = [
                {"id": 5, "name": "Public Trackers"}
            ]
            profile_id = instance._get_profile_id()
            assert profile_id == 5

    def test_get_profile_id_falls_back_to_1(self) -> None:
        from unittest.mock import MagicMock, patch
        import httpx
        from services.base import Infra
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        instance = SetIndexers(client=client, infra=infra, shared_auth={}, saved_config={})
        with patch.object(client, 'get') as mock_get:
            mock_get.return_value.json.return_value = []
            profile_id = instance._get_profile_id()
            assert profile_id == 1
