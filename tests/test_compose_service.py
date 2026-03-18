from pathlib import Path

import yaml

from flow.compose import ComposeService
from services.base import BaseService, Env


class FakeService(BaseService):
    name = "fake"
    display_name = "Fake"
    description = "A fake service"
    image = "fake:latest"
    port = 9999
    url = "https://fake.example"
    # TRaSH: full /data access for hardlinks (like Sonarr/Radarr)
    media_volumes = ["${DATA_DIR}:/data"]

    def create_client(self):
        raise NotImplementedError


class FakeNoMedia(BaseService):
    name = "fakeno"
    display_name = "FakeNoMedia"
    description = "No media"
    image = "fakeno:latest"
    port = 8888
    url = "https://fakeno.example"
    media_volumes = []

    def create_client(self):
        raise NotImplementedError


class FakeRestricted(BaseService):
    name = "fakerestricted"
    display_name = "FakeRestricted"
    description = "Restricted media"
    image = "fakerestricted:latest"
    port = 7777
    url = "https://fakerestricted.example"
    # TRaSH: restricted mount (like Jellyfin/Bazarr)
    media_volumes = ["${DATA_DIR}/media:/data/media"]

    def create_client(self):
        raise NotImplementedError


def _make_env(tmp_path):
    return Env(
        config_dir=tmp_path / "config",
        data_dir=Path("/mnt/data"),
        output_dir=tmp_path,
        puid="1000",
        pgid="1000",
        tz="UTC",
    )


def test_generate_creates_files(tmp_path):
    cs = ComposeService(tmp_path / "docker-compose.yml")
    env = _make_env(tmp_path)
    cs.generate([FakeService, FakeNoMedia], env)

    assert cs.exists()
    assert (tmp_path / ".env").exists()

    # Check .env content
    env_text = (tmp_path / ".env").read_text()
    assert "PUID=1000" in env_text
    assert "DATA_DIR=/mnt/data" in env_text

    # Check compose content
    data = yaml.safe_load(cs.compose_file.read_text())
    assert "fake" in data["services"]
    assert "fakeno" in data["services"]


def test_compose_block_media_volumes():
    block = FakeService.compose_block()
    assert "${DATA_DIR}:/data" in block
    assert "${CONFIG_DIR}/fake:/config" in block


def test_compose_block_no_media_volumes():
    block = FakeNoMedia.compose_block()
    assert "DATA_DIR" not in block
    assert "${CONFIG_DIR}/fakeno:/config" in block


def test_compose_block_restricted_media_volumes():
    block = FakeRestricted.compose_block()
    assert "${DATA_DIR}/media:/data/media" in block
    assert "${DATA_DIR}:/data\n" not in block


def test_parse_services(tmp_path):
    cs = ComposeService(tmp_path / "docker-compose.yml")
    env = _make_env(tmp_path)
    cs.generate([FakeService], env)

    names = cs.parse_services()
    assert names == {"fake"}


def test_exists_false(tmp_path):
    cs = ComposeService(tmp_path / "docker-compose.yml")
    assert not cs.exists()
