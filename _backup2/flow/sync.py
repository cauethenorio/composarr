"""Sync flow — compare live vs saved settings, push selected changes."""

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .core import Event, Flow, FlowContext, InputField, Step, StepError, StepProgress
from .util import build_infra, load_settings_yaml, parse_compose_services, resolve_nested


# ── PatchDiff dataclass ──────────────────────────────────────────────


@dataclass
class PatchDiff:
    key: str
    name: str
    live_value: Any
    saved_value: Any
    is_different: bool


# ── Helper ────────────────────────────────────────────────────────────


def _make_service(name: str, infra):
    """Instantiate a service by name from the global registry."""
    from services import ALL_SERVICES

    for entry in ALL_SERVICES:
        if entry["service"].name == name:
            return entry["service"](infra)
    return None


def _get_services(names: set[str], infra):
    """Instantiate services that have configurable patches."""
    from services import ALL_SERVICES

    return [
        entry["service"](infra)
        for entry in ALL_SERVICES
        if entry["service"].name in names and entry["service"].patches()
    ]


def _fmt(val: Any) -> str:
    if isinstance(val, list):
        return ", ".join(str(v) for v in val)
    return str(val)


# ── Steps ─────────────────────────────────────────────────────────────


class ReadDiffsStep(Step):
    """Read live service values and compare against saved settings."""

    name = "read_diffs"
    description = "Read live settings and compute diffs against saved values"

    def __init__(self, output_dir: Path) -> None:
        self._output_dir = output_dir

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        # 1. Parse docker-compose.yml for chosen services
        chosen = parse_compose_services(self._output_dir)
        ctx.set("selected_services", chosen)

        # 2. Load saved settings and extract auth hint
        saved_settings = load_settings_yaml(self._output_dir) or {}
        saved_svc = saved_settings.get("services", {})

        auth_hint: dict[str, str] = {}
        for _name, cfg in saved_svc.items():
            auth = cfg.get("auth", {})
            if auth.get("username"):
                auth_hint = {
                    "username": auth["username"],
                    "password": auth.get("password", ""),
                }
                break

        ctx.set("auth_hint", auth_hint)

        # 3. Build infra and iterate services
        infra = build_infra(self._output_dir)
        implemented = _get_services(chosen, infra)

        all_diffs: list[tuple[str, str, list[PatchDiff]]] = []

        for svc in implemented:
            yield StepProgress(f"Reading {svc.display_name}...")

            try:
                client = svc.create_client()
            except Exception as exc:
                yield StepError(
                    self.name,
                    f"[{svc.display_name}] Could not create client: {exc}",
                    recoverable=True,
                )
                continue

            # Authenticate
            try:
                ok = svc.authenticate(client, auth_hint)
                if not ok:
                    yield StepError(
                        self.name,
                        f"[{svc.display_name}] Authentication failed",
                        recoverable=True,
                    )
                    client.close()
                    continue
            except Exception as exc:
                yield StepError(
                    self.name,
                    f"[{svc.display_name}] Authentication error: {exc}",
                    recoverable=True,
                )
                client.close()
                continue

            # Ensure auth is configured — push if not set up yet
            svc_saved = saved_svc.get(svc.name, {})
            for patch_cls in svc.patches():
                if patch_cls.key != "auth":
                    continue
                try:
                    patch = patch_cls(
                        client=client, infra=svc.infra, shared_auth=auth_hint,
                        saved_config=svc_saved,
                    )
                    if not patch.current:
                        patch.push()
                        yield StepProgress(
                            f"[{svc.display_name}] Auth was not configured, applied"
                        )
                except Exception as exc:
                    yield StepError(
                        self.name,
                        f"[{svc.display_name}] Auth check failed: {exc}",
                        recoverable=True,
                    )

            # Read live values
            svc_diffs: list[PatchDiff] = []

            for patch_cls in svc.patches():
                if patch_cls.hidden:
                    continue
                if patch_cls.depends_on and not patch_cls.depends_on.issubset(chosen):
                    continue
                try:
                    patch = patch_cls(
                        client=client, infra=svc.infra, shared_auth=auth_hint,
                        saved_config=svc_saved,
                    )
                    live_val = patch.current
                except Exception as exc:
                    yield StepError(
                        self.name,
                        f"[{svc.display_name}] {patch_cls.name}: read error — {exc}",
                        recoverable=True,
                    )
                    live_val = patch_cls.default

                saved_val = resolve_nested(svc_saved, patch_cls.key)
                if saved_val is None:
                    saved_val = patch_cls.default

                svc_diffs.append(
                    PatchDiff(
                        key=patch_cls.key,
                        name=patch_cls.name,
                        live_value=live_val,
                        saved_value=saved_val,
                        is_different=live_val != saved_val,
                    )
                )

            client.close()
            all_diffs.append((svc.name, svc.display_name, svc_diffs))

        ctx.set("diffs", all_diffs)
        yield StepProgress(f"Computed diffs for {len(all_diffs)} service(s)")


