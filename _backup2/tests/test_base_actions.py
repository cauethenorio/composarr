"""Tests for Patch ABC, guide_url, and shared *arr base patch classes."""

from __future__ import annotations

from unittest.mock import MagicMock

import httpx
import pytest

from services.base import (
    BaseSetMediaManagement,
    BaseSetNaming,
    BaseSetQualityDefs,
    Infra,
    Patch,
)


# ---------------------------------------------------------------------------
# Patch Helpers
# ---------------------------------------------------------------------------

class _ConcretePatch(Patch[str]):
    key = "test"
    name = "Test"
    description = "A test patch"
    type = "str"
    default = "fallback"

    def push(self) -> None:
        pass


class _PatchWithGuide(Patch[str]):
    key = "guide"
    name = "Guide"
    description = "Has a guide"
    type = "str"
    default = ""
    guide_url = "https://example.com/guide"

    def push(self) -> None:
        pass


# ---------------------------------------------------------------------------
# Patch ABC basics
# ---------------------------------------------------------------------------

class TestPatchABC:
    def test_cannot_instantiate_abstract(self):
        with pytest.raises(TypeError):
            Patch(
                client=MagicMock(), infra=MagicMock(), shared_auth={},
                saved_config={},
            )

    def test_concrete_instantiation(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        patch = _ConcretePatch(
            client=client, infra=infra, shared_auth={},
            saved_config={},
        )
        assert patch.client is client
        assert patch.infra is infra

    def test_desired_reads_from_saved_config(self):
        patch = _ConcretePatch(
            client=MagicMock(), infra=MagicMock(), shared_auth={},
            saved_config={"test": "from_yaml"},
        )
        assert patch.desired == "from_yaml"

    def test_desired_falls_back_to_default(self):
        patch = _ConcretePatch(
            client=MagicMock(), infra=MagicMock(), shared_auth={},
            saved_config={},
        )
        assert patch.desired == "fallback"

    def test_desired_reads_nested_key(self):
        """Dotted keys like 'auth.username' should resolve from nested dicts."""
        class _NestedPatch(Patch[str]):
            key = "auth.username"
            name = "Username"
            description = ""
            type = "str"
            default = "admin"
            def push(self): pass

        patch = _NestedPatch(
            client=MagicMock(), infra=MagicMock(), shared_auth={},
            saved_config={"auth": {"username": "myuser"}},
        )
        assert patch.desired == "myuser"

    def test_current_returns_default(self):
        patch = _ConcretePatch(
            client=MagicMock(), infra=MagicMock(), shared_auth={},
            saved_config={},
        )
        assert patch.current == "fallback"

    def test_is_dirty_when_different(self):
        patch = _ConcretePatch(
            client=MagicMock(), infra=MagicMock(), shared_auth={},
            saved_config={"test": "changed"},
        )
        assert patch.is_dirty is True

    def test_is_not_dirty_when_same(self):
        patch = _ConcretePatch(
            client=MagicMock(), infra=MagicMock(), shared_auth={},
            saved_config={"test": "fallback"},
        )
        assert patch.is_dirty is False

    def test_pull_writes_current_to_saved_config(self):
        saved = {"test": "old"}
        patch = _ConcretePatch(
            client=MagicMock(), infra=MagicMock(), shared_auth={},
            saved_config=saved,
        )
        patch.pull()
        assert saved["test"] == "fallback"

    def test_pull_creates_nested_keys(self):
        class _NestedPatch(Patch[str]):
            key = "auth.username"
            name = "Username"
            description = ""
            type = "str"
            default = "admin"
            def push(self): pass

        saved: dict = {}
        patch = _NestedPatch(
            client=MagicMock(), infra=MagicMock(), shared_auth={},
            saved_config=saved,
        )
        patch.pull()
        assert saved == {"auth": {"username": "admin"}}

    def test_services_dict_default_empty(self):
        patch = _ConcretePatch(
            client=MagicMock(), infra=MagicMock(), shared_auth={},
            saved_config={},
        )
        assert patch.services == {}

    def test_services_dict_injected(self):
        fake_svc = MagicMock()
        patch = _ConcretePatch(
            client=MagicMock(), infra=MagicMock(), shared_auth={},
            saved_config={}, services={"sonarr": fake_svc},
        )
        assert patch.services["sonarr"] is fake_svc

    def test_depends_on_default_empty(self):
        assert _ConcretePatch.depends_on == set()


class TestPatchGuideUrl:
    def test_default_guide_url_is_none(self):
        assert _ConcretePatch.guide_url is None

    def test_subclass_can_set_guide_url(self):
        assert _PatchWithGuide.guide_url == "https://example.com/guide"


# ---------------------------------------------------------------------------
# BaseSetNaming
# ---------------------------------------------------------------------------

class TestBaseSetNaming:
    def test_hidden_is_true(self):
        assert BaseSetNaming.hidden is True

    def test_metadata(self):
        assert BaseSetNaming.key == "naming"
        assert BaseSetNaming.name == "Naming Scheme"
        assert BaseSetNaming.type == "bool"
        assert BaseSetNaming.default is True

    def test_has_api_version(self):
        assert BaseSetNaming.api_version == "v3"

    def test_naming_config_raises(self):
        """naming_config() must be overridden by subclasses."""
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        instance = BaseSetNaming.__new__(BaseSetNaming)
        instance.client = client
        instance.infra = infra
        instance.shared_auth = {}
        instance._saved_config = {}
        instance.services = {}
        with pytest.raises(NotImplementedError):
            instance.naming_config()

    def test_current_calls_api(self):
        """current should GET the naming config endpoint."""
        client = MagicMock(spec=httpx.Client)
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"id": 1, "renameEpisodes": True}
        client.get.return_value = mock_resp

        infra = MagicMock(spec=Infra)
        instance = BaseSetNaming.__new__(BaseSetNaming)
        instance.client = client
        instance.infra = infra
        instance.shared_auth = {}
        instance._saved_config = {}
        instance.services = {}

        result = instance.current
        client.get.assert_called_once_with("/api/v3/config/naming")
        assert result == {"id": 1, "renameEpisodes": True}


