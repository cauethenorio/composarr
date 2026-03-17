"""Recyclarr sync patch — run recyclarr sync via docker compose."""

from __future__ import annotations

import subprocess

from ...base import Patch
from ..service import RecyclarrService


class RunSync(Patch):
    key = "sync"
    name = "Run Sync"
    description = "Run Recyclarr sync to apply TRaSH profiles"
    target_class = RecyclarrService
    mandatory = True

    def is_applied(self) -> bool:
        # Intentional: recyclarr sync is a run-once command that should execute
        # every time the wizard runs to apply the latest TRaSH profiles.
        return False

    def apply(self) -> None:
        subprocess.run(
            ["docker", "compose", "exec", "recyclarr", "recyclarr", "sync"],
            cwd=str(self.env.output_dir),
            check=True,
            capture_output=False,
            text=True,
        )
