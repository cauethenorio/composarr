"""qBittorrent authentication patch."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from ...base import Patch
from ..service import QBittorrentService


class SetAuth(Patch):
    """Multi-step auth: temp password -> login -> change creds -> re-login."""

    key = "auth"
    name = "Authentication"
    description = "Set admin credentials for web UI"
    target_class = QBittorrentService
    mandatory = True

    def is_applied(self) -> bool:
        username = self.auth.get("username", "admin")
        password = self.auth.get("password", "")
        return self._login(username, password)

    def apply(self) -> None:
        username = self.auth["username"]
        password = self.auth["password"]

        if self._login(username, password):
            return

        # Get temp password from docker logs
        temp_pass = self._get_temp_password(self.env.output_dir)
        if not temp_pass:
            raise RuntimeError("Could not find temp password in docker logs")

        if not self._login("admin", temp_pass):
            raise RuntimeError("Login failed with temp password")

        # Set new credentials
        prefs = json.dumps({
            "web_ui_username": username,
            "web_ui_password": password,
        })
        self.target.client.post("/api/v2/app/setPreferences", data={"json": prefs})

        # Re-login with new credentials
        self.target.client.cookies.clear()
        if not self._login(username, password):
            raise RuntimeError("Re-login with new credentials failed")

    def _login(self, username: str, password: str) -> bool:
        try:
            resp = self.target.client.post(
                "/api/v2/auth/login",
                data={"username": username, "password": password},
            )
            return resp.text.strip() == "Ok."
        except Exception:
            return False

    def _get_temp_password(self, output_dir: str | Path) -> str | None:
        result = subprocess.run(
            ["docker", "compose", "logs", "qbittorrent"],
            capture_output=True, text=True, cwd=str(output_dir),
        )
        match = re.search(
            r"temporary password is provided for this session: (\S+)",
            result.stdout,
        )
        return match.group(1) if match else None
