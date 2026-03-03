from pathlib import Path

import yaml

from composarr import Composarr
from services.base import BaseService, ComposarrPrompt, Env, Patch


# ── Fakes ──

class FakeService(BaseService):
    name = "fake"
    display_name = "Fake"
    description = "Fake"
    image = "fake:latest"
    port = 9999
    url = ""

    def create_client(self):
        return None


class FakePatch(Patch):
    key = "fake_patch"
    name = "Fake"
    target = "fake"
    mandatory = True
    _applied = False

    def is_applied(self):
        return self.__class__._applied

    def apply(self):
        self.__class__._applied = True


FAKE_REGISTRY = [
    {"service": FakeService, "group": "core", "required": True, "patches": [FakePatch]},
]


class FakePrompt(ComposarrPrompt):
    def select_services(self, registry):
        return [entry["service"] for entry in registry]

    def collect_env(self):
        return Env(
            config_dir=Path("./config"), media_dir=Path("/data"),
            output_dir=Path("."), puid="1000", pgid="1000", tz="UTC",
        )

    def collect_auth(self):
        return {"username": "admin", "password": "test"}

    def select_patches(self, service_names, registry):
        result = {}
        for entry in registry:
            svc = entry["service"]
            if svc.name in service_names:
                result[svc.name] = [p.key for p in entry["patches"]]
        return result


# ── Tests ──

def test_run_compose_creates_files(tmp_path):
    class TestComposarr(Composarr):
        prompt_service_class = FakePrompt

    c = TestComposarr(output_dir=tmp_path, registry=FAKE_REGISTRY)
    c.run_compose()

    assert c.composer.exists()
    assert (tmp_path / ".env").exists()


def test_run_select_creates_patches_yaml(tmp_path):
    class TestComposarr(Composarr):
        prompt_service_class = FakePrompt

    c = TestComposarr(output_dir=tmp_path, registry=FAKE_REGISTRY)
    # Need compose file first so parse_services works
    c.run_compose()
    c.run_select()

    assert c.patcher.exists()
    data = yaml.safe_load((tmp_path / "composarr-patches.yaml").read_text())
    assert "auth" in data
    assert "fake" in data["patches"]


def test_run_gates_on_file_existence(tmp_path):
    """run() should call run_compose when no compose file, run_select when no patches file."""

    class TestComposarr(Composarr):
        prompt_service_class = FakePrompt

    calls = []
    c = TestComposarr(output_dir=tmp_path, registry=FAKE_REGISTRY)

    orig_compose = c.run_compose
    orig_select = c.run_select

    def mock_compose():
        calls.append("compose")
        orig_compose()

    def mock_select():
        calls.append("select")
        orig_select()

    def mock_apply():
        calls.append("apply")
        # skip actual apply (needs running services)

    c.run_compose = mock_compose
    c.run_select = mock_select
    c.run_apply = mock_apply

    c.run()
    assert calls == ["compose", "select", "apply"]
