"""PatchService — composarr-patches.yaml I/O and patch instantiation."""

from __future__ import annotations

import inspect
from pathlib import Path
from typing import TYPE_CHECKING

from flow.util import load_yaml, save_yaml
from services.base import AuthCreds

if TYPE_CHECKING:
    from services.base import BaseService, Env, Patch, ServiceEntry


def _build_patch(
    patch_cls: type[Patch],
    active_services: dict[str, BaseService],
    env: Env,
    auth: AuthCreds,
) -> Patch:
    """Instantiate a patch, auto-injecting typed service dependencies."""
    target_instance = active_services[patch_cls.target_class.name]

    # Inspect __init__ for typed service deps
    import typing

    try:
        hints = typing.get_type_hints(patch_cls.__init__)
    except NameError:
        hints = {}
    sig = inspect.signature(patch_cls.__init__)
    deps: dict[str, BaseService] = {}
    for param_name, param in sig.parameters.items():
        if param_name in ("self", "target", "env", "auth"):
            continue
        if param.kind in (param.VAR_POSITIONAL, param.VAR_KEYWORD):
            continue
        from services.base import BaseService as _BS

        annotation = hints.get(param_name, param.annotation)
        if isinstance(annotation, type) and issubclass(annotation, _BS):
            deps[param_name] = active_services[annotation.name]

    return patch_cls(target=target_instance, env=env, auth=auth, **deps)


class PatchService:
    """Owns composarr-patches.yaml I/O and patch instantiation."""

    def __init__(self, patches_file: Path):
        self.patches_file = patches_file

    def exists(self) -> bool:
        return self.patches_file.exists()

    def save(self, auth: AuthCreds, patches: dict) -> None:
        """Write composarr-patches.yaml."""
        save_yaml(self.patches_file, {"auth": auth.as_dict(), "patches": patches})

    def load_config(self) -> dict:
        return load_yaml(self.patches_file)

    def load(
        self,
        env: Env,
        registry: list[ServiceEntry],
        active_services: dict[str, BaseService],
    ) -> list[Patch]:
        """Read YAML and return instantiated Patch objects ready to apply."""
        config = self.load_config()
        auth = AuthCreds(**config["auth"])
        patch_map = config["patches"]

        instances = []
        for svc_name, patch_keys in patch_map.items():
            all_for_svc = [
                p
                for entry in registry
                for p in entry.patches
                if p.target_class.name == svc_name
            ]
            for patch_cls in all_for_svc:
                if patch_cls.key in patch_keys:
                    instances.append(
                        _build_patch(patch_cls, active_services, env, auth)
                    )
        return instances
