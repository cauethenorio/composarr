"""Tests for RadarrService and all 4 Radarr patches."""

import httpx
import respx
from httpx import Response

from services.radarr.service import RadarrService
from services.radarr.patches.credentials import SetCredentials
from services.radarr.patches.root_folders import SetRootFolders
from services.radarr.patches.download_client import SetDownloadClient
from services.radarr.patches.media_management import SetMediaManagement
from services.qbittorrent.service import QBittorrentService

BASE = "http://localhost:7878"
API = "/api/v3"


def _make_radarr(env, auth, arr_config_xml):
    arr_config_xml("radarr")
    return RadarrService(env, auth)


# ── Service basics ──


@respx.mock
def test_radarr_service_attributes(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    assert svc.name == "radarr"
    assert svc.port == 7878
    assert svc.root_folder == "/data/media/movies"
    assert svc.client.api_key == "test-api-key"


# ── SetCredentials ──


@respx.mock
def test_credentials_is_applied_true(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/host").mock(
        return_value=Response(200, json={"id": 1, "authenticationMethod": "forms"})
    )
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_credentials_is_applied_false(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/host").mock(
        return_value=Response(200, json={"id": 1, "authenticationMethod": "none"})
    )
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_credentials_apply(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/host").mock(
        return_value=Response(200, json={"id": 1, "authenticationMethod": "none"})
    )
    respx.put(f"{BASE}{API}/config/host/1").mock(return_value=Response(200))
    patch = SetCredentials(target=svc, env=env, auth=auth)
    patch.apply()
    assert respx.calls.call_count == 2


# ── SetRootFolders ──


@respx.mock
def test_root_folders_is_applied_true(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/rootfolder").mock(
        return_value=Response(200, json=[{"path": "/data/media/movies"}])
    )
    patch = SetRootFolders(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_root_folders_is_applied_false(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/rootfolder").mock(
        return_value=Response(200, json=[])
    )
    patch = SetRootFolders(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_root_folders_apply(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    respx.post(f"{BASE}{API}/rootfolder").mock(return_value=Response(201))
    patch = SetRootFolders(target=svc, env=env, auth=auth)
    patch.apply()
    assert respx.calls.call_count == 1


# ── SetDownloadClient ──


@respx.mock
def test_download_client_is_applied_true(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/downloadclient").mock(
        return_value=Response(200, json=[{"implementation": "QBittorrent"}])
    )
    qbt = QBittorrentService(env, auth)
    patch = SetDownloadClient(target=svc, env=env, auth=auth, qbittorrent=qbt)
    assert patch.is_applied() is True


@respx.mock
def test_download_client_is_applied_false(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/downloadclient").mock(
        return_value=Response(200, json=[])
    )
    qbt = QBittorrentService(env, auth)
    patch = SetDownloadClient(target=svc, env=env, auth=auth, qbittorrent=qbt)
    assert patch.is_applied() is False


@respx.mock
def test_download_client_apply(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    respx.post(f"{BASE}{API}/downloadclient").mock(return_value=Response(201))
    qbt = QBittorrentService(env, auth)
    patch = SetDownloadClient(target=svc, env=env, auth=auth, qbittorrent=qbt)
    patch.apply()
    assert respx.calls.call_count == 1


# ── SetMediaManagement ──


@respx.mock
def test_media_management_is_applied_true(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/mediamanagement").mock(
        return_value=Response(200, json={
            "id": 1,
            "copyUsingHardlinks": True,
            "importExtraFiles": True,
            "extraFileExtensions": "srt,nfo,sub,idx,ass,ssa",
        })
    )
    patch = SetMediaManagement(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_media_management_is_applied_false(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/mediamanagement").mock(
        return_value=Response(200, json={
            "id": 1,
            "copyUsingHardlinks": False,
            "importExtraFiles": False,
            "extraFileExtensions": "",
        })
    )
    patch = SetMediaManagement(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_media_management_apply(env, auth, arr_config_xml):
    svc = _make_radarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/mediamanagement").mock(
        return_value=Response(200, json={"id": 1, "copyUsingHardlinks": False})
    )
    respx.put(f"{BASE}{API}/config/mediamanagement/1").mock(
        return_value=Response(200)
    )
    patch = SetMediaManagement(target=svc, env=env, auth=auth)
    patch.apply()
    assert respx.calls.call_count == 2
