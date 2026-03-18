from __future__ import annotations

from pathlib import Path

from flow.patches import PatchService
from services.base import AuthCreds, BaseService, Env, Patch, ServiceEntry


class FakeService(BaseService):
    name = "fake"
    display_name = "Fake"
    description = "A fake service"
    image = "fake:latest"
    port = 9999
    url = ""

    def create_client(self):
        return None


class FakeDepService(BaseService):
    name = "fakedep"
    display_name = "FakeDep"
    description = "A fake dependency"
    image = "fakedep:latest"
    port = 9998
    url = ""

    def create_client(self):
        return None


class FakePatch(Patch):
    key = "fake_patch"
    name = "Fake Patch"
    description = "A fake patch"
    target_class = FakeService
    mandatory = False

    def is_applied(self):
        return False

    def apply(self):
        pass


class FakeMandatory(Patch):
    key = "fake_mandatory"
    name = "Fake Mandatory"
    description = "Mandatory"
    target_class = FakeService
    mandatory = True

    def is_applied(self):
        return False

    def apply(self):
        pass


class FakeDepPatch(Patch):
    key = "fake_dep_patch"
    name = "Fake Dep Patch"
    description = "Patch with dependency"
    target_class = FakeService

    def __init__(self, *args, fakedep: FakeDepService, **kwargs):
        super().__init__(*args, **kwargs)
        self.fakedep = fakedep

    def is_applied(self):
        return False

    def apply(self):
        pass


FAKE_REGISTRY = [
    ServiceEntry(FakeService, "core", [FakeMandatory, FakePatch]),
]

FAKE_REGISTRY_WITH_DEP = [
    ServiceEntry(FakeService, "core", [FakeDepPatch]),
    ServiceEntry(FakeDepService, "core", []),
]


def _make_env(tmp_path):
    return Env(
        config_dir=tmp_path / "config",
        data_dir=Path("/data"),
        output_dir=tmp_path,
        puid="1000",
        pgid="1000",
        tz="UTC",
    )


def test_save_and_exists(tmp_path):
    ps = PatchService(tmp_path / "composarr-patches.yaml")
    assert not ps.exists()
    ps.save(
        AuthCreds(username="admin", password="pass"),
        {"fake": ["fake_mandatory", "fake_patch"]},
    )
    assert ps.exists()


def test_load_returns_patch_instances(tmp_path):
    ps = PatchService(tmp_path / "composarr-patches.yaml")
    ps.save(
        AuthCreds(username="admin", password="pass"),
        {"fake": ["fake_mandatory", "fake_patch"]},
    )
    env = _make_env(tmp_path)
    active = {"fake": FakeService(env)}
    patches = ps.load(env, FAKE_REGISTRY, active)
    assert len(patches) == 2
    keys = [p.key for p in patches]
    assert "fake_mandatory" in keys
    assert "fake_patch" in keys


def test_load_injects_target(tmp_path):
    ps = PatchService(tmp_path / "composarr-patches.yaml")
    ps.save(
        AuthCreds(username="admin", password="pass"),
        {"fake": ["fake_patch"]},
    )
    env = _make_env(tmp_path)
    svc = FakeService(env)
    active = {"fake": svc}
    patches = ps.load(env, FAKE_REGISTRY, active)
    assert len(patches) == 1
    assert patches[0].target is svc


def test_load_injects_dependencies(tmp_path):
    ps = PatchService(tmp_path / "composarr-patches.yaml")
    ps.save(
        AuthCreds(username="admin", password="pass"),
        {"fake": ["fake_dep_patch"]},
    )
    env = _make_env(tmp_path)
    fake_svc = FakeService(env)
    dep_svc = FakeDepService(env)
    active = {"fake": fake_svc, "fakedep": dep_svc}
    patches = ps.load(env, FAKE_REGISTRY_WITH_DEP, active)
    assert len(patches) == 1
    assert patches[0].fakedep is dep_svc


def test_load_skips_unknown_keys(tmp_path):
    ps = PatchService(tmp_path / "composarr-patches.yaml")
    ps.save(AuthCreds(username="admin", password="pass"), {"fake": ["nonexistent"]})
    env = _make_env(tmp_path)
    active = {"fake": FakeService(env)}
    patches = ps.load(env, FAKE_REGISTRY, active)
    assert len(patches) == 0