# ---------------------------------------------------------------------------
# BaseSetQualityDefs
# ---------------------------------------------------------------------------

class TestBaseSetQualityDefs:
    def test_hidden_is_true(self):
        assert BaseSetQualityDefs.hidden is True

    def test_metadata(self):
        assert BaseSetQualityDefs.key == "quality_defs"
        assert BaseSetQualityDefs.name == "Quality Definitions"
        assert BaseSetQualityDefs.type == "bool"
        assert BaseSetQualityDefs.default is True

    def test_has_api_version(self):
        assert BaseSetQualityDefs.api_version == "v3"

    def test_quality_sizes_raises(self):
        """quality_sizes() must be overridden by subclasses."""
        instance = BaseSetQualityDefs.__new__(BaseSetQualityDefs)
        instance.client = MagicMock(spec=httpx.Client)
        instance.infra = MagicMock(spec=Infra)
        instance.shared_auth = {}
        with pytest.raises(NotImplementedError):
            instance.quality_sizes()


# ---------------------------------------------------------------------------
# BaseSetMediaManagement
# ---------------------------------------------------------------------------

class TestBaseSetMediaManagement:
    def test_hidden_is_true(self):
        assert BaseSetMediaManagement.hidden is True

    def test_has_guide_url(self):
        assert BaseSetMediaManagement.guide_url is not None
        assert "trash-guides.info" in BaseSetMediaManagement.guide_url

    def test_metadata(self):
        assert BaseSetMediaManagement.key == "media_management"
        assert BaseSetMediaManagement.name == "Media Management"
        assert BaseSetMediaManagement.type == "bool"
        assert BaseSetMediaManagement.default is True

    def test_has_api_version(self):
        assert BaseSetMediaManagement.api_version == "v3"

    def test_push_sets_correct_fields(self):
        """push() should GET config, update fields, PUT back."""
        client = MagicMock(spec=httpx.Client)
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "id": 1,
            "downloadPropersAndRepacks": "preferAndUpgrade",
            "copyUsingHardlinks": False,
            "importExtraFiles": False,
            "extraFileExtensions": "",
        }
        client.get.return_value = mock_resp

        infra = MagicMock(spec=Infra)
        instance = BaseSetMediaManagement(client=client, infra=infra, shared_auth={}, saved_config={})
        instance.push()

        client.get.assert_called_once_with("/api/v3/config/mediamanagement")
        put_call = client.put.call_args
        assert put_call is not None
        url = put_call[0][0]
        assert url == "/api/v3/config/mediamanagement/1"
        payload = put_call[1]["json"]
        assert payload["downloadPropersAndRepacks"] == "doNotPrefer"
        assert payload["copyUsingHardlinks"] is True
        assert payload["importExtraFiles"] is True
        assert payload["extraFileExtensions"] == "srt,nfo,sub,idx,ass,ssa"
