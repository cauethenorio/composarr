"""Shared test fixtures for composarr service tests."""

import pytest
import yaml
from pathlib import Path

from services.base import AuthCreds, Env


@pytest.fixture
def env(tmp_path):
    """Standard Env pointing at tmp_path for isolation."""
    return Env(
        config_dir=tmp_path / "config",
        data_dir=Path("/data"),
        output_dir=tmp_path,
        puid="1000",
        pgid="1000",
        tz="UTC",
    )


@pytest.fixture
def auth():
    """Standard auth credentials for testing."""
    return AuthCreds(username="admin", password="test")


@pytest.fixture
def arr_config_xml(env):
    """Write config.xml for an *arr service with a known API key."""

    def _write(service_name: str, api_key: str = "test-api-key"):
        d = env.config_dir / service_name
        d.mkdir(parents=True, exist_ok=True)
        (d / "config.xml").write_text(f"<Config><ApiKey>{api_key}</ApiKey></Config>")

    return _write


@pytest.fixture
def bazarr_config_yaml(env):
    """Write config.yaml for Bazarr with a known API key."""

    def _write(api_key: str = "bazarr-test-key"):
        d = env.config_dir / "bazarr" / "config"
        d.mkdir(parents=True, exist_ok=True)
        (d / "config.yaml").write_text(yaml.dump({"auth": {"apikey": api_key}}))

    return _write
