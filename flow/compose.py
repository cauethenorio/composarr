"""ComposeService — docker-compose.yml generation and parsing."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import yaml

from flow.util import save_env

if TYPE_CHECKING:
    from services.base import BaseService, Env


class ComposeService:
    """Owns docker-compose.yml generation and parsing."""

    def __init__(self, compose_file: Path):
        self.compose_file = compose_file

    def exists(self) -> bool:
        return self.compose_file.exists()

    def generate(self, services: list[type[BaseService]], env: Env) -> None:
        """Generate docker-compose.yml + .env in the same directory."""
        output_dir = self.compose_file.parent
        config_dir = env.config_dir
        data_dir = env.data_dir

        [normalized_config_dir, normalized_data_dir] = [
            f"./{provided_path.relative_to(output_dir)}"
            if provided_path.is_relative_to(output_dir)
            else provided_path.resolve()
            for provided_path in [config_dir, data_dir]
        ]

        # Write .env
        save_env(
            output_dir,
            {
                "PUID": env.puid,
                "PGID": env.pgid,
                "TZ": env.tz,
                "CONFIG_DIR": normalized_config_dir,
                "DATA_DIR": normalized_data_dir,
            },
        )

        # Write docker-compose.yml
        header = """\
name: composarr

x-common: &common
  environment: &common-env
    PUID: ${PUID}
    PGID: ${PGID}
    TZ: ${TZ}
  restart: unless-stopped

services:"""
        blocks = [svc.compose_block() for svc in services]
        compose_content = header + "\n" + "\n\n".join(blocks) + "\n"
        self.compose_file.write_text(compose_content)

    def ensure_dirs(self, services: list[type[BaseService]], env: Env) -> None:
        """Create host directories for config and data."""
        for svc in services:
            (env.config_dir / svc.name).mkdir(parents=True, exist_ok=True)
            for d in svc.host_dirs:
                (env.data_dir / d).mkdir(parents=True, exist_ok=True)

    def parse_services(self) -> set[str]:
        """Read docker-compose.yml and return service names."""
        data = yaml.safe_load(self.compose_file.read_text())
        return set(data.get("services", {}).keys())
