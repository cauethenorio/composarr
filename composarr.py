"""Composarr — media stack setup wizard."""

from __future__ import annotations

from itertools import groupby
from pathlib import Path

import httpx

import ui
from flow.compose import ComposeService
from flow.patches import PatchService
from flow.util import build_env, ensure_running, instantiate_services
from services.base import AuthCreds, ComposarrPrompt, Env, ServiceEntry


def _is_auth_failure(e: Exception) -> bool:
    """Detect authentication failures across all service client types."""
    if isinstance(e, httpx.HTTPStatusError) and e.response.status_code == 401:
        return True
    if isinstance(e, RuntimeError) and "login failed" in str(e).lower():
        return True
    return False


class Composarr:
    """Orchestrates the three-phase setup flow.

    Customize by subclassing and overriding class attributes:
        compose_service_class, patch_service_class, prompt_service_class
    """

    compose_service_class = ComposeService
    patch_service_class = PatchService
    prompt_service_class: type[ComposarrPrompt]

    def __init__(self, output_dir: Path, registry: list[ServiceEntry]):
        self.output_dir = output_dir
        self.registry = registry
        self.prompter = self.prompt_service_class()
        self.composer = self.compose_service_class(output_dir / "docker-compose.yml")
        self.patcher = self.patch_service_class(output_dir / "composarr-patches.yaml")

    def run_compose(self):
        """Phase 1: Select services and generate docker-compose."""
        services = self.prompter.select_services(self.registry)
        env = self.prompter.collect_env()
        # Override output_dir in env to match our output_dir
        env = Env(
            config_dir=env.config_dir,
            data_dir=env.data_dir,
            output_dir=self.output_dir,
            puid=env.puid,
            pgid=env.pgid,
            tz=env.tz,
        )
        self.composer.generate(services, env)
        self.composer.ensure_dirs(services, env)

    def run_select(self):
        """Phase 2: Collect auth and patch selections."""
        service_names = self.composer.parse_services()
        auth = self.prompter.collect_auth()
        selections = self.prompter.select_patches(service_names, self.registry)
        self.patcher.save(auth, selections)

    def run_apply(self):
        """Phase 3: Apply patches to running services."""
        env = build_env(self.output_dir)

        if not ensure_running(self.output_dir):
            ui.print_abort("Cannot apply patches: services failed to start")
            return

        config = self.patcher.load_config()
        auth = AuthCreds(**config["auth"])
        patch_map = config["patches"]

        all_needed = {name for name, keys in patch_map.items() if keys}
        for entry in self.registry:
            for patch_cls in entry.patches:
                if patch_cls.target_class.name in patch_map:
                    all_needed.update(dep.name for dep in patch_cls.dependencies())

        active_services = instantiate_services(
            env, self.registry, all_needed, auth=auth
        )

        ui.print_phase("Applying patches")

        skip_services: set[str] = set()

        for svc in active_services.values():
            if not svc.port:
                continue
            with ui.service_spinner(svc.display_name):
                ready = svc.wait_until_ready(timeout=60)
            if not ready:
                ui.print_not_ready(svc.display_name)
                skip_services.add(svc.name)

        patches = self.patcher.load(env, self.registry, active_services)
        applied = skipped = errors = 0

        display_names = {e.service.name: e.service.display_name for e in self.registry}

        for svc_name, group in groupby(patches, key=lambda p: p.target_class.name):
            if svc_name in skip_services:
                ui.print_service_skipped(
                    display_names.get(svc_name, svc_name), "not reachable"
                )
                continue

            ui.print_service_header(display_names.get(svc_name, svc_name))
            for patch in group:
                if svc_name in skip_services:
                    skipped += 1
                    continue

                try:
                    already = patch.is_applied()
                    if not already:
                        patch.apply()

                    if not already:
                        ui.print_patch_applied(patch.description)
                        applied += 1
                    else:
                        ui.print_patch_skipped(patch.description)
                        skipped += 1
                except Exception as e:
                    e_first_line = str(e).split("\n")[0]
                    svc_display = display_names.get(svc_name, svc_name)
                    ui.print_patch_error(
                        f"{svc_display} > {patch.description}", e_first_line
                    )
                    errors += 1

                    if _is_auth_failure(e):
                        ui.print_service_skipped(svc_display, "authentication failed")
                        skip_services.add(svc_name)

        ui.print_summary(applied, skipped, errors)

        service_urls = [
            (svc.display_name, svc.port) for svc in active_services.values() if svc.port
        ]
        if service_urls:
            ui.print_service_urls(service_urls)

    def run(self):
        """Main flow: compose → select → apply."""
        if not self.composer.exists():
            self.run_compose()
        if not self.patcher.exists():
            self.run_select()
        self.run_apply()
