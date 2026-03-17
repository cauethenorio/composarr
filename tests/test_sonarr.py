"""Tests for SonarrService and all 5 Sonarr patches."""

import httpx
import respx
from httpx import Response

from services.sonarr.service import SonarrService
from services.sonarr.patches.credentials import SetCredentials
from services.sonarr.patches.root_folders import SetRootFolders
from services.sonarr.patches.download_client import SetDownloadClient
from services.sonarr.patches.media_management import SetMediaManagement
from services.sonarr.patches.jellyfin_notification import SetJellyfinNotification
from services.qbittorrent.service import QBittorrentService
from services.jellyfin.service import JellyfinService

BASE = "http://localhost:8989"
API = "/api/v3"


def _make_sonarr(env, auth, arr_config_xml):
    arr_config_xml("sonarr")
    return SonarrService(env, auth)


# ── Service basics ──


@respx.mock
def test_sonarr_service_attributes(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    assert svc.name == "sonarr"
    assert svc.port == 8989
    assert svc.root_folder == "/data/media/tv"
    assert svc.client.api_key == "test-api-key"


# ── SetCredentials ──


@respx.mock
def test_credentials_is_applied_true(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/host").mock(
        return_value=Response(200, json={"id": 1, "authenticationMethod": "forms"})
    )
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_credentials_is_applied_false(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/host").mock(
        return_value=Response(200, json={"id": 1, "authenticationMethod": "none"})
    )
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_credentials_apply(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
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
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/rootfolder").mock(
        return_value=Response(200, json=[{"path": "/data/media/tv"}])
    )
    patch = SetRootFolders(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_root_folders_is_applied_false(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/rootfolder").mock(
        return_value=Response(200, json=[])
    )
    patch = SetRootFolders(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_root_folders_apply(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.post(f"{BASE}{API}/rootfolder").mock(return_value=Response(201))
    patch = SetRootFolders(target=svc, env=env, auth=auth)
    patch.apply()
    assert respx.calls.call_count == 1


# ── SetDownloadClient ──


@respx.mock
def test_download_client_is_applied_true(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/downloadclient").mock(
        return_value=Response(200, json=[{"implementation": "QBittorrent"}])
    )
    qbt = QBittorrentService(env, auth)
    patch = SetDownloadClient(target=svc, env=env, auth=auth, qbittorrent=qbt)
    assert patch.is_applied() is True


@respx.mock
def test_download_client_is_applied_false(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/downloadclient").mock(
        return_value=Response(200, json=[])
    )
    qbt = QBittorrentService(env, auth)
    patch = SetDownloadClient(target=svc, env=env, auth=auth, qbittorrent=qbt)
    assert patch.is_applied() is False


@respx.mock
def test_download_client_apply(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.post(f"{BASE}{API}/downloadclient").mock(return_value=Response(201))
    qbt = QBittorrentService(env, auth)
    patch = SetDownloadClient(target=svc, env=env, auth=auth, qbittorrent=qbt)
    patch.apply()
    assert respx.calls.call_count == 1


# ── SetMediaManagement ──


@respx.mock
def test_media_management_is_applied_true(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/mediamanagement").mock(
        return_value=Response(200, json={
            "id": 1,
            "copyUsingHardlinks": True,
            "importExtraFiles": True,
        })
    )
    patch = SetMediaManagement(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_media_management_is_applied_false(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/mediamanagement").mock(
        return_value=Response(200, json={
            "id": 1,
            "copyUsingHardlinks": False,
            "importExtraFiles": False,
        })
    )
    patch = SetMediaManagement(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_media_management_apply(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/config/mediamanagement").mock(
        return_value=Response(200, json={"id": 1, "copyUsingHardlinks": False})
    )
    respx.put(f"{BASE}{API}/config/mediamanagement/1").mock(
        return_value=Response(200)
    )
    patch = SetMediaManagement(target=svc, env=env, auth=auth)
    patch.apply()
    assert respx.calls.call_count == 2


# ── SetJellyfinNotification ──


JELLYFIN_BASE = "http://localhost:8096"


@respx.mock
def test_jellyfin_notification_is_applied_true(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/notification").mock(
        return_value=Response(200, json=[{"implementation": "MediaBrowser"}])
    )
    jf = JellyfinService(env, auth)
    patch = SetJellyfinNotification(target=svc, env=env, auth=auth, jellyfin=jf)
    assert patch.is_applied() is True


@respx.mock
def test_jellyfin_notification_is_applied_false(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    respx.get(f"{BASE}{API}/notification").mock(
        return_value=Response(200, json=[])
    )
    jf = JellyfinService(env, auth)
    patch = SetJellyfinNotification(target=svc, env=env, auth=auth, jellyfin=jf)
    assert patch.is_applied() is False


@respx.mock
def test_jellyfin_notification_apply(env, auth, arr_config_xml):
    svc = _make_sonarr(env, auth, arr_config_xml)
    jf = JellyfinService(env, auth)

    # Mock Jellyfin authenticated() context: login + create_api_key
    respx.post(f"{JELLYFIN_BASE}/Users/AuthenticateByName").mock(
        return_value=Response(200, json={"AccessToken": "fake-jf-token"})
    )
    respx.post(f"{JELLYFIN_BASE}/Auth/Keys").mock(return_value=Response(204))
    respx.get(f"{JELLYFIN_BASE}/Auth/Keys").mock(
        return_value=Response(200, json={
            "Items": [{"AppName": "Sonarr", "AccessToken": "sonarr-api-key"}]
        })
    )
    # Mock Sonarr create notification
    respx.post(f"{BASE}{API}/notification").mock(return_value=Response(201))

    patch = SetJellyfinNotification(target=svc, env=env, auth=auth, jellyfin=jf)
    patch.apply()
    # Jellyfin auth + create key + get keys + sonarr notification = 4 calls
    assert respx.calls.call_count == 4
