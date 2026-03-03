"""qBittorrent authentication patch."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from ...base import Patch


class SetAuth(Patch[bool]):
    """Multi-step auth: temp password -> login -> change creds -> re-login.

    Must be the first patch applied. Authenticates the shared httpx.Client
    so subsequent patches can make authenticated requests.
    """

    key = "auth"
    name = "Authentication"
    description = "Admin credentials for web UI"
    type = "bool"
    default = True
    hidden = True

    def push(self) -> None:
        username = self.shared_auth["username"]
        password = self.shared_auth["password"]

        # Try logging in with desired credentials (already configured)
        if self._login(username, password):
            return

        # Get temp password from docker logs
        temp_pass = self._get_temp_password(self.infra.output_dir)
        if not temp_pass:
            raise RuntimeError("Could not find temp password in docker logs")

        if not self._login("admin", temp_pass):
            raise RuntimeError("Login failed with temp password")

        # Set new credentials
        prefs = json.dumps(
            {
                "web_ui_username": username,
                "web_ui_password": password,
            }
        )
        self.client.post("/api/v2/app/setPreferences", data={"json": prefs})

        # Re-login with new credentials
        self.client.cookies.clear()
        if not self._login(username, password):
            raise RuntimeError("Re-login with new credentials failed")

    def _login(self, username: str, password: str) -> bool:
        try:
            resp = self.client.post(
                "/api/v2/auth/login",
                data={"username": username, "password": password},
            )
            return resp.text.strip() == "Ok."
        except Exception:
            return False

    def _get_temp_password(self, output_dir: str | Path) -> str | None:
        """Parse the temporary password from qBittorrent container logs."""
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
