"""Tests for flow.setup — Step-based Setup flow."""

from __future__ import annotations

from pathlib import Path

import yaml

from flow.core import FlowContext
from flow.setup import (
    CollectSettingsStep,
    SaveSettingsStep,
    setup_flow,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _write_compose_and_env(output_dir: Path, services: set[str]) -> None:
    compose_data = {"services": {name: {"image": f"test/{name}"} for name in services}}
    (output_dir / "docker-compose.yml").write_text(yaml.dump(compose_data))
    (output_dir / ".env").write_text(
        "PUID=1000\nPGID=1000\nTZ=UTC\nCONFIG_DIR=./config\nMEDIA_DIR=/mnt/data\n"
    )


# ---------------------------------------------------------------------------
# TestCollectSettingsStep
# ---------------------------------------------------------------------------


class TestCollectSettingsStep:
    def test_declares_shared_auth_inputs(self, tmp_output_dir: Path) -> None:
        _write_compose_and_env(tmp_output_dir, {"sonarr", "qbittorrent"})
        step = CollectSettingsStep(output_dir=tmp_output_dir)

        fields = step.inputs(FlowContext(output_dir=tmp_output_dir))
        keys = {f.key for f in fields}

        assert "shared_auth.username" in keys
        assert "shared_auth.password" in keys

    def test_shared_auth_defaults(self, tmp_output_dir: Path) -> None:
        _write_compose_and_env(tmp_output_dir, {"sonarr", "qbittorrent"})
        step = CollectSettingsStep(output_dir=tmp_output_dir)

        fields = step.inputs(FlowContext(output_dir=tmp_output_dir))
        by_key = {f.key: f for f in fields}

        assert by_key["shared_auth.username"].default == "admin"
        assert by_key["shared_auth.password"].default == ""

    def test_includes_per_service_fields(self, tmp_output_dir: Path) -> None:
        _write_compose_and_env(tmp_output_dir, {"sonarr", "qbittorrent"})
        step = CollectSettingsStep(output_dir=tmp_output_dir)

        fields = step.inputs(FlowContext(output_dir=tmp_output_dir))
        keys = {f.key for f in fields}

        # Sonarr has root_folders action
        assert "setting.sonarr.root_folders" in keys
        # qBittorrent has save_path action
        assert "setting.qbittorrent.save_path" in keys

    def test_excludes_hidden_and_auth_actions(self, tmp_output_dir: Path) -> None:
        _write_compose_and_env(tmp_output_dir, {"qbittorrent"})
        step = CollectSettingsStep(output_dir=tmp_output_dir)

        fields = step.inputs(FlowContext(output_dir=tmp_output_dir))
        keys = {f.key for f in fields}

        # categories is hidden on qBittorrent
        assert "setting.qbittorrent.categories" not in keys
        # auth is hidden (handled by shared_auth)
        assert "setting.qbittorrent.auth" not in keys

    def test_prefill_from_existing_settings(self, tmp_output_dir: Path) -> None:
        _write_compose_and_env(tmp_output_dir, {"qbittorrent"})
        # Write existing settings
        existing = {
            "services": {
                "qbittorrent": {
                    "auth": {"username": "myuser", "password": "mypass"},
                    "save_path": "/custom/path/",
                }
            }
        }
        (tmp_output_dir / "composarr-settings.yaml").write_text(yaml.dump(existing))

        step = CollectSettingsStep(output_dir=tmp_output_dir)
        fields = step.inputs(FlowContext(output_dir=tmp_output_dir))
        by_key = {f.key: f for f in fields}

        assert by_key["shared_auth.username"].default == "myuser"
        assert by_key["shared_auth.password"].default == "mypass"
        assert by_key["setting.qbittorrent.save_path"].default == "/custom/path/"

    def test_execute_sets_context(self, tmp_output_dir: Path) -> None:
        _write_compose_and_env(tmp_output_dir, {"sonarr", "qbittorrent"})
        step = CollectSettingsStep(output_dir=tmp_output_dir)

        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("shared_auth.username", "admin")
        ctx.set("shared_auth.password", "secret")
        ctx.set("setting.sonarr.root_folders", ["/data/tv"])
        ctx.set("setting.qbittorrent.save_path", "/data/downloads/")

        list(step.execute(ctx))

        assert ctx.has("selected_services")
        assert ctx.has("shared_auth")
        assert ctx.has("service_settings")

        shared_auth = ctx.get("shared_auth")
        assert shared_auth["username"] == "admin"
        assert shared_auth["password"] == "secret"

        service_settings = ctx.get("service_settings")
        assert service_settings["sonarr"]["root_folders"] == ["/data/tv"]
        assert service_settings["qbittorrent"]["save_path"] == "/data/downloads/"


# ---------------------------------------------------------------------------
# TestSaveSettingsStep
# ---------------------------------------------------------------------------


class TestSaveSettingsStep:
    def test_saves_yaml(self, tmp_output_dir: Path) -> None:
        step = SaveSettingsStep()

        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("selected_services", {"sonarr", "qbittorrent"})
        ctx.set("shared_auth", {"username": "admin", "password": "secret"})
        ctx.set("service_settings", {
            "sonarr": {"root_folders": ["/data/tv"]},
            "qbittorrent": {"save_path": "/data/downloads/"},
        })

        list(step.execute(ctx))

        settings_path = tmp_output_dir / "composarr-settings.yaml"
        assert settings_path.exists()
        assert ctx.get("settings_path") == settings_path

        data = yaml.safe_load(settings_path.read_text())
        assert "services" in data

        # Sonarr section
        sonarr = data["services"]["sonarr"]
        assert sonarr["root_folders"] == ["/data/tv"]
        assert sonarr["auth"]["username"] == "admin"
        assert sonarr["auth"]["password"] == "secret"

        # qBittorrent section
        qbt = data["services"]["qbittorrent"]
        assert qbt["save_path"] == "/data/downloads/"
        assert qbt["auth"]["username"] == "admin"
        assert qbt["auth"]["password"] == "secret"

    def test_saves_auth_for_services_without_settings(self, tmp_output_dir: Path) -> None:
        """Services that have no user-facing actions still get auth persisted."""
        step = SaveSettingsStep()

        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("selected_services", {"prowlarr"})
        ctx.set("shared_auth", {"username": "admin", "password": "pass123"})
        ctx.set("service_settings", {})

        list(step.execute(ctx))

        data = yaml.safe_load((tmp_output_dir / "composarr-settings.yaml").read_text())
        prowlarr = data["services"]["prowlarr"]
        assert prowlarr["auth"]["username"] == "admin"
        assert prowlarr["auth"]["password"] == "pass123"


# ---------------------------------------------------------------------------
# TestSetupFlowFactory
# ---------------------------------------------------------------------------


class TestSetupFlowFactory:
    def test_creates_flow_with_expected_steps(self, tmp_output_dir: Path) -> None:
        flow = setup_flow(tmp_output_dir)

        assert flow.name == "setup"
        assert len(flow.steps) == 6

        step_names = [step.name for step in flow.steps]
        assert step_names == [
            "collect_settings",
            "save_settings",
            "ensure_running",
            "wait_for_services",
            "apply_settings",
            "run_recyclarr",
        ]

    def test_first_step_has_output_dir(self, tmp_output_dir: Path) -> None:
        flow = setup_flow(tmp_output_dir)

        collect_step = flow.steps[0]
        assert isinstance(collect_step, CollectSettingsStep)
        assert collect_step._output_dir == tmp_output_dir
