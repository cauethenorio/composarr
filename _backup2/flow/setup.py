"""Setup flow — configure settings, apply to running services."""

from __future__ import annotations

import subprocess
import xml.etree.ElementTree as ET
from collections.abc import Generator
from pathlib import Path
from typing import Any

import yaml

from .core import Event, Flow, FlowContext, InputField, Step, StepError, StepProgress
from .util import (
    build_infra,
    ensure_containers_running,
    load_settings_yaml,
    parse_compose_services,
    resolve_nested,
    set_nested,
)


class CollectSettingsStep(Step):
    """Collect shared auth credentials and per-service settings from the user."""

    name = "collect_settings"
    description = "Configure shared credentials and service settings"

    def __init__(self, output_dir: Path | None = None) -> None:
        self._output_dir = output_dir

    def _resolve_output_dir(self, ctx: FlowContext | None = None) -> Path:
        if self._output_dir is not None:
            return self._output_dir
        if ctx is not None:
            return ctx.output_dir
        raise ValueError("No output_dir available")

    def inputs(self, ctx: FlowContext) -> list[InputField]:
        from services import ALL_SERVICES

        output_dir = self._resolve_output_dir(ctx)
        chosen = parse_compose_services(output_dir)
        existing = load_settings_yaml(output_dir)

        fields: list[InputField] = [
            InputField(
                key="shared_auth.username",
                type="str",
                name="Username",
                description="Shared admin username for all services",
                default=_prefill(existing, "username", "admin"),
                group="Shared Auth",
            ),
            InputField(
                key="shared_auth.password",
                type="password",
                name="Password",
                description="Shared admin password for all services",
                default=_prefill(existing, "password", ""),
                group="Shared Auth",
            ),
        ]

        for entry in ALL_SERVICES:
            svc_cls = entry["service"]
            if svc_cls.name not in chosen:
                continue
            for patch_cls in svc_cls.patches():
                if patch_cls.hidden:
                    continue
                if patch_cls.depends_on and not patch_cls.depends_on.issubset(chosen):
                    continue

                prefill_val = None
                if existing:
                    svc_saved = (existing.get("services") or {}).get(svc_cls.name, {})
                    prefill_val = resolve_nested(svc_saved, patch_cls.key)

                fields.append(
                    InputField(
                        key=f"setting.{svc_cls.name}.{patch_cls.key}",
                        type=patch_cls.type,
                        name=patch_cls.name,
                        description=patch_cls.description,
                        default=prefill_val if prefill_val is not None else patch_cls.default,
                        group=svc_cls.display_name,
                        choices=patch_cls.choices,
                    )
                )

        # Recyclarr 4K toggle
        if "recyclarr" in chosen:
            fields.append(
                InputField(
                    key="recyclarr.uhd",
                    type="bool",
                    name="4K Quality Profiles",
                    description="Use UHD/4K quality profiles instead of 1080p",
                    default=False,
                    group="Recyclarr",
                )
            )

        return fields

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        output_dir = self._resolve_output_dir(ctx)
        chosen = parse_compose_services(output_dir)
        ctx.set("selected_services", chosen)

        shared_auth: dict[str, str] = {
            "username": ctx.get("shared_auth.username"),
            "password": ctx.get("shared_auth.password"),
        }
        ctx.set("shared_auth", shared_auth)

        service_settings: dict[str, dict[str, Any]] = {}
        for key in list(ctx.data.keys()):
            if not key.startswith("setting."):
                continue
            parts = key.split(".", 2)
            if len(parts) != 3:
                continue
            _, svc_name, action_key = parts
            service_settings.setdefault(svc_name, {})[action_key] = ctx.get(key)
        ctx.set("service_settings", service_settings)

        yield StepProgress(
            f"Settings collected for {len(service_settings)} services",
            detail=f"shared_auth user={shared_auth['username']}",
        )


