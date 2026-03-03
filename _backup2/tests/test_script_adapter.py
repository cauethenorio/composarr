"""Integration test: drive compose flow with a script adapter (no TUI)."""

from typing import Any

from flow import (
    FlowRunner,
    InputField,
    RunnerAdapter,
    Event,
    StepProgress,
    StepStarted,
    StepCompleted,
    compose_flow,
)


class ScriptAdapter(RunnerAdapter):
    """Adapter that uses preset values — simulates a non-interactive script."""

    def __init__(self, presets: dict[str, Any]):
        self.presets = presets
        self.log: list[str] = []

    def collect_inputs(self, fields: list[InputField]) -> dict[str, Any]:
        return {f.key: self.presets.get(f.key, f.default) for f in fields}

    def on_event(self, event: Event) -> None:
        if isinstance(event, StepProgress):
            self.log.append(event.message)
        elif isinstance(event, StepStarted):
            self.log.append(f">> {event.step_name}")
        elif isinstance(event, StepCompleted):
            self.log.append(f"<< {event.step_name}")


class TestScriptAdapter:
    def test_compose_flow_generates_files(self, tmp_output_dir):
        adapter = ScriptAdapter(presets={
            "selected_services": {"sonarr", "qbittorrent", "prowlarr"},
            "media_dir": "/mnt/media",
            "config_dir": "./config",
            "puid": "1000",
            "pgid": "1000",
            "tz": "America/New_York",
        })

        flow = compose_flow()
        FlowRunner(adapter).run(flow, tmp_output_dir)

        # Verify files were created
        assert (tmp_output_dir / ".env").exists()
        assert (tmp_output_dir / "docker-compose.yml").exists()

        # Verify .env content
        env = (tmp_output_dir / ".env").read_text()
        assert "MEDIA_DIR=/mnt/media" in env
        assert "TZ=America/New_York" in env

        # Verify compose content
        compose = (tmp_output_dir / "docker-compose.yml").read_text()
        assert "sonarr" in compose
        assert "qbittorrent" in compose
        assert "prowlarr" in compose

        # Verify events were logged
        assert ">> select_services" in adapter.log
        assert "<< generate_files" in adapter.log
