"""PatchService — composarr-patches.yaml I/O and patch instantiation."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from flow.util import load_yaml, save_yaml

if TYPE_CHECKING:
    from services.base import BaseService, Env, Patch, ServiceEntry


class PatchService:
    """Owns composarr-patches.yaml I/O and patch instantiation."""

    def __init__(self, patches_file: Path):
        self.patches_file = patches_file

    def exists(self) -> bool:
        return self.patches_file.exists()

    def save(self, auth: dict, patches: dict) -> None:
        """Write composarr-patches.yaml."""
        save_yaml(self.patches_file, {"auth": auth, "patches": patches})

    def _load_config(self) -> dict:
        return load_yaml(self.patches_file)

    def load(
        self,
        env: Env,
        registry: list[ServiceEntry],
        active_services: dict[str, BaseService],
    ) -> list[Patch]:
        """Read YAML and return instantiated Patch objects ready to apply."""
        config = self._load_config()
        auth = config["auth"]
        patch_map = config["patches"]

        instances = []
        for svc_name, patch_keys in patch_map.items():
            all_for_svc = [
                p
                for entry in registry
                for p in entry.patches
                if p.target == svc_name
            ]
            for patch_cls in all_for_svc:
                if patch_cls.key in patch_keys:
                    needed = {}
                    if svc_name in active_services:
                        needed[svc_name] = active_services[svc_name]
                    for dep in patch_cls.depends_on:
                        if dep in active_services:
                            needed[dep] = active_services[dep]
                    instances.append(
                        patch_cls(services=needed, env=env, auth=auth)
                    )
        return instances
