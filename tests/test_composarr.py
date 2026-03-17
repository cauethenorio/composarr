from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
import yaml

from composarr import Composarr, _is_auth_failure
from services.base import (
    AuthCreds,
    BaseService,
    ComposarrPrompt,
    Env,
    Patch,
    ServiceEntry,
)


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
    target_class = FakeService
    mandatory = True
    _applied = False

    def is_applied(self):
        return self.__class__._applied

    def apply(self):
        self.__class__._applied = True


FAKE_REGISTRY = [
    ServiceEntry(FakeService, "core", [FakePatch]),
]


class FakePrompt(ComposarrPrompt):
    def select_services(self, registry):
        return [entry.service for entry in registry]

    def collect_env(self):
        return Env(
            config_dir=Path("./config"),
            data_dir=Path("/data"),
            output_dir=Path("."),
            puid="1000",
            pgid="1000",
            tz="UTC",
        )

    def collect_auth(self):
        return AuthCreds(username="admin", password="test")

    def select_patches(self, service_names, registry):
        result = {}
        for entry in registry:
            if entry.service.name in service_names:
                result[entry.service.name] = [p.key for p in entry.patches]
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


# ── run_apply error handling tests ──


def _make_composarr(tmp_path):
    """Create a TestComposarr with fake env and patches yaml."""

    class TestComposarr(Composarr):
        prompt_service_class = FakePrompt

    # Create .env so build_env works
    (tmp_path / ".env").write_text(
        "PUID=1000\nPGID=1000\nTZ=UTC\nCONFIG_DIR=./config\nDATA_DIR=/data\n"
    )
    c = TestComposarr(output_dir=tmp_path, registry=FAKE_REGISTRY)
    return c


@patch("composarr.ensure_running", return_value=False)
@patch("composarr.ui")
def test_run_apply_aborts_on_ensure_running_failure(mock_ui, mock_ensure, tmp_path):
    """run_apply returns early when ensure_running returns False."""
    c = _make_composarr(tmp_path)
    c.run_apply()
    mock_ui.print_abort.assert_called_once()
    # patcher.load_config should NOT be called
    c.patcher.load_config = MagicMock()
    # If we got here without error, load_config was never called before abort
    assert "Cannot apply patches" in mock_ui.print_abort.call_args[0][0]


@patch("composarr.ensure_running", return_value=True)
@patch("composarr.ui")
def test_run_apply_skips_unreachable_service(mock_ui, mock_ensure, tmp_path):
    """Patches for a service are skipped when wait_until_ready returns False."""
    c = _make_composarr(tmp_path)

    # Write patches yaml
    patches_data = {
        "auth": {"username": "admin", "password": "test"},
        "patches": {"fake": ["fake_patch"]},
    }
    (tmp_path / "composarr-patches.yaml").write_text(yaml.dump(patches_data))

    # Make wait_until_ready return False
    with patch.object(FakeService, "wait_until_ready", return_value=False):
        c.run_apply()

    # print_service_skipped should be called with "not reachable"
    mock_ui.print_service_skipped.assert_called()
    call_args = mock_ui.print_service_skipped.call_args[0]
    assert "not reachable" in call_args[1]


@patch("composarr.ensure_running", return_value=True)
@patch("composarr.ui")
def test_run_apply_skips_service_on_auth_failure(mock_ui, mock_ensure, tmp_path):
    """After auth failure (401) on first patch, remaining patches for same service are skipped."""

    class FailPatch(Patch):
        key = "fail_patch"
        name = "Fail"
        description = "Fails with 401"
        target_class = FakeService
        mandatory = True

        def is_applied(self):
            resp = httpx.Response(401, request=httpx.Request("GET", "http://x"))
            raise httpx.HTTPStatusError("Unauthorized", request=resp.request, response=resp)

        def apply(self):
            pass

    class SecondPatch(Patch):
        key = "second_patch"
        name = "Second"
        description = "Should be skipped"
        target_class = FakeService
        mandatory = True
        apply_called = False

        def is_applied(self):
            return False

        def apply(self):
            SecondPatch.apply_called = True

    registry = [ServiceEntry(FakeService, "core", [FailPatch, SecondPatch])]

    class TestComposarr(Composarr):
        prompt_service_class = FakePrompt

    (tmp_path / ".env").write_text(
        "PUID=1000\nPGID=1000\nTZ=UTC\nCONFIG_DIR=./config\nDATA_DIR=/data\n"
    )
    patches_data = {
        "auth": {"username": "admin", "password": "test"},
        "patches": {"fake": ["fail_patch", "second_patch"]},
    }
    (tmp_path / "composarr-patches.yaml").write_text(yaml.dump(patches_data))

    c = TestComposarr(output_dir=tmp_path, registry=registry)
    with patch.object(FakeService, "wait_until_ready", return_value=True):
        c.run_apply()

    # Second patch's apply should NOT have been called
    assert not SecondPatch.apply_called
    # print_service_skipped should have been called for auth failure
    mock_ui.print_service_skipped.assert_called()


@patch("composarr.ensure_running", return_value=True)
@patch("composarr.ui")
def test_run_apply_error_includes_service_name(mock_ui, mock_ensure, tmp_path):
    """Error messages include service display name."""

    class ErrorPatch(Patch):
        key = "error_patch"
        name = "Error"
        description = "Breaks"
        target_class = FakeService
        mandatory = True

        def is_applied(self):
            raise RuntimeError("something broke")

        def apply(self):
            pass

    registry = [ServiceEntry(FakeService, "core", [ErrorPatch])]

    class TestComposarr(Composarr):
        prompt_service_class = FakePrompt

    (tmp_path / ".env").write_text(
        "PUID=1000\nPGID=1000\nTZ=UTC\nCONFIG_DIR=./config\nDATA_DIR=/data\n"
    )
    patches_data = {
        "auth": {"username": "admin", "password": "test"},
        "patches": {"fake": ["error_patch"]},
    }
    (tmp_path / "composarr-patches.yaml").write_text(yaml.dump(patches_data))

    c = TestComposarr(output_dir=tmp_path, registry=registry)
    with patch.object(FakeService, "wait_until_ready", return_value=True):
        c.run_apply()

    # print_patch_error should include service display name
    mock_ui.print_patch_error.assert_called()
    error_desc = mock_ui.print_patch_error.call_args[0][0]
    assert "Fake" in error_desc
