"""Tests for flow.compose — Step-based Compose flow."""

from __future__ import annotations

from pathlib import Path
from typing import Any


from flow.compose import (
    CollectInfraStep,
    GenerateFilesStep,
    SelectServicesStep,
    compose_flow,
)
from flow.core import (
    Event,
    FlowContext,
    FlowRunner,
    InputField,
    RunnerAdapter,
    StepCompleted,
    StepProgress,
    StepStarted,
)


# ---------------------------------------------------------------------------
# Test adapter
# ---------------------------------------------------------------------------


class _RecordingAdapter(RunnerAdapter):
    """Records every event and returns preset input values."""

    def __init__(self, preset_inputs: dict[str, Any] | None = None) -> None:
        self.events: list[Event] = []
        self._preset_inputs = preset_inputs or {}

    def collect_inputs(self, fields: list[InputField]) -> dict[str, Any]:
        return self._preset_inputs

    def on_event(self, event: Event) -> None:
        self.events.append(event)


# ---------------------------------------------------------------------------
# TestSelectServicesStep
# ---------------------------------------------------------------------------


class TestSelectServicesStep:
    def test_declares_multi_choice_input(self, tmp_output_dir: Path) -> None:
        step = SelectServicesStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        fields = step.inputs(ctx)

        assert len(fields) == 1
        field = fields[0]
        assert field.key == "selected_services"
        assert field.type == "multi_choice"
        assert field.choices is not None
        assert len(field.choices) > 0
        # Each choice should have a name key
        for choice in field.choices:
            assert "name" in choice
            assert "display_name" in choice
            assert "group" in choice

    def test_execute_is_noop(self, tmp_output_dir: Path) -> None:
        step = SelectServicesStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("selected_services", ["sonarr", "radarr"])

        events = list(step.execute(ctx))

        assert len(events) == 1
        assert isinstance(events[0], StepProgress)
        assert "2" in events[0].message


# ---------------------------------------------------------------------------
# TestCollectInfraStep
# ---------------------------------------------------------------------------


class TestCollectInfraStep:
    def test_declares_infra_inputs(self, tmp_output_dir: Path) -> None:
        step = CollectInfraStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        fields = step.inputs(ctx)

        keys = {f.key for f in fields}
        assert keys == {"media_dir", "config_dir", "puid", "pgid", "tz"}

        # Check defaults are set
        by_key = {f.key: f for f in fields}
        assert by_key["media_dir"].default == "/mnt/data"
        assert by_key["config_dir"].default == "./config"
        # puid/pgid should be strings (detected from system)
        assert isinstance(by_key["puid"].default, str)
        assert isinstance(by_key["pgid"].default, str)
        # tz should have choices
        assert by_key["tz"].type == "choice"
        assert by_key["tz"].choices is not None
        assert "UTC" in by_key["tz"].choices


# ---------------------------------------------------------------------------
# TestGenerateFilesStep
# ---------------------------------------------------------------------------


class TestGenerateFilesStep:
    def test_generates_env_and_compose(self, tmp_output_dir: Path) -> None:
        step = GenerateFilesStep()
        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("selected_services", ["jellyfin", "qbittorrent"])
        ctx.set("puid", "1000")
        ctx.set("pgid", "1000")
        ctx.set("tz", "UTC")
        ctx.set("config_dir", "./config")
        ctx.set("media_dir", "/mnt/data")

        events = list(step.execute(ctx))

        # Should yield three progress events
        assert len(events) == 3
        assert all(isinstance(e, StepProgress) for e in events)

        # .env file
        env_path = tmp_output_dir / ".env"
        assert env_path.exists()
        env_text = env_path.read_text()
        assert "PUID=1000" in env_text
        assert "PGID=1000" in env_text
        assert "TZ=UTC" in env_text
        assert "CONFIG_DIR=./config" in env_text
        assert "MEDIA_DIR=/mnt/data" in env_text

        # docker-compose.yml
        compose_path = tmp_output_dir / "docker-compose.yml"
        assert compose_path.exists()
        compose_text = compose_path.read_text()
        assert "name: composarr" in compose_text
        assert "jellyfin:" in compose_text
        assert "qbittorrent:" in compose_text
        # Services not selected should not appear
        assert "sonarr:" not in compose_text

        # Context should have paths stored
        assert ctx.get("env_path") == env_path
        assert ctx.get("compose_path") == compose_path


# ---------------------------------------------------------------------------
# TestComposeFlowIntegration
# ---------------------------------------------------------------------------


class TestComposeFlowIntegration:
    def test_full_compose_flow(self, tmp_output_dir: Path) -> None:
        preset = {
            "selected_services": ["jellyfin", "qbittorrent"],
            "media_dir": "/mnt/data",
            "config_dir": "./config",
            "puid": "1000",
            "pgid": "1000",
            "tz": "UTC",
        }
        adapter = _RecordingAdapter(preset_inputs=preset)
        runner = FlowRunner(adapter)
        flow = compose_flow()

        ctx = runner.run(flow, tmp_output_dir)

        # All three steps should have started and completed
        started = [e for e in adapter.events if isinstance(e, StepStarted)]
        completed = [e for e in adapter.events if isinstance(e, StepCompleted)]
        assert len(started) == 3
        assert len(completed) == 3
        assert [e.step_name for e in started] == [
            "select_services",
            "collect_infra",
            "generate_files",
        ]

        # Files should exist
        assert (tmp_output_dir / ".env").exists()
        assert (tmp_output_dir / "docker-compose.yml").exists()

        # Context has collected values
        assert ctx.get("selected_services") == ["jellyfin", "qbittorrent"]
        assert ctx.get("puid") == "1000"
        assert ctx.get("env_path") == tmp_output_dir / ".env"
        assert ctx.get("compose_path") == tmp_output_dir / "docker-compose.yml"
