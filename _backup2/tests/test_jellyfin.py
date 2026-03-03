"""Tests for Jellyfin service and patches."""

from __future__ import annotations

from unittest.mock import MagicMock

import httpx

from services.base import Infra
from services.jellyfin.service import JellyfinService
from services.jellyfin.patches import SetLibraries


class TestJellyfinService:
    def test_class_attributes(self):
        assert JellyfinService.name == "jellyfin"
        assert JellyfinService.port == 8096

    def test_patches_returns_set_libraries(self):
        patches = JellyfinService.patches()
        assert len(patches) == 1
        assert patches[0] is SetLibraries

    def test_patches_returns_expected(self):
        assert len(JellyfinService.patches()) == 1

    def test_has_custom_authenticate(self):
        """authenticate() should be overridden (not the default no-op)."""
        import services.base
        assert JellyfinService.authenticate is not services.base.BaseService.authenticate

    def test_create_client_includes_mediabrowser_auth(self):
        infra = MagicMock(spec=Infra)
        svc = JellyfinService(infra)
        client = svc.create_client()
        assert "Authorization" in client.headers
        assert "MediaBrowser" in client.headers["Authorization"]
        client.close()

    def test_authenticate_runs_wizard_on_first_setup(self):
        infra = MagicMock(spec=Infra)
        svc = JellyfinService(infra)
        client = MagicMock(spec=httpx.Client)
        client.headers = {}

        # First login attempt fails (no user yet), second succeeds (after wizard)
        login_responses = [
            MagicMock(status_code=401),  # first _try_login fails
            MagicMock(status_code=200, json=lambda: {"AccessToken": "test-token"}),  # after wizard
        ]
        client.post.side_effect = [
            login_responses[0],  # first _try_login
            MagicMock(),  # wizard: /Startup/Configuration
            MagicMock(),  # wizard: /Startup/User
            MagicMock(),  # wizard: /Startup/RemoteAccess
            MagicMock(),  # wizard: /Startup/Complete
            login_responses[1],  # second _try_login
        ]

        result = svc.authenticate(client, {"username": "admin", "password": "pass"})
        assert result is True
        assert client.headers.get("X-MediaBrowser-Token") == "test-token"

    def test_authenticate_skips_wizard_if_already_done(self):
        infra = MagicMock(spec=Infra)
        svc = JellyfinService(infra)
        client = MagicMock(spec=httpx.Client)
        client.headers = {}

        # Login succeeds immediately
        client.post.return_value = MagicMock(
            status_code=200,
            json=lambda: {"AccessToken": "existing-token"},
        )

        result = svc.authenticate(client, {"username": "admin", "password": "pass"})
        assert result is True
        assert client.headers.get("X-MediaBrowser-Token") == "existing-token"
        # Should only have called POST once (login), not wizard endpoints
        assert client.post.call_count == 1


class TestSetLibraries:
    def test_class_attributes(self):
        assert SetLibraries.key == "libraries"
        assert SetLibraries.hidden is True
        assert SetLibraries.guide_url is not None

    def test_libraries_constants(self):
        from services.jellyfin.patches.libraries import _LIBRARIES

        assert len(_LIBRARIES) == 2
        names = [lib["name"] for lib in _LIBRARIES]
        assert "Movies" in names
        assert "TV Shows" in names

    def test_current_true_when_all_libraries_exist(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value = MagicMock(
            status_code=200,
            json=lambda: [{"Name": "Movies"}, {"Name": "TV Shows"}],
        )
        instance = SetLibraries(client, infra, {}, {})
        assert instance.current is True

    def test_current_false_when_libraries_missing(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value = MagicMock(
            status_code=200,
            json=lambda: [],
        )
        instance = SetLibraries(client, infra, {}, {})
        assert instance.current is False

    def test_push_creates_missing_libraries(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        # No existing libraries
        client.get.return_value = MagicMock(
            status_code=200,
            json=lambda: [],
        )
        instance = SetLibraries(client, infra, {}, {})
        instance.push()
        # Should have created both libraries
        assert client.post.call_count == 2

    def test_push_skips_existing_libraries(self):
        client = MagicMock(spec=httpx.Client)
        infra = MagicMock(spec=Infra)
        client.get.return_value = MagicMock(
            status_code=200,
            json=lambda: [{"Name": "Movies"}, {"Name": "TV Shows"}],
        )
        instance = SetLibraries(client, infra, {}, {})
        instance.push()
        client.post.assert_not_called()
