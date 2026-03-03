"""Compose flow — select services + infra, generate docker-compose files."""

from __future__ import annotations

from collections.abc import Generator

from .core import Event, Flow, FlowContext, InputField, Step, StepProgress
from .util import detect_ids, detect_timezone, TIMEZONES


class SelectServicesStep(Step):
    """User selects which services to include in the stack."""
    name = "select_services"
    description = "Choose which services to include"

    def inputs(self, ctx: FlowContext) -> list[InputField]:
        from services import ALL_SERVICES, DEFAULT_SELECTED
        choices = [
            {"name": entry["service"].name,
             "display_name": entry["service"].display_name,
             "description": entry["service"].description,
             "group": entry["group"],
             "required": entry.get("required", False)}
            for entry in ALL_SERVICES
        ]
        return [
            InputField(
                key="selected_services",
                type="multi_choice",
                name="Services",
                description="Select services for your media stack",
                default=DEFAULT_SELECTED,
                choices=choices,
            )
        ]

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        selected = ctx.get("selected_services")
        yield StepProgress(f"Selected {len(selected)} services")


class CollectInfraStep(Step):
    """User configures paths and system settings."""
    name = "collect_infra"
    description = "Configure infrastructure settings"

    def inputs(self, ctx: FlowContext) -> list[InputField]:
        puid, pgid = detect_ids()
        tz = detect_timezone()
        return [
            InputField(key="media_dir", type="str", name="Media Directory",
                       description="Host path to your media library",
                       default="/mnt/data", group="Storage"),
            InputField(key="config_dir", type="str", name="Config Directory",
                       description="Host path where service configs are stored",
                       default="./config", group="Storage"),
            InputField(key="puid", type="str", name="PUID",
                       description="User ID for file permissions",
                       default=puid, group="System"),
            InputField(key="pgid", type="str", name="PGID",
                       description="Group ID for file permissions",
                       default=pgid, group="System"),
            InputField(key="tz", type="choice", name="Timezone",
                       description="System timezone",
                       default=tz, choices=TIMEZONES, group="System"),
        ]

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        yield StepProgress("Infrastructure settings collected")


class GenerateFilesStep(Step):
    """Generate .env and docker-compose.yml files."""
    name = "generate_files"
    description = "Generate docker-compose and environment files"

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        from services import ALL_SERVICES

        selected = ctx.get("selected_services")

        yield StepProgress("Generating .env file...")
        env_content = "\n".join([
            f"PUID={ctx.get('puid')}",
            f"PGID={ctx.get('pgid')}",
            f"TZ={ctx.get('tz')}",
            f"CONFIG_DIR={ctx.get('config_dir')}",
            f"MEDIA_DIR={ctx.get('media_dir')}",
        ]) + "\n"
        env_path = ctx.output_dir / ".env"
        env_path.write_text(env_content)
        ctx.set("env_path", env_path)

        yield StepProgress("Generating docker-compose.yml...")
        header = """\
name: composarr

x-common: &common
  environment: &common-env
    PUID: ${PUID}
    PGID: ${PGID}
    TZ: ${TZ}
  restart: unless-stopped

services:"""
        blocks = [
            entry["service"].compose_block()
            for entry in ALL_SERVICES
            if entry["service"].name in selected
        ]
        compose_content = header + "\n" + "\n\n".join(blocks) + "\n"
        compose_path = ctx.output_dir / "docker-compose.yml"
        compose_path.write_text(compose_content)
        ctx.set("compose_path", compose_path)

        yield StepProgress("Files generated successfully")


def compose_flow() -> Flow:
    """Create the Compose mode flow."""
    return Flow(
        name="compose",
        description="Select services and generate docker-compose files",
        steps=[SelectServicesStep(), CollectInfraStep(), GenerateFilesStep()],
    )
