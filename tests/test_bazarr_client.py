"""Tests for BazarrClient.api_key defensive behavior."""

from pathlib import Path

import yaml

from services.bazarr.client import BazarrClient
from services.base import AuthCreds


def _make_client(config_dir: Path) -> BazarrClient:
    return BazarrClient(port=6767, auth=AuthCreds(), config_dir=config_dir)


def test_api_key_returns_none_when_config_missing(tmp_path):
    """api_key returns None when the config file does not exist."""
    client = _make_client(tmp_path)
    assert client.api_key is None


def test_api_key_returns_none_when_yaml_malformed(tmp_path):
    """api_key returns None when YAML is malformed."""
    config_path = tmp_path / "bazarr" / "config"
    config_path.mkdir(parents=True)
    (config_path / "config.yaml").write_text(": bad: yaml: {{[")
    client = _make_client(tmp_path)
    assert client.api_key is None


def test_api_key_returns_key_when_valid(tmp_path):
    """api_key returns the key string when config exists and is valid."""
    config_path = tmp_path / "bazarr" / "config"
    config_path.mkdir(parents=True)
    data = {"auth": {"apikey": "test-api-key-123"}}
    (config_path / "config.yaml").write_text(yaml.dump(data))
    client = _make_client(tmp_path)
    assert client.api_key == "test-api-key-123"
