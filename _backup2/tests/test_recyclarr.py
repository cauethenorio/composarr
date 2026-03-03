"""Tests for Recyclarr service and setup flow integration."""

from __future__ import annotations

from pathlib import Path

from services.recyclarr.service import RecyclarrService
from services.base import Infra


class TestRecyclarrService:
    def test_class_attributes(self):
        assert RecyclarrService.name == "recyclarr"
        assert RecyclarrService.needs_media is False
        assert RecyclarrService.image == "ghcr.io/recyclarr/recyclarr:latest"

    def test_patches_empty(self):
        assert RecyclarrService.patches() == []

    def test_compose_block_no_ports(self):
        block = RecyclarrService.compose_block()
        assert "ports:" not in block
        assert "recyclarr:/config" in block

    def test_is_ready_always_true(self):
        infra = Infra(
            config_dir=Path("/tmp"), media_dir=Path("/tmp"),
            output_dir=Path("/tmp"), puid="1000", pgid="1000", tz="UTC",
        )
        svc = RecyclarrService(infra)
        assert svc.is_ready() is True


class TestRecyclarrInRegistry:
    def test_registered(self):
        from services import ALL_SERVICES
        names = [e["service"].name for e in ALL_SERVICES]
        assert "recyclarr" in names


class TestRunRecyclarrStep:
    def test_skip_if_not_selected(self):
        from flow.setup import RunRecyclarrStep
        from flow.core import FlowContext
        step = RunRecyclarrStep()
        ctx = FlowContext(output_dir=Path("/tmp"))
        ctx.set("selected_services", {"sonarr", "radarr"})
        assert step.skip_if(ctx) is not None

    def test_no_skip_if_selected(self):
        from flow.setup import RunRecyclarrStep
        from flow.core import FlowContext
        step = RunRecyclarrStep()
        ctx = FlowContext(output_dir=Path("/tmp"))
        ctx.set("selected_services", {"sonarr", "radarr", "recyclarr"})
        assert step.skip_if(ctx) is None

    def test_build_config_1080p(self):
        from flow.setup import RunRecyclarrStep
        step = RunRecyclarrStep()
        config = step._build_config("sonarr-key", "radarr-key", uhd=False)
        assert "sonarr" in config
        assert "radarr" in config
        sonarr_cfg = config["sonarr"]["series"]
        assert sonarr_cfg["api_key"] == "sonarr-key"
        assert sonarr_cfg["include"][0]["template"] == "WEB-1080p v4"

    def test_build_config_4k(self):
        from flow.setup import RunRecyclarrStep
        step = RunRecyclarrStep()
        config = step._build_config("sonarr-key", "radarr-key", uhd=True)
        sonarr_cfg = config["sonarr"]["series"]
        radarr_cfg = config["radarr"]["movies"]
        assert sonarr_cfg["include"][0]["template"] == "WEB-2160p v4"
        assert radarr_cfg["include"][0]["template"] == "UHD Bluray + WEB"

    def test_build_config_sonarr_only(self):
        from flow.setup import RunRecyclarrStep
        step = RunRecyclarrStep()
        config = step._build_config("sonarr-key", None, uhd=False)
        assert "sonarr" in config
        assert "radarr" not in config

    def test_in_setup_flow(self):
        from flow.setup import setup_flow
        flow = setup_flow(Path("/tmp"))
        step_names = [s.name for s in flow.steps]
        assert "run_recyclarr" in step_names
        # Should be the last step
        assert step_names[-1] == "run_recyclarr"
