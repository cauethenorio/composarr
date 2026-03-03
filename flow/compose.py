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

        # Write .env
        save_env(output_dir, {
            "PUID": env.puid,
            "PGID": env.pgid,
            "TZ": env.tz,
            "CONFIG_DIR": str(env.config_dir),
            "MEDIA_DIR": str(env.media_dir),
        })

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

    def parse_services(self) -> set[str]:
        """Read docker-compose.yml and return service names."""
        data = yaml.safe_load(self.compose_file.read_text())
        return set(data.get("services", {}).keys())
