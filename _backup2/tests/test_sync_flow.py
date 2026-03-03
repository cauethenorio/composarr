"""Tests for flow.sync — Step-based Sync flow."""

from __future__ import annotations

from pathlib import Path

import yaml

from flow.sync import (
    PatchDiff,
    PushSettingsStep,
    ReadDiffsStep,
    SelectDiffsStep,
    sync_flow,
)
from flow.core import FlowContext


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _write_compose_env_settings(output_dir: Path, services: set[str]) -> None:
    """Write minimal docker-compose.yml, .env, and composarr-settings.yaml."""
    compose_data = {
        "services": {name: {"image": f"test/{name}"} for name in services}
    }
    (output_dir / "docker-compose.yml").write_text(yaml.dump(compose_data))
    (output_dir / ".env").write_text(
        "PUID=1000\nPGID=1000\nTZ=UTC\nCONFIG_DIR=./config\nMEDIA_DIR=/mnt/data\n"
    )
    settings = {
        "services": {
            name: {"auth": {"username": "admin", "password": "pass"}}
            for name in services
        }
    }
    (output_dir / "composarr-settings.yaml").write_text(yaml.dump(settings))


# ---------------------------------------------------------------------------
# TestPatchDiff
# ---------------------------------------------------------------------------


class TestPatchDiff:
    def test_dataclass_fields(self) -> None:
        diff = PatchDiff(
            key="save_path",
            name="Save Path",
            live_value="/downloads/",
            saved_value="/data/downloads/",
            is_different=True,
        )
        assert diff.key == "save_path"
        assert diff.name == "Save Path"
        assert diff.live_value == "/downloads/"
        assert diff.saved_value == "/data/downloads/"
        assert diff.is_different is True

    def test_equality(self) -> None:
        d1 = PatchDiff("k", "n", 1, 2, True)
        d2 = PatchDiff("k", "n", 1, 2, True)
        assert d1 == d2

    def test_not_different(self) -> None:
        diff = PatchDiff("k", "n", "same", "same", False)
        assert diff.is_different is False


# ---------------------------------------------------------------------------
# TestSyncFlowFactory
# ---------------------------------------------------------------------------


class TestSyncFlowFactory:
    def test_creates_flow_with_expected_steps(self, tmp_output_dir: Path) -> None:
        flow = sync_flow(tmp_output_dir)

        assert flow.name == "sync"
        assert len(flow.steps) == 3

        step_names = [s.name for s in flow.steps]
        assert step_names == ["read_diffs", "select_diffs", "push_settings"]

    def test_step_types(self, tmp_output_dir: Path) -> None:
        flow = sync_flow(tmp_output_dir)

        assert isinstance(flow.steps[0], ReadDiffsStep)
        assert isinstance(flow.steps[1], SelectDiffsStep)
        assert isinstance(flow.steps[2], PushSettingsStep)


# ---------------------------------------------------------------------------
# TestSelectDiffsStep
# ---------------------------------------------------------------------------


class TestSelectDiffsStep:
    def test_declares_multi_choice_input(self, tmp_output_dir: Path) -> None:
        step = SelectDiffsStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("diffs", [
            ("sonarr", "Sonarr", [
                PatchDiff("save_path", "Save Path", "/old", "/new", True),
            ]),
        ])
        fields = step.inputs(ctx)

        assert len(fields) == 1
        field = fields[0]
        assert field.key == "selected_diffs"
        assert field.type == "multi_choice"
        # Choices should be populated from diffs
        assert len(field.choices) == 1
        assert field.choices[0]["name"] == "sonarr::save_path"

    def test_skip_when_no_diffs(self, tmp_output_dir: Path) -> None:
        step = SelectDiffsStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        # No "diffs" key at all
        reason = step.skip_if(ctx)
        assert reason is not None
        assert "No diffs" in reason

    def test_skip_when_empty_diffs(self, tmp_output_dir: Path) -> None:
        step = SelectDiffsStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("diffs", [])
        reason = step.skip_if(ctx)
        assert reason is not None

    def test_skip_when_all_in_sync(self, tmp_output_dir: Path) -> None:
        step = SelectDiffsStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("diffs", [
            ("sonarr", "Sonarr", [
                PatchDiff("save_path", "Save Path", "/same", "/same", False),
            ]),
        ])
        reason = step.skip_if(ctx)
        assert reason is not None
        assert "in sync" in reason

    def test_execute_converts_tags_to_structured(self, tmp_output_dir: Path) -> None:
        """execute() should convert selected tag set to {svc: [(key, value), ...]}."""
        step = SelectDiffsStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("diffs", [
            ("sonarr", "Sonarr", [
                PatchDiff("save_path", "Save Path", "/old", "/new", True),
                PatchDiff("root_folders", "Root Folders", ["/a"], ["/b"], True),
            ]),
        ])
        # Simulate user selecting only one of the two diffs
        ctx.set("selected_diffs", {"sonarr::save_path"})

        list(step.execute(ctx))

        result = ctx.get("selected_diffs")
        assert result == {"sonarr": [("save_path", "/new")]}

    def test_execute_handles_list_tags(self, tmp_output_dir: Path) -> None:
        """execute() should handle selected_diffs as a list (from JSON)."""
        step = SelectDiffsStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("diffs", [
            ("sonarr", "Sonarr", [
                PatchDiff("save_path", "Save Path", "/old", "/new", True),
            ]),
        ])
        ctx.set("selected_diffs", ["sonarr::save_path"])

        list(step.execute(ctx))

        result = ctx.get("selected_diffs")
        assert result == {"sonarr": [("save_path", "/new")]}

    def test_no_skip_when_diffs_exist(self, tmp_output_dir: Path) -> None:
        step = SelectDiffsStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("diffs", [
            ("sonarr", "Sonarr", [
                PatchDiff("save_path", "Save Path", "/old", "/new", True),
            ]),
        ])
        reason = step.skip_if(ctx)
        assert reason is None