class SelectDiffsStep(Step):
    """Let the user choose which diffs to push."""

    name = "select_diffs"
    description = "Select which settings to push to live services"

    def inputs(self, ctx: FlowContext) -> list[InputField]:
        diffs: list[tuple[str, str, list[PatchDiff]]] = (
            ctx.get("diffs") if ctx.has("diffs") else []
        )
        choices = []
        for svc_name, display_name, svc_diffs in diffs:
            for d in svc_diffs:
                if d.is_different:
                    choices.append({
                        "name": f"{svc_name}::{d.key}",
                        "display_name": (
                            f"{display_name} > Push {d.name}: "
                            f"{_fmt(d.saved_value)} → service "
                            f"(live: {_fmt(d.live_value)})"
                        ),
                    })
        return [
            InputField(
                key="selected_diffs",
                type="multi_choice",
                name="Settings to push",
                description="Select which saved values to push to live services",
                choices=choices,
                default={c["name"] for c in choices},
                required=False,
            )
        ]

    def skip_if(self, ctx: FlowContext) -> str | None:
        if not ctx.has("diffs"):
            return "No diffs available"

        diffs = ctx.get("diffs")
        if not diffs:
            return "No services with configurable patches"

        # Check if anything is actually different
        any_different = False
        for _svc_name, _display, svc_diffs in diffs:
            for d in svc_diffs:
                if d.is_different:
                    any_different = True
                    break
            if any_different:
                break

        if not any_different:
            return "All settings are in sync"

        return None

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        # Convert selected tags (set of "svc::key" strings) back to structured format
        selected_tags = ctx.get("selected_diffs")
        if isinstance(selected_tags, list):
            selected_tags = set(selected_tags)

        diffs: list[tuple[str, str, list[PatchDiff]]] = (
            ctx.get("diffs") if ctx.has("diffs") else []
        )

        result: dict[str, list[tuple[str, Any]]] = {}
        for svc_name, _, svc_diffs in diffs:
            for d in svc_diffs:
                tag = f"{svc_name}::{d.key}"
                if tag in selected_tags:
                    result.setdefault(svc_name, []).append((d.key, d.saved_value))

        ctx.set("selected_diffs", result)
        yield StepProgress("Diff selection recorded")


class PushSettingsStep(Step):
    """Push selected saved values to live services."""

    name = "push_settings"
    description = "Push selected settings to live services"

    def skip_if(self, ctx: FlowContext) -> str | None:
        if not ctx.has("selected_diffs"):
            return "No settings selected to push"

        selected = ctx.get("selected_diffs")
        if not selected:
            return "No settings selected to push"

        return None

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        selected_diffs: dict[str, list[tuple[str, Any]]] = ctx.get("selected_diffs")
        chosen: set[str] = ctx.get("selected_services")
        auth_hint: dict[str, str] = ctx.get("auth_hint")

        infra = build_infra(ctx.output_dir)
        implemented = _get_services(chosen, infra)

        for svc in implemented:
            if svc.name not in selected_diffs:
                continue

            yield StepProgress(f"Pushing to {svc.display_name}...")

            try:
                client = svc.create_client()
            except Exception as exc:
                yield StepError(
                    self.name,
                    f"[{svc.display_name}] Could not create client: {exc}",
                    recoverable=True,
                )
                continue

            # Authenticate
            try:
                ok = svc.authenticate(client, auth_hint)
                if not ok:
                    yield StepError(
                        self.name,
                        f"[{svc.display_name}] Authentication failed",
                        recoverable=True,
                    )
                    client.close()
                    continue
            except Exception as exc:
                yield StepError(
                    self.name,
                    f"[{svc.display_name}] Authentication error: {exc}",
                    recoverable=True,
                )
                client.close()
                continue

            # Build services map for cross-service patches
            services_map: dict = {}
            for svc_name in chosen:
                peer = _make_service(svc_name, svc.infra)
                if peer is not None:
                    services_map[svc_name] = peer

            # Build saved config with selected values overlaid
            saved_svc = (load_settings_yaml(ctx.output_dir) or {}).get("services", {})
            svc_saved = dict(saved_svc.get(svc.name, {}))

            for key, value in selected_diffs[svc.name]:
                for patch_cls in svc.patches():
                    if patch_cls.key != key:
                        continue

                    try:
                        patch = patch_cls(
                            client=client, infra=svc.infra, shared_auth=auth_hint,
                            saved_config=svc_saved, services=services_map,
                        )
                        patch.push()
                        yield StepProgress(
                            f"[{svc.display_name}] {patch_cls.name}: pushed"
                        )
                    except Exception as exc:
                        yield StepError(
                            self.name,
                            f"[{svc.display_name}] {patch_cls.name}: ERROR — {exc}",
                            recoverable=True,
                        )
                    break

            client.close()

        yield StepProgress("Sync complete.")


# ── Factory ───────────────────────────────────────────────────────────


def sync_flow(output_dir: Path) -> Flow:
    """Create the Sync flow with all steps."""
    return Flow(
        name="sync",
        description="Compare live service settings against saved values and push changes",
        steps=[
            ReadDiffsStep(output_dir),
            SelectDiffsStep(),
            PushSettingsStep(),
        ],
    )
