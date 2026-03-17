"""Tests for ProwlarrService and all 4 Prowlarr patches."""

from unittest.mock import patch as mock_patch

import respx
from httpx import Response

from services.prowlarr.service import ProwlarrService
from services.prowlarr.patches.credentials import SetCredentials
from services.prowlarr.patches.app_profile import SetAppProfile
from services.prowlarr.patches.indexers import SetIndexers
from services.prowlarr.patches.sync_apps import SyncApps
from services.sonarr.service import SonarrService
from services.radarr.service import RadarrService

BASE = "http://localhost:9696"
API = "/api/v1"


def _make_prowlarr(env, auth, arr_config_xml):
    arr_config_xml("prowlarr")
    return ProwlarrService(env, auth)


# ── Service basics ──


@respx.mock
def test_prowlarr_service_attributes(env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    assert svc.name == "prowlarr"
    assert svc.port == 9696
    assert svc.api_version == "v1"
    assert svc.client.api_key == "test-api-key"


# ── SetCredentials ──


@respx.mock
def test_credentials_is_applied_true(env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/host").mock(
        return_value=Response(200, json={"id": 1, "authenticationMethod": "forms"})
    )
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_credentials_is_applied_false(env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/host").mock(
        return_value=Response(200, json={"id": 1, "authenticationMethod": "none"})
    )
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_credentials_apply(env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/host").mock(
        return_value=Response(200, json={"id": 1, "authenticationMethod": "none"})
    )
    respx.put(f"{BASE}{API}/config/host/1").mock(return_value=Response(200))
    patch = SetCredentials(target=svc, env=env, auth=auth)
    patch.apply()
    assert respx.calls.call_count == 2


# ── SetAppProfile ──


@respx.mock
def test_app_profile_is_applied_true(env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/appprofile").mock(
        return_value=Response(200, json=[{"name": "Public Trackers", "id": 1}])
    )
    patch = SetAppProfile(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_app_profile_is_applied_false(env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/appprofile").mock(
        return_value=Response(200, json=[{"name": "Standard", "id": 1}])
    )
    patch = SetAppProfile(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_app_profile_apply(env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    respx.post(f"{BASE}{API}/appprofile").mock(return_value=Response(201))
    patch = SetAppProfile(target=svc, env=env, auth=auth)
    patch.apply()
    assert respx.calls.call_count == 1


# ── SetIndexers ──


@respx.mock
@mock_patch("services.prowlarr.patches.indexers.ui")
def test_indexers_is_applied_true(mock_ui, env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    # All 5 default indexers present
    indexers = [
        {"fields": [{"name": "definitionFile", "value": name}]}
        for name in ["eztv", "yts", "limetorrents", "thepiratebay", "nyaasi"]
    ]
    respx.get(f"{BASE}{API}/indexer").mock(return_value=Response(200, json=indexers))
    patch = SetIndexers(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
@mock_patch("services.prowlarr.patches.indexers.ui")
def test_indexers_is_applied_false(mock_ui, env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/indexer").mock(return_value=Response(200, json=[]))
    patch = SetIndexers(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
@mock_patch("services.prowlarr.patches.indexers.ui")
def test_indexers_apply(mock_ui, env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    # No existing indexers
    respx.get(f"{BASE}{API}/indexer").mock(return_value=Response(200, json=[]))
    # App profile for profile ID lookup
    respx.get(f"{BASE}{API}/appprofile").mock(
        return_value=Response(200, json=[{"name": "Public Trackers", "id": 2}])
    )
    # Mock create for each of 5 default indexers
    respx.post(f"{BASE}{API}/indexer").mock(return_value=Response(201))
    patch = SetIndexers(target=svc, env=env, auth=auth)
    patch.apply()
    # 1 GET indexer + 1 GET appprofile + 5 POST indexer = 7
    assert respx.calls.call_count == 7


@respx.mock
@mock_patch("services.prowlarr.patches.indexers.ui")
def test_indexers_apply_skips_existing(mock_ui, env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    # 3 of 5 already exist
    existing = [
        {"fields": [{"name": "definitionFile", "value": name}]}
        for name in ["eztv", "yts", "limetorrents"]
    ]
    respx.get(f"{BASE}{API}/indexer").mock(return_value=Response(200, json=existing))
    respx.get(f"{BASE}{API}/appprofile").mock(
        return_value=Response(200, json=[{"name": "Public Trackers", "id": 2}])
    )
    respx.post(f"{BASE}{API}/indexer").mock(return_value=Response(201))
    patch = SetIndexers(target=svc, env=env, auth=auth)
    patch.apply()
    # 1 GET indexer + 1 GET appprofile + 2 POST (only thepiratebay + nyaasi)
    assert respx.calls.call_count == 4


@respx.mock
@mock_patch("services.prowlarr.patches.indexers.ui")
def test_indexers_apply_handles_error(mock_ui, env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/indexer").mock(return_value=Response(200, json=[]))
    respx.get(f"{BASE}{API}/appprofile").mock(
        return_value=Response(200, json=[{"name": "Public Trackers", "id": 2}])
    )
    # First create succeeds, rest fail
    respx.post(f"{BASE}{API}/indexer").mock(
        side_effect=[
            Response(201),
            Response(500),
            Response(500),
            Response(500),
            Response(500),
        ]
    )
    patch = SetIndexers(target=svc, env=env, auth=auth)
    patch.apply()
    # ui.print_patch_error called for each failure (4 times)
    assert mock_ui.print_patch_error.call_count == 4


# ── SyncApps ──


@respx.mock
def test_sync_apps_is_applied_true(env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/applications").mock(
        return_value=Response(
            200,
            json=[
                {"implementation": "Sonarr"},
                {"implementation": "Radarr"},
            ],
        )
    )
    arr_config_xml("sonarr")
    sonarr = SonarrService(env, auth)
    arr_config_xml("radarr")
    radarr = RadarrService(env, auth)
    patch = SyncApps(target=svc, env=env, auth=auth, sonarr=sonarr, radarr=radarr)
    assert patch.is_applied() is True


@respx.mock
def test_sync_apps_is_applied_false(env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/applications").mock(return_value=Response(200, json=[]))
    arr_config_xml("sonarr")
    sonarr = SonarrService(env, auth)
    arr_config_xml("radarr")
    radarr = RadarrService(env, auth)
    patch = SyncApps(target=svc, env=env, auth=auth, sonarr=sonarr, radarr=radarr)
    assert patch.is_applied() is False


@respx.mock
def test_sync_apps_apply(env, auth, arr_config_xml):
    svc = _make_prowlarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/applications").mock(return_value=Response(200, json=[]))
    respx.post(f"{BASE}{API}/applications").mock(return_value=Response(201))
    arr_config_xml("sonarr")
    sonarr = SonarrService(env, auth)
    arr_config_xml("radarr")
    radarr = RadarrService(env, auth)
    patch = SyncApps(target=svc, env=env, auth=auth, sonarr=sonarr, radarr=radarr)
    patch.apply()
    # 1 GET applications + 2 POST (sonarr + radarr)
    assert respx.calls.call_count == 3
