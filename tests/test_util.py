from pathlib import Path

import pytest

from flow.util import load_env, save_env, build_env, save_yaml, load_yaml, TIMEZONES


def test_load_env(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "PUID=1000\nPGID=1000\nTZ=UTC\nCONFIG_DIR=./config\nDATA_DIR=/mnt/data\n"
    )
    result = load_env(tmp_path)
    assert result["PUID"] == "1000"
    assert result["DATA_DIR"] == "/mnt/data"


def test_load_env_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_env(tmp_path)


def test_load_env_skips_comments(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("# comment\nKEY=val\n\n")
    result = load_env(tmp_path)
    assert result == {"KEY": "val"}


def test_build_env(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "PUID=1000\nPGID=1000\nTZ=UTC\nCONFIG_DIR=./config\nDATA_DIR=/mnt/data\n"
    )
    env = build_env(tmp_path)
    assert env.puid == "1000"
    assert env.config_dir == tmp_path / "config"
    assert env.data_dir == Path("/mnt/data")


def test_save_env(tmp_path):
    save_env(tmp_path, {"PUID": "1000", "TZ": "UTC"})
    result = load_env(tmp_path)
    assert result["PUID"] == "1000"
    assert result["TZ"] == "UTC"


def test_save_env_updates_existing(tmp_path):
    save_env(tmp_path, {"PUID": "1000", "TZ": "UTC"})
    save_env(tmp_path, {"PUID": "1001"})
    result = load_env(tmp_path)
    assert result["PUID"] == "1001"
    assert result["TZ"] == "UTC"


def test_save_and_load_yaml(tmp_path):
    data = {"auth": {"username": "admin"}, "patches": {"sonarr": ["auth"]}}
    path = tmp_path / "test.yaml"
    save_yaml(path, data)
    loaded = load_yaml(path)
    assert loaded == data


def test_build_env_missing_keys(tmp_path):
    """build_env raises ValueError listing missing .env keys."""
    env_file = tmp_path / ".env"
    env_file.write_text("PUID=1000\n")
    with pytest.raises(ValueError, match="missing required keys"):
        build_env(tmp_path)


def test_build_env_missing_data_dir(tmp_path):
    """build_env raises ValueError mentioning DATA_DIR when it is missing."""
    env_file = tmp_path / ".env"
    env_file.write_text("PUID=1000\nPGID=1000\nTZ=UTC\nCONFIG_DIR=./config\n")
    with pytest.raises(ValueError, match="DATA_DIR"):
        build_env(tmp_path)


def test_timezones_not_empty():
    assert len(TIMEZONES) > 10
    assert "UTC" in TIMEZONES