class SaveSettingsStep(Step):
    """Write composarr-settings.yaml to disk."""

    name = "save_settings"
    description = "Save settings to composarr-settings.yaml"

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        service_settings: dict[str, dict[str, Any]] = ctx.get("service_settings")
        shared_auth: dict[str, str] = ctx.get("shared_auth")

        settings_data: dict = {"services": {}}
        for svc_name, svc_vals in service_settings.items():
            flat = dict(svc_vals)
            # convert sets to sorted lists for clean YAML
            flat = {k: sorted(v) if isinstance(v, set) else v for k, v in flat.items()}
            flat["auth.username"] = shared_auth.get("username", "admin")
            flat["auth.password"] = shared_auth.get("password", "")
            nested: dict = {}
            for key, val in flat.items():
                set_nested(nested, key, val)
            settings_data["services"][svc_name] = nested

        # Also write entries for services with no user-facing settings
        # (they still need auth persisted)
        chosen = ctx.get("selected_services")
        for svc_name in chosen:
            if svc_name not in settings_data["services"]:
                nested = {}
                set_nested(nested, "auth.username", shared_auth.get("username", "admin"))
                set_nested(nested, "auth.password", shared_auth.get("password", ""))
                settings_data["services"][svc_name] = nested

        path = ctx.output_dir / "composarr-settings.yaml"
        path.write_text(yaml.dump(settings_data, default_flow_style=False, sort_keys=False))
        ctx.set("settings_path", path)

        yield StepProgress(f"Settings saved to {path.name}")


class EnsureRunningStep(Step):
    """Start containers if not already running."""

    name = "ensure_running"
    description = "Ensure Docker containers are running"

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        messages: list[str] = []

        def log(msg: str) -> None:
            messages.append(msg)

        success = ensure_containers_running(ctx.output_dir, log)

        for msg in messages:
            yield StepProgress(msg)

        if not success:
            yield StepError(
                step_name=self.name,
                error="Failed to start containers",
                recoverable=False,
            )


class WaitForServicesStep(Step):
    """Wait for each selected service to respond to HTTP."""

    name = "wait_for_services"
    description = "Wait for services to be ready"

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        from services import get_services

        chosen: set[str] = ctx.get("selected_services")
        infra = build_infra(ctx.output_dir)
        implemented = get_services(chosen, infra)

        for svc in implemented:
            yield StepProgress(f"Waiting for {svc.display_name}...")
            if svc.wait_until_ready(timeout=60):
                yield StepProgress(f"{svc.display_name} is ready")
            else:
                yield StepProgress(f"WARNING: {svc.display_name} not responding after 60s")


class ApplySettingsStep(Step):
    """Push settings to running services via HTTP APIs."""

    name = "apply_settings"
    description = "Apply settings to running services"

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        from services import get_services

        chosen: set[str] = ctx.get("selected_services")
        service_settings: dict[str, dict[str, Any]] = ctx.get("service_settings")
        shared_auth: dict[str, str] = ctx.get("shared_auth")

        infra = build_infra(ctx.output_dir)
        implemented = get_services(chosen, infra)

        for svc in implemented:
            client = svc.create_client()
            svc.authenticate(client, shared_auth)
            svc_vals = service_settings.get(svc.name, {})

            if svc.name == "qbittorrent":
                svc_vals["categories"] = _build_qbt_categories(
                    chosen,
                    svc_vals.get("save_path", "/data/downloads/torrents/"),
                )

            # Build services dict for cross-service patches (e.g. download client)
            services_map: dict = {}
            for svc_name in chosen:
                peer = _make_service(svc_name, svc.infra)
                if peer is not None:
                    services_map[svc_name] = peer

            for patch_cls in svc.patches():
                if patch_cls.depends_on and not patch_cls.depends_on.issubset(chosen):
                    continue

                try:
                    patch = patch_cls(
                        client=client, infra=svc.infra, shared_auth=shared_auth,
                        saved_config=svc_vals, services=services_map,
                    )
                    patch.push()
                    yield StepProgress(f"[{svc.display_name}] {patch.name}: OK")
                except Exception as e:
                    yield StepError(
                        step_name=self.name,
                        error=f"[{svc.display_name}] {patch_cls.name}: {e}",
                        recoverable=True,
                    )

            client.close()


