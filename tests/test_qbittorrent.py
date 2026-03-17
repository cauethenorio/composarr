"""Tests for QBittorrentService and all 8 qBittorrent patches."""

from unittest.mock import patch as mock_patch, MagicMock

import respx
from httpx import Response

from services.qbittorrent.service import QBittorrentService
from services.qbittorrent.patches.credentials import SetCredentials
from services.qbittorrent.patches.save_path import SetSavePath
from services.qbittorrent.patches.download_prefs import SetDownloadPrefs
from services.qbittorrent.patches.connection_prefs import SetConnectionPrefs
from services.qbittorrent.patches.bittorrent_prefs import SetBitTorrentPrefs
from services.qbittorrent.patches.speed_prefs import SetSpeedPrefs
from services.qbittorrent.patches.categories import SetMoviesCategory, SetTvCategory
from services.sonarr.service import SonarrService
from services.radarr.service import RadarrService

BASE = "http://localhost:8080"
LOGIN = f"{BASE}/api/v2/auth/login"
PREFS = f"{BASE}/api/v2/app/preferences"
SET_PREFS = f"{BASE}/api/v2/app/setPreferences"
CATEGORIES = f"{BASE}/api/v2/torrents/categories"
CREATE_CAT = f"{BASE}/api/v2/torrents/createCategory"


def _make_qbt(env, auth):
    return QBittorrentService(env, auth)


def _mock_login():
    """Mock the qBittorrent login endpoint used by authenticated()."""
    respx.post(LOGIN).mock(return_value=Response(200, text="Ok."))


# ── Service basics ──


@respx.mock
def test_qbt_service_attributes(env, auth):
    svc = _make_qbt(env, auth)
    assert svc.name == "qbittorrent"
    assert svc.port == 8080


# ── SetCredentials ──


@respx.mock
def test_credentials_is_applied_true(env, auth):
    svc = _make_qbt(env, auth)
    # login() POSTs to /api/v2/auth/login on the default http client
    respx.post(LOGIN).mock(return_value=Response(200, text="Ok."))
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_credentials_is_applied_false(env, auth):
    svc = _make_qbt(env, auth)
    respx.post(LOGIN).mock(return_value=Response(200, text="Fails."))
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_credentials_apply(env, auth):
    svc = _make_qbt(env, auth)
    # Mock login endpoint for authenticated() context manager (called twice)
    _mock_login()
    # Mock set_preferences for password change
    respx.post(SET_PREFS).mock(return_value=Response(200))

    docker_log = "temporary password is provided for this session: abc123\n"
    mock_result = MagicMock()
    mock_result.stdout = docker_log

    patch = SetCredentials(target=svc, env=env, auth=auth)
    with mock_patch("subprocess.run", return_value=mock_result):
        patch.apply()


@respx.mock
def test_credentials_apply_no_temp_password(env, auth):
    svc = _make_qbt(env, auth)
    mock_result = MagicMock()
    mock_result.stdout = "no relevant log output\n"

    patch = SetCredentials(target=svc, env=env, auth=auth)
    with mock_patch("subprocess.run", return_value=mock_result):
        try:
            patch.apply()
            assert False, "Should have raised RuntimeError"
        except RuntimeError as e:
            assert "temp password" in str(e).lower()


# ── PreferencesPatch helpers ──
# All preference patches share the same PreferencesPatch base:
# is_applied: authenticated() -> get_preferences() -> check keys match
# apply: authenticated() -> set_preferences(self._prefs)


# ── SetSavePath ──


