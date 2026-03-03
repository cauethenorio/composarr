from pathlib import Path

from flow.patches import PatchService
from services.base import BaseService, Env, Patch


class FakeService(BaseService):
    name = "fake"
    display_name = "Fake"
    description = "A fake service"
    image = "fake:latest"
    port = 9999
    url = ""

    def create_client(self):
        return None


class FakePatch(Patch):
    key = "fake_patch"
    name = "Fake Patch"
    description = "A fake patch"
    target = "fake"
    mandatory = False

    def is_applied(self):
        return False

    def apply(self):
        pass


class FakeMandatory(Patch):
    key = "fake_mandatory"
    name = "Fake Mandatory"
    description = "Mandatory"
    target = "fake"
    mandatory = True

    def is_applied(self):
        return False

    def apply(self):
        pass


FAKE_REGISTRY = [
    {
        "service": FakeService,
        "group": "core",
        "patches": [FakeMandatory, FakePatch],
    }
]


def _make_env(tmp_path):
    return Env(
        config_dir=tmp_path / "config",
        media_dir=Path("/data"),
        output_dir=tmp_path,
        puid="1000", pgid="1000", tz="UTC",
    )


def test_save_and_exists(tmp_path):
    ps = PatchService(tmp_path / "composarr-patches.yaml")
    assert not ps.exists()
    ps.save({"username": "admin", "password": "pass"}, {"fake": ["fake_mandatory", "fake_patch"]})
    assert ps.exists()


def test_load_returns_patch_instances(tmp_path):
    ps = PatchService(tmp_path / "composarr-patches.yaml")
    ps.save(
        {"username": "admin", "password": "pass"},
        {"fake": ["fake_mandatory", "fake_patch"]},
    )
    env = _make_env(tmp_path)
    active = {"fake": FakeService(env)}
    patches = ps.load(env, FAKE_REGISTRY, active)
    assert len(patches) == 2
    keys = [p.key for p in patches]
    assert "fake_mandatory" in keys
    assert "fake_patch" in keys


def test_load_skips_unknown_keys(tmp_path):
    ps = PatchService(tmp_path / "composarr-patches.yaml")
    ps.save({"username": "admin", "password": "pass"}, {"fake": ["nonexistent"]})
    env = _make_env(tmp_path)
    active = {"fake": FakeService(env)}
    patches = ps.load(env, FAKE_REGISTRY, active)
    assert len(patches) == 0