class RunRecyclarrStep(Step):
    """Generate recyclarr.yml and run sync to push CFs + quality profiles."""

    name = "run_recyclarr"
    description = "Sync TRaSH quality profiles via Recyclarr"

    def skip_if(self, ctx: FlowContext) -> str | None:
        chosen = ctx.get("selected_services")
        if "recyclarr" not in chosen:
            return "Recyclarr not selected"
        return None

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        infra = build_infra(ctx.output_dir)
        uhd = ctx.data.get("recyclarr.uhd", False)

        # Read API keys
        sonarr_key = self._read_api_key(infra.config_dir / "sonarr" / "config.xml")
        radarr_key = self._read_api_key(infra.config_dir / "radarr" / "config.xml")

        if not sonarr_key and not radarr_key:
            yield StepError(
                step_name=self.name,
                error="No API keys found for Sonarr or Radarr",
                recoverable=True,
            )
            return

        yield StepProgress("Generating recyclarr.yml...")
        config = self._build_config(sonarr_key, radarr_key, uhd)

        config_dir = infra.config_dir / "recyclarr"
        config_dir.mkdir(parents=True, exist_ok=True)
        config_path = config_dir / "recyclarr.yml"
        config_path.write_text(yaml.dump(config, default_flow_style=False, sort_keys=False))

        yield StepProgress("Running recyclarr sync...")
        result = subprocess.run(
            ["docker", "compose", "run", "--rm", "recyclarr", "sync"],
            capture_output=True, text=True, cwd=str(ctx.output_dir),
        )

        if result.returncode == 0:
            yield StepProgress("Recyclarr sync complete")
        else:
            yield StepError(
                step_name=self.name,
                error=f"Recyclarr sync failed: {result.stderr[:200]}",
                recoverable=True,
            )

    def _read_api_key(self, config_path: Path) -> str | None:
        if not config_path.exists():
            return None
        tree = ET.parse(config_path)
        key_el = tree.find("ApiKey")
        return key_el.text if key_el is not None else None

    def _build_config(
        self, sonarr_key: str | None, radarr_key: str | None, uhd: bool
    ) -> dict:
        config: dict = {}

        if sonarr_key:
            profile = "WEB-2160p v4" if uhd else "WEB-1080p v4"
            config["sonarr"] = {
                "series": {
                    "base_url": "http://sonarr:8989",
                    "api_key": sonarr_key,
                    "delete_old_custom_formats": True,
                    "replace_existing_custom_formats": True,
                    "quality_definition": {"type": "series"},
                    "include": [{"template": profile}],
                },
            }

        if radarr_key:
            profile = "UHD Bluray + WEB" if uhd else "HD Bluray + WEB"
            config["radarr"] = {
                "movies": {
                    "base_url": "http://radarr:7878",
                    "api_key": radarr_key,
                    "delete_old_custom_formats": True,
                    "replace_existing_custom_formats": True,
                    "quality_definition": {"type": "movie"},
                    "include": [{"template": profile}],
                },
            }

        return config


def setup_flow(output_dir: Path) -> Flow:
    """Create the Setup mode flow."""
    return Flow(
        name="setup",
        description="Configure settings and apply to running services",
        steps=[
            CollectSettingsStep(output_dir),
            SaveSettingsStep(),
            EnsureRunningStep(),
            WaitForServicesStep(),
            ApplySettingsStep(),
            RunRecyclarrStep(),
        ],
    )


def _build_qbt_categories(
    chosen: set[str], save_path: str = "/data/downloads/torrents/"
) -> list[dict]:
    """Build qBittorrent categories list based on selected arr services."""
    save_base = save_path.rstrip("/")
    cats = []
    if "sonarr" in chosen:
        cats.append({"name": "sonarr", "save_path": f"{save_base}/sonarr/"})
    if "radarr" in chosen:
        cats.append({"name": "radarr", "save_path": f"{save_base}/radarr/"})
    return cats


def _make_service(name: str, infra):
    """Instantiate a service by name."""
    from services import ALL_SERVICES

    for entry in ALL_SERVICES:
        if entry["service"].name == name:
            return entry["service"](infra)
    return None


def _prefill(existing: dict | None, auth_key: str, fallback: str) -> str:
    """Extract an auth value from existing settings for prefill."""
    if not existing:
        return fallback
    services = existing.get("services", {})
    for _name, cfg in services.items():
        auth = cfg.get("auth", {})
        if auth_key in auth:
            return auth[auth_key]
    return fallback
