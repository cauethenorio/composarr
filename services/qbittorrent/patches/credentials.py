"""qBittorrent authentication patch."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from ...base import Patch
from ..service import QBittorrentService


class SetCredentials(Patch):
    """Multi-step auth: temp password -> login -> change creds -> re-login."""

    key = "auth"
    name = "Authentication"
    description = "Set admin credentials for web UI"
    target_class = QBittorrentService
    mandatory = True

    target: QBittorrentService

    def is_applied(self) -> bool:
        username = self.auth.get("username", "admin")
        password = self.auth.get("password", "")
        return self.target.client.login(username, password)

    def apply(self) -> None:
        username = self.auth["username"]
        password = self.auth["password"]

        if self.target.client.login(username, password):
            return

        # Get temp password from docker logs
        temp_pass = self._get_temp_password(self.env.output_dir)
        if not temp_pass:
            raise RuntimeError("Could not find temp password in docker logs")

        if not self.target.client.login("admin", temp_pass):
            raise RuntimeError("Login failed with temp password")

        # Set new credentials
        self.target.client.set_preferences(
            {
                "web_ui_username": username,
                "web_ui_password": password,
            }
        )

        # Re-login with new credentials
        self.target.client.cookies.clear()
        if not self.target.client.login(username, password):
            raise RuntimeError("Re-login with new credentials failed")

    def _get_temp_password(self, output_dir: str | Path) -> str | None:
        result = subprocess.run(
            ["docker", "compose", "logs", "qbittorrent"],
            capture_output=True,
            text=True,
            cwd=str(output_dir),
        )
        match = re.search(
            r"temporary password is provided for this session: (\S+)",
            result.stdout,
        )
        return match.group(1) if match else None
