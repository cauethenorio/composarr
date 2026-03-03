"""Composarr — media stack setup wizard."""

from __future__ import annotations

import sys
from pathlib import Path

from flow.compose import ComposeService
from flow.patches import PatchService
from flow.util import build_env, ensure_running, instantiate_services
from services.base import ComposarrPrompt, Env


class Composarr:
    """Orchestrates the three-phase setup flow.

    Customize by subclassing and overriding class attributes:
        compose_service_class, patch_service_class, prompt_service_class
    """

    compose_service_class = ComposeService
    patch_service_class = PatchService
    prompt_service_class: type[ComposarrPrompt]

    def __init__(self, output_dir: Path, registry: list[dict]):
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
            media_dir=env.media_dir,
            output_dir=self.output_dir,
            puid=env.puid,
            pgid=env.pgid,
            tz=env.tz,
        )
        self.composer.generate(services, env)

    def run_select(self):
        """Phase 2: Collect auth and patch selections."""
        service_names = self.composer.parse_services()
        auth = self.prompter.collect_auth()
        selections = self.prompter.select_patches(service_names, self.registry)
        self.patcher.save(auth, selections)

    def run_apply(self):
        """Phase 3: Apply patches to running services."""
        env = build_env(self.output_dir)
        ensure_running(self.output_dir)

        # Determine which services are mentioned in patches
        config = self.patcher._load_config()
        patch_map = config["patches"]

        # Also collect all depends_on services
        all_needed = set(patch_map.keys())
        for entry in self.registry:
            for patch_cls in entry.get("patches", []):
                if patch_cls.target in patch_map:
                    all_needed.update(patch_cls.depends_on)

        active_services = instantiate_services(env, self.registry, all_needed)

        # Authenticate all services
        auth = config["auth"]
        for svc in active_services.values():
            client = svc.client
            svc.authenticate(client, auth)

        # Wait for services to be ready
        for svc in active_services.values():
            if svc.port > 0:
                print(f"Waiting for {svc.display_name}...")
                if svc.wait_until_ready(timeout=60):
                    print(f"  {svc.display_name} is ready")
                else:
                    print(f"  WARNING: {svc.display_name} not responding")

        # Load and apply patches
        patches = self.patcher.load(env, self.registry, active_services)
        for patch in patches:
            try:
                if not patch.is_applied():
                    patch.apply()
                    print(f"  [{patch.target}] {patch.name}: applied")
                else:
                    print(f"  [{patch.target}] {patch.name}: already applied")
            except Exception as e:
                print(f"  [{patch.target}] {patch.name}: ERROR — {e}")

    def run(self):
        """Main flow: compose → select → apply."""
        if not self.composer.exists():
            self.run_compose()
        if not self.patcher.exists():
            self.run_select()
        self.run_apply()


def main():
    from prompts import QuestionaryPrompt
    from services import ALL_SERVICES

    class DefaultComposarr(Composarr):
        prompt_service_class = QuestionaryPrompt

    output_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    DefaultComposarr(output_dir=output_dir, registry=ALL_SERVICES).run()


if __name__ == "__main__":
    main()