# ---------------------------------------------------------------------------
# TestPushSettingsStep
# ---------------------------------------------------------------------------


class TestPushSettingsStep:
    def test_skip_when_no_selected_diffs(self, tmp_output_dir: Path) -> None:
        step = PushSettingsStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        reason = step.skip_if(ctx)
        assert reason is not None
        assert "No settings selected" in reason

    def test_skip_when_selected_diffs_empty(self, tmp_output_dir: Path) -> None:
        step = PushSettingsStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("selected_diffs", {})
        reason = step.skip_if(ctx)
        assert reason is not None

    def test_no_skip_when_selected_diffs_present(self, tmp_output_dir: Path) -> None:
        step = PushSettingsStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("selected_diffs", {"sonarr": [("save_path", "/data/")]})
        reason = step.skip_if(ctx)
        assert reason is None


# ---------------------------------------------------------------------------
# TestReadDiffsStep
# ---------------------------------------------------------------------------


class TestReadDiffsStep:
    def test_sets_selected_services_in_ctx(self, tmp_output_dir: Path) -> None:
        """ReadDiffsStep should set selected_services from docker-compose.yml."""
        _write_compose_env_settings(tmp_output_dir, {"jellyfin", "prowlarr"})
        step = ReadDiffsStep(tmp_output_dir)
        ctx = FlowContext(output_dir=tmp_output_dir)

        # Execute — services without actions will produce empty diffs lists
        # but selected_services should still be populated
        list(step.execute(ctx))

        assert ctx.has("selected_services")
        assert ctx.get("selected_services") == {"jellyfin", "prowlarr"}

    def test_sets_auth_hint_in_ctx(self, tmp_output_dir: Path) -> None:
        """ReadDiffsStep should extract auth_hint from saved settings."""
        _write_compose_env_settings(tmp_output_dir, {"jellyfin"})
        step = ReadDiffsStep(tmp_output_dir)
        ctx = FlowContext(output_dir=tmp_output_dir)

        list(step.execute(ctx))

        assert ctx.has("auth_hint")
        hint = ctx.get("auth_hint")
        assert hint["username"] == "admin"
        assert hint["password"] == "pass"

    def test_sets_diffs_in_ctx(self, tmp_output_dir: Path) -> None:
        """ReadDiffsStep should set diffs as list of tuples."""
        _write_compose_env_settings(tmp_output_dir, {"jellyfin"})
        step = ReadDiffsStep(tmp_output_dir)
        ctx = FlowContext(output_dir=tmp_output_dir)

        list(step.execute(ctx))

        assert ctx.has("diffs")
        diffs = ctx.get("diffs")
        assert isinstance(diffs, list)
        # jellyfin has no actions, so diffs list should be empty
        # (no services with actions unless sonarr/qbittorrent are chosen)

    def test_empty_auth_hint_when_no_auth(self, tmp_output_dir: Path) -> None:
        """auth_hint should be empty dict when settings lack auth info."""
        compose_data = {"services": {"jellyfin": {"image": "test/jellyfin"}}}
        (tmp_output_dir / "docker-compose.yml").write_text(yaml.dump(compose_data))
        (tmp_output_dir / ".env").write_text(
            "PUID=1000\nPGID=1000\nTZ=UTC\nCONFIG_DIR=./config\nMEDIA_DIR=/mnt/data\n"
        )
        settings = {"services": {"jellyfin": {}}}
        (tmp_output_dir / "composarr-settings.yaml").write_text(yaml.dump(settings))

        step = ReadDiffsStep(tmp_output_dir)
        ctx = FlowContext(output_dir=tmp_output_dir)

        list(step.execute(ctx))

        assert ctx.get("auth_hint") == {}
