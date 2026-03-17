"""Tests for RecyclarrService and all 3 Recyclarr patches."""

from unittest.mock import patch as mock_patch

import yaml

from services.recyclarr.service import RecyclarrService
from services.recyclarr.patches.config import SyncSonarr, SyncRadarr
from services.recyclarr.patches.sync import RunSync
from services.sonarr.service import SonarrService
from services.radarr.service import RadarrService


def _make_recyclarr(env, auth):
    return RecyclarrService(env, auth)


# ── Service basics ──


def test_recyclarr_service_attributes(env, auth):
    svc = _make_recyclarr(env, auth)
    assert svc.name == "recyclarr"
    assert svc.port is None
    assert svc.client is None
    assert svc.is_ready() is True


# ── SyncSonarr ──


def test_sync_sonarr_is_applied_false_no_file(env, auth, arr_config_xml):
    arr_config_xml("sonarr")
    svc = _make_recyclarr(env, auth)
    sonarr = SonarrService(env, auth)
    patch = SyncSonarr(target=svc, env=env, auth=auth, sonarr=sonarr)
    assert patch.is_applied() is False


def test_sync_sonarr_apply_creates_config(env, auth, arr_config_xml):
    arr_config_xml("sonarr")
    svc = _make_recyclarr(env, auth)
    sonarr = SonarrService(env, auth)
    patch = SyncSonarr(target=svc, env=env, auth=auth, sonarr=sonarr)
    patch.apply()

    config_path = env.config_dir / "recyclarr" / "configs" / "sonarr.yml"
    assert config_path.exists()
    content = yaml.safe_load(config_path.read_text())
    assert "sonarr" in content
    inner = content["sonarr"]["sonarr"]
    assert inner["api_key"] == "test-api-key"
    assert inner["base_url"] == "http://sonarr:8989"
    assert inner["quality_definition"]["type"] == "series"


def test_sync_sonarr_is_applied_true_after_apply(env, auth, arr_config_xml):
    arr_config_xml("sonarr")
    svc = _make_recyclarr(env, auth)
    sonarr = SonarrService(env, auth)
    patch = SyncSonarr(target=svc, env=env, auth=auth, sonarr=sonarr)
    patch.apply()
    assert patch.is_applied() is True


# ── SyncRadarr ──


def test_sync_radarr_is_applied_false_no_file(env, auth, arr_config_xml):
    arr_config_xml("radarr")
    svc = _make_recyclarr(env, auth)
    radarr = RadarrService(env, auth)
    patch = SyncRadarr(target=svc, env=env, auth=auth, radarr=radarr)
    assert patch.is_applied() is False


def test_sync_radarr_apply_creates_config(env, auth, arr_config_xml):
    arr_config_xml("radarr")
    svc = _make_recyclarr(env, auth)
    radarr = RadarrService(env, auth)
    patch = SyncRadarr(target=svc, env=env, auth=auth, radarr=radarr)
    patch.apply()

    config_path = env.config_dir / "recyclarr" / "configs" / "radarr.yml"
    assert config_path.exists()
    content = yaml.safe_load(config_path.read_text())
    assert "radarr" in content
    inner = content["radarr"]["radarr"]
    assert inner["api_key"] == "test-api-key"
    assert inner["base_url"] == "http://radarr:7878"
    assert inner["quality_definition"]["type"] == "movie"


def test_sync_radarr_is_applied_true_after_apply(env, auth, arr_config_xml):
    arr_config_xml("radarr")
    svc = _make_recyclarr(env, auth)
    radarr = RadarrService(env, auth)
    patch = SyncRadarr(target=svc, env=env, auth=auth, radarr=radarr)
    patch.apply()
    assert patch.is_applied() is True


# ── RunSync ──


def test_run_sync_is_applied_always_false(env, auth):
    svc = _make_recyclarr(env, auth)
    patch = RunSync(target=svc, env=env, auth=auth)
    assert patch.is_applied() is False


def test_run_sync_apply_calls_docker(env, auth):
    svc = _make_recyclarr(env, auth)
    patch = RunSync(target=svc, env=env, auth=auth)
    with mock_patch("services.recyclarr.patches.sync.subprocess.run") as mock_run:
        patch.apply()
        mock_run.assert_called_once_with(
            ["docker", "compose", "exec", "recyclarr", "recyclarr", "sync"],
            cwd=str(env.output_dir),
            check=True,
            capture_output=False,
            text=True,
        )
