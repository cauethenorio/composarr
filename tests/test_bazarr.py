"""Tests for BazarrService and all 6 Bazarr patches."""

import json

import respx
from httpx import Response

from services.bazarr.service import BazarrService
from services.bazarr.patches.credentials import SetCredentials
from services.bazarr.patches.connect_sonarr import ConnectSonarr
from services.bazarr.patches.connect_radarr import ConnectRadarr
from services.bazarr.patches.languages import SetLanguages
from services.bazarr.patches.providers import SetProviders
from services.bazarr.patches.subtitle_sync import SetSubtitleSync
from services.sonarr.service import SonarrService
from services.radarr.service import RadarrService

BASE = "http://localhost:6767"


def _make_bazarr(env, auth, bazarr_config_yaml):
    bazarr_config_yaml()
    return BazarrService(env, auth)


# ── Service basics ──


@respx.mock
def test_bazarr_service_attributes(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    assert svc.name == "bazarr"
    assert svc.port == 6767
    assert svc.client.api_key == "bazarr-test-key"


# ── SetCredentials ──


@respx.mock
def test_credentials_is_applied_true(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    respx.get(f"{BASE}/api/system/settings").mock(
        return_value=Response(200, json={"auth": {"type": "form"}})
    )
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_credentials_is_applied_false(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    respx.get(f"{BASE}/api/system/settings").mock(
        return_value=Response(200, json={"auth": {"type": "none"}})
    )
    patch = SetCredentials(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_credentials_apply(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    respx.post(f"{BASE}/api/system/settings").mock(return_value=Response(200))
    patch = SetCredentials(target=svc, env=env, auth=auth)
    patch.apply()
    assert respx.calls.call_count == 1
    req = respx.calls[0].request
    # Form data is sent as application/x-www-form-urlencoded
    assert b"settings-auth-type" in req.content


# ── ConnectSonarr ──


@respx.mock
def test_connect_sonarr_is_applied_true(env, auth, bazarr_config_yaml, arr_config_xml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    arr_config_xml("sonarr")
    sonarr = SonarrService(env, auth)
    respx.get(f"{BASE}/api/system/settings").mock(
        return_value=Response(200, json={"general": {"use_sonarr": True}})
    )
    patch = ConnectSonarr(target=svc, env=env, auth=auth, sonarr=sonarr)
    assert patch.is_applied() is True


@respx.mock
def test_connect_sonarr_is_applied_false(env, auth, bazarr_config_yaml, arr_config_xml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    arr_config_xml("sonarr")
    sonarr = SonarrService(env, auth)
    respx.get(f"{BASE}/api/system/settings").mock(
        return_value=Response(200, json={"general": {"use_sonarr": False}})
    )
    patch = ConnectSonarr(target=svc, env=env, auth=auth, sonarr=sonarr)
    assert patch.is_applied() is False


@respx.mock
def test_connect_sonarr_apply(env, auth, bazarr_config_yaml, arr_config_xml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    arr_config_xml("sonarr")
    sonarr = SonarrService(env, auth)
    respx.post(f"{BASE}/api/system/settings").mock(return_value=Response(200))
    patch = ConnectSonarr(target=svc, env=env, auth=auth, sonarr=sonarr)
    patch.apply()
    assert respx.calls.call_count == 1


# ── ConnectRadarr ──


@respx.mock
def test_connect_radarr_is_applied_true(env, auth, bazarr_config_yaml, arr_config_xml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    arr_config_xml("radarr")
    radarr = RadarrService(env, auth)
    respx.get(f"{BASE}/api/system/settings").mock(
        return_value=Response(200, json={"general": {"use_radarr": True}})
    )
    patch = ConnectRadarr(target=svc, env=env, auth=auth, radarr=radarr)
    assert patch.is_applied() is True


@respx.mock
def test_connect_radarr_is_applied_false(env, auth, bazarr_config_yaml, arr_config_xml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    arr_config_xml("radarr")
    radarr = RadarrService(env, auth)
    respx.get(f"{BASE}/api/system/settings").mock(
        return_value=Response(200, json={"general": {"use_radarr": False}})
    )
    patch = ConnectRadarr(target=svc, env=env, auth=auth, radarr=radarr)
    assert patch.is_applied() is False


@respx.mock
def test_connect_radarr_apply(env, auth, bazarr_config_yaml, arr_config_xml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    arr_config_xml("radarr")
    radarr = RadarrService(env, auth)
    respx.post(f"{BASE}/api/system/settings").mock(return_value=Response(200))
    patch = ConnectRadarr(target=svc, env=env, auth=auth, radarr=radarr)
    patch.apply()
    assert respx.calls.call_count == 1


# ── SetLanguages ──


@respx.mock
def test_languages_is_applied_true(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    respx.get(f"{BASE}/api/system/settings").mock(
        return_value=Response(
            200,
            json={
                "general": {
                    "serie_default_enabled": True,
                    "movie_default_enabled": True,
                }
            },
        )
    )
    patch = SetLanguages(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_languages_is_applied_false(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    respx.get(f"{BASE}/api/system/settings").mock(
        return_value=Response(
            200,
            json={
                "general": {
                    "serie_default_enabled": False,
                    "movie_default_enabled": False,
                }
            },
        )
    )
    patch = SetLanguages(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_languages_apply(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    respx.post(f"{BASE}/api/system/settings").mock(return_value=Response(200))
    patch = SetLanguages(target=svc, env=env, auth=auth)
    patch.apply()
    # 3 update_settings calls: enable languages, set profiles, set defaults
    assert respx.calls.call_count == 3


# ── SetProviders ──


@respx.mock
def test_providers_is_applied_true(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    providers = ["gestdown", "podnapisi", "opensubtitlescom", "yifysubtitles"]
    respx.get(f"{BASE}/api/system/settings").mock(
        return_value=Response(
            200, json={"general": {"enabled_providers": json.dumps(providers)}}
        )
    )
    patch = SetProviders(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_providers_is_applied_false(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    respx.get(f"{BASE}/api/system/settings").mock(
        return_value=Response(200, json={"general": {"enabled_providers": ""}})
    )
    patch = SetProviders(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_providers_apply(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    respx.post(f"{BASE}/api/system/settings").mock(return_value=Response(200))
    patch = SetProviders(target=svc, env=env, auth=auth)
    patch.apply()
    assert respx.calls.call_count == 1


# ── SetSubtitleSync ──


@respx.mock
def test_subtitle_sync_is_applied_true(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    respx.get(f"{BASE}/api/system/settings").mock(
        return_value=Response(
            200,
            json={
                "subsync": {
                    "use_subsync": True,
                    "use_subsync_threshold": True,
                    "subsync_threshold": "96",
                    "use_subsync_movie_threshold": True,
                    "subsync_movie_threshold": "86",
                },
                "general": {
                    "minimum_score": "90",
                    "minimum_score_movie": "80",
                },
            },
        )
    )
    patch = SetSubtitleSync(target=svc, env=env, auth=auth)
    assert patch.is_applied() is True


@respx.mock
def test_subtitle_sync_is_applied_false(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    respx.get(f"{BASE}/api/system/settings").mock(
        return_value=Response(
            200,
            json={
                "subsync": {"use_subsync": False},
                "general": {},
            },
        )
    )
    patch = SetSubtitleSync(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


@respx.mock
def test_subtitle_sync_apply(env, auth, bazarr_config_yaml):
    svc = _make_bazarr(env, auth, bazarr_config_yaml)
    respx.post(f"{BASE}/api/system/settings").mock(return_value=Response(200))
    patch = SetSubtitleSync(target=svc, env=env, auth=auth)
    patch.apply()
    assert respx.calls.call_count == 1
