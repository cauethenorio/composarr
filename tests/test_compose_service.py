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
    needs_media = True

    def create_client(self):
        raise NotImplementedError


class FakeNoMedia(BaseService):
    name = "fakeno"
    display_name = "FakeNoMedia"
    description = "No media"
    image = "fakeno:latest"
    port = 8888
    url = "https://fakeno.example"
    needs_media = False

    def create_client(self):
        raise NotImplementedError


def _make_env(tmp_path):
    return Env(
        config_dir=tmp_path / "config",
        media_dir=Path("/mnt/data"),
        output_dir=tmp_path,
        puid="1000", pgid="1000", tz="UTC",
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
    assert "MEDIA_DIR=/mnt/data" in env_text

    # Check compose content
    data = yaml.safe_load(cs.compose_file.read_text())
    assert "fake" in data["services"]
    assert "fakeno" in data["services"]


def test_parse_services(tmp_path):
    cs = ComposeService(tmp_path / "docker-compose.yml")
    env = _make_env(tmp_path)
    cs.generate([FakeService], env)

    names = cs.parse_services()
    assert names == {"fake"}


def test_exists_false(tmp_path):
    cs = ComposeService(tmp_path / "docker-compose.yml")
    assert not cs.exists()