@respx.mock
def test_save_path_is_applied_true(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(PREFS).mock(
        return_value=Response(200, json={"save_path": "/data/torrents"})
    )
    patch = SetSavePath(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_save_path_is_applied_false(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(PREFS).mock(return_value=Response(200, json={"save_path": "/downloads"}))
    patch = SetSavePath(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_save_path_apply(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.post(SET_PREFS).mock(return_value=Response(200))
    patch = SetSavePath(target=svc, env=env, auth=auth)
    patch.apply()


# ── SetDownloadPrefs ──


@respx.mock
def test_download_prefs_is_applied_true(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(PREFS).mock(
        return_value=Response(
            200,
            json={
                "auto_tmm_enabled": True,
                "torrent_content_layout": "Original",
            },
        )
    )
    patch = SetDownloadPrefs(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_download_prefs_is_applied_false(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(PREFS).mock(
        return_value=Response(
            200,
            json={
                "auto_tmm_enabled": False,
                "torrent_content_layout": "Original",
            },
        )
    )
    patch = SetDownloadPrefs(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_download_prefs_apply(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.post(SET_PREFS).mock(return_value=Response(200))
    patch = SetDownloadPrefs(target=svc, env=env, auth=auth)
    patch.apply()


# ── SetConnectionPrefs ──


@respx.mock
def test_connection_prefs_is_applied_true(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(PREFS).mock(
        return_value=Response(
            200,
            json={
                "upnp": False,
                "random_port": False,
                "web_ui_csrf_protection_enabled": False,
            },
        )
    )
    patch = SetConnectionPrefs(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_connection_prefs_is_applied_false(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(PREFS).mock(
        return_value=Response(
            200,
            json={
                "upnp": True,
                "random_port": False,
                "web_ui_csrf_protection_enabled": False,
            },
        )
    )
    patch = SetConnectionPrefs(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_connection_prefs_apply(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.post(SET_PREFS).mock(return_value=Response(200))
    patch = SetConnectionPrefs(target=svc, env=env, auth=auth)
    patch.apply()


# ── SetBitTorrentPrefs ──


@respx.mock
def test_bittorrent_prefs_is_applied_true(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(PREFS).mock(
        return_value=Response(
            200,
            json={
                "encryption": 0,
                "anonymous_mode": False,
                "add_trackers_enabled": False,
                "max_ratio_enabled": False,
                "max_seeding_time_enabled": False,
            },
        )
    )
    patch = SetBitTorrentPrefs(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_bittorrent_prefs_is_applied_false(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(PREFS).mock(
        return_value=Response(
            200,
            json={
                "encryption": 1,
                "anonymous_mode": False,
                "add_trackers_enabled": False,
                "max_ratio_enabled": False,
                "max_seeding_time_enabled": False,
            },
        )
    )
    patch = SetBitTorrentPrefs(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_bittorrent_prefs_apply(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.post(SET_PREFS).mock(return_value=Response(200))
    patch = SetBitTorrentPrefs(target=svc, env=env, auth=auth)
    patch.apply()


# ── SetSpeedPrefs ──


@respx.mock
def test_speed_prefs_is_applied_true(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(PREFS).mock(
        return_value=Response(
            200,
            json={
                "limit_utp_rate": True,
                "limit_tcp_overhead": False,
                "limit_lan_peers": True,
            },
        )
    )
    patch = SetSpeedPrefs(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_speed_prefs_is_applied_false(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(PREFS).mock(
        return_value=Response(
            200,
            json={
                "limit_utp_rate": False,
                "limit_tcp_overhead": False,
                "limit_lan_peers": True,
            },
        )
    )
    patch = SetSpeedPrefs(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_speed_prefs_apply(env, auth):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.post(SET_PREFS).mock(return_value=Response(200))
    patch = SetSpeedPrefs(target=svc, env=env, auth=auth)
    patch.apply()


# ── SetMoviesCategory ──


@respx.mock
def test_movies_category_is_applied_true(env, auth, arr_config_xml):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(CATEGORIES).mock(
        return_value=Response(
            200,
            json={"movies": {"name": "movies", "savePath": "/data/torrents/movies/"}},
        )
    )
    arr_config_xml("radarr")
    radarr = RadarrService(env, auth)
    patch = SetMoviesCategory(target=svc, env=env, auth=auth, radarr=radarr)
    assert patch.is_applied() is True


@respx.mock
def test_movies_category_is_applied_false(env, auth, arr_config_xml):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(CATEGORIES).mock(return_value=Response(200, json={}))
    arr_config_xml("radarr")
    radarr = RadarrService(env, auth)
    patch = SetMoviesCategory(target=svc, env=env, auth=auth, radarr=radarr)
    assert patch.is_applied() is False


@respx.mock
def test_movies_category_apply(env, auth, arr_config_xml):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(CATEGORIES).mock(return_value=Response(200, json={}))
    respx.post(CREATE_CAT).mock(return_value=Response(200))
    arr_config_xml("radarr")
    radarr = RadarrService(env, auth)
    patch = SetMoviesCategory(target=svc, env=env, auth=auth, radarr=radarr)
    patch.apply()


# ── SetTvCategory ──


@respx.mock
def test_tv_category_is_applied_true(env, auth, arr_config_xml):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(CATEGORIES).mock(
        return_value=Response(
            200, json={"tv": {"name": "tv", "savePath": "/data/torrents/tv/"}}
        )
    )
    arr_config_xml("sonarr")
    sonarr = SonarrService(env, auth)
    patch = SetTvCategory(target=svc, env=env, auth=auth, sonarr=sonarr)
    assert patch.is_applied() is True


@respx.mock
def test_tv_category_is_applied_false(env, auth, arr_config_xml):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(CATEGORIES).mock(return_value=Response(200, json={}))
    arr_config_xml("sonarr")
    sonarr = SonarrService(env, auth)
    patch = SetTvCategory(target=svc, env=env, auth=auth, sonarr=sonarr)
    assert patch.is_applied() is False


@respx.mock
def test_tv_category_apply(env, auth, arr_config_xml):
    svc = _make_qbt(env, auth)
    _mock_login()
    respx.get(CATEGORIES).mock(return_value=Response(200, json={}))
    respx.post(CREATE_CAT).mock(return_value=Response(200))
    arr_config_xml("sonarr")
    sonarr = SonarrService(env, auth)
    patch = SetTvCategory(target=svc, env=env, auth=auth, sonarr=sonarr)
    patch.apply()
