from __future__ import annotations

from pathlib import Path

from services.base import AuthCreds, BaseService, Env, Patch


class StubService(BaseService):
    name = "stub"
    display_name = "Stub"
    description = "stub"
    image = "stub:latest"
    port = 0
    url = ""

    def create_client(self):
        return None


class StubDep(BaseService):
    name = "dep"
    display_name = "Dep"
    description = "dep"
    image = "dep:latest"
    port = 0
    url = ""

    def create_client(self):
        return None


class SimplePatch(Patch):
    target_class = StubService
    key = "simple"
    name = "Simple"

    def is_applied(self):
        return False

    def apply(self):
        pass


class DepPatch(Patch):
    target_class = StubService
    key = "dep_patch"
    name = "Dep Patch"

    def __init__(self, *args, dep: StubDep, **kwargs):
        super().__init__(*args, **kwargs)
        self.dep = dep

    def is_applied(self):
        return False

    def apply(self):
        pass


def test_env_fields():
    env = Env(
        config_dir=Path("/config"),
        data_dir=Path("/data"),
        output_dir=Path("/out"),
        puid="1000",
        pgid="1000",
        tz="UTC",
    )
    assert env.config_dir == Path("/config")
    assert env.data_dir == Path("/data")
    assert env.output_dir == Path("/out")
    assert env.puid == "1000"
    assert env.tz == "UTC"


def test_patch_target_is_service_class():
    assert SimplePatch.target_class is StubService


def test_patch_dependencies_empty():
    assert SimplePatch.dependencies() == set()


def test_patch_dependencies_from_init():
    assert DepPatch.dependencies() == {StubDep}


def test_patch_target_from_init(tmp_path):
    env = Env(
        config_dir=tmp_path,
        data_dir=tmp_path,
        output_dir=tmp_path,
        puid="1000",
        pgid="1000",
        tz="UTC",
    )
    svc = StubService(env)
    patch = SimplePatch(target=svc, env=env, auth=AuthCreds())
    assert patch.target is svc
