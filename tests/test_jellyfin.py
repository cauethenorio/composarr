"""Tests for JellyfinService and all 3 Jellyfin patches."""

import respx
from httpx import Response

from services.jellyfin.service import JellyfinService
from services.jellyfin.patches.credentials import SetCredentials
from services.jellyfin.patches.libraries import SetMoviesLibrary, SetTVShowsLibrary
from services.radarr.service import RadarrService
from services.sonarr.service import SonarrService

BASE = "http://localhost:8096"


def _make_jellyfin(env, auth):
    return JellyfinService(env, auth)


def _mock_auth():
    """Mock the authenticated() context manager login call."""
    respx.post(f"{BASE}/Users/AuthenticateByName").mock(
        return_value=Response(200, json={"AccessToken": "fake-token"})
    )


# ── Service basics ──


def test_jellyfin_service_attributes(env, auth):
    svc = _make_jellyfin(env, auth)
    assert svc.name == "jellyfin"
    assert svc.port == 8096
    assert svc.client is not None


# ── SetCredentials ──


@respx.mock
def test_credentials_is_applied_true(env, auth):
    svc = _make_jellyfin(env, auth)
    respx.post(f"{BASE}/Users/AuthenticateByName").mock(
        return_value=Response(200, json={"AccessToken": "some-token"})
    )
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_credentials_is_applied_false_no_token(env, auth):
    svc = _make_jellyfin(env, auth)
    respx.post(f"{BASE}/Users/AuthenticateByName").mock(
        return_value=Response(200, json={})
    )
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_credentials_is_applied_false_error(env, auth):
    svc = _make_jellyfin(env, auth)
    respx.post(f"{BASE}/Users/AuthenticateByName").mock(return_value=Response(401))
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_credentials_apply(env, auth):
    svc = _make_jellyfin(env, auth)
    # Mock all wizard endpoints
    respx.post(f"{BASE}/Startup/Configuration").mock(return_value=Response(204))
    respx.get(f"{BASE}/Startup/User").mock(return_value=Response(200, json={}))
    respx.post(f"{BASE}/Startup/User").mock(return_value=Response(204))
    respx.post(f"{BASE}/Startup/RemoteAccess").mock(return_value=Response(204))
    respx.post(f"{BASE}/Startup/Complete").mock(return_value=Response(204))
    # Mock the login call after wizard completes
    respx.post(f"{BASE}/Users/AuthenticateByName").mock(
        return_value=Response(200, json={"AccessToken": "new-token"})
    )
    patch = SetCredentials(target=svc, env=env, auth=auth)
    patch.apply()
    # 5 wizard calls + 1 login = 6
    assert respx.calls.call_count == 6


# ── SetMoviesLibrary ──


@respx.mock
def test_movies_library_is_applied_true(env, auth, arr_config_xml):
    svc = _make_jellyfin(env, auth)
    arr_config_xml("radarr")
    radarr = RadarrService(env, auth)
    _mock_auth()
    respx.get(f"{BASE}/Library/VirtualFolders").mock(
        return_value=Response(200, json=[{"Name": "Movies"}])
    )
    patch = SetMoviesLibrary(target=svc, env=env, auth=auth, radarr=radarr)
    assert patch.is_applied() is True


@respx.mock
def test_movies_library_is_applied_false(env, auth, arr_config_xml):
    svc = _make_jellyfin(env, auth)
    arr_config_xml("radarr")
    radarr = RadarrService(env, auth)
    _mock_auth()
    respx.get(f"{BASE}/Library/VirtualFolders").mock(
        return_value=Response(200, json=[])
    )
    patch = SetMoviesLibrary(target=svc, env=env, auth=auth, radarr=radarr)
    assert patch.is_applied() is False


@respx.mock
def test_movies_library_apply(env, auth, arr_config_xml):
    svc = _make_jellyfin(env, auth)
    arr_config_xml("radarr")
    radarr = RadarrService(env, auth)
    _mock_auth()
    respx.post(f"{BASE}/Library/VirtualFolders").mock(return_value=Response(204))
    patch = SetMoviesLibrary(target=svc, env=env, auth=auth, radarr=radarr)
    patch.apply()
    # 1 auth + 1 create library = 2
    assert respx.calls.call_count == 2


# ── SetTVShowsLibrary ──


@respx.mock
def test_tv_library_is_applied_true(env, auth, arr_config_xml):
    svc = _make_jellyfin(env, auth)
    arr_config_xml("sonarr")
    sonarr = SonarrService(env, auth)
    _mock_auth()
    respx.get(f"{BASE}/Library/VirtualFolders").mock(
        return_value=Response(200, json=[{"Name": "TV Shows"}])
    )
    patch = SetTVShowsLibrary(target=svc, env=env, auth=auth, sonarr=sonarr)
    assert patch.is_applied() is True


@respx.mock
def test_tv_library_is_applied_false(env, auth, arr_config_xml):
    svc = _make_jellyfin(env, auth)
    arr_config_xml("sonarr")
    sonarr = SonarrService(env, auth)
    _mock_auth()
    respx.get(f"{BASE}/Library/VirtualFolders").mock(
        return_value=Response(200, json=[])
    )
    patch = SetTVShowsLibrary(target=svc, env=env, auth=auth, sonarr=sonarr)
    assert patch.is_applied() is False


@respx.mock
def test_tv_library_apply(env, auth, arr_config_xml):
    svc = _make_jellyfin(env, auth)
    arr_config_xml("sonarr")
    sonarr = SonarrService(env, auth)
    _mock_auth()
    respx.post(f"{BASE}/Library/VirtualFolders").mock(return_value=Response(204))
    patch = SetTVShowsLibrary(target=svc, env=env, auth=auth, sonarr=sonarr)
    patch.apply()
    # 1 auth + 1 create library = 2
    assert respx.calls.call_count == 2
