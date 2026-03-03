"""ComposeService — docker-compose.yml generation and parsing."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import yaml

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
        env_content = "\n".join([
            f"PUID={env.puid}",
            f"PGID={env.pgid}",
            f"TZ={env.tz}",
            f"CONFIG_DIR={env.config_dir}",
            f"MEDIA_DIR={env.media_dir}",
        ]) + "\n"
        (output_dir / ".env").write_text(env_content)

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
