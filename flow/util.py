"""Shared utilities — env, YAML I/O, docker helpers, system detection."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING

import yaml
from dotenv import dotenv_values, set_key

import ui
from services.base import BaseService, Env, ServiceEntry

if TYPE_CHECKING:
    from services.base import AuthCreds


def load_env(output_dir: Path) -> dict[str, str]:
    """Parse .env file into a dict. Raises FileNotFoundError if missing."""
    env_path = output_dir / ".env"
    if not env_path.exists():
        raise FileNotFoundError(f"No .env file found in {output_dir}")
    return {k: v for k, v in dotenv_values(env_path).items() if v is not None}


def save_env(output_dir: Path, values: dict[str, str]) -> None:
    """Write key-value pairs to .env file using python-dotenv."""
    env_path = output_dir / ".env"
    if not env_path.exists():
        env_path.touch()
    for key, value in values.items():
        set_key(str(env_path), key, value, quote_mode="never")


def build_env(output_dir: Path) -> Env:
    """Build Env from .env file."""
    raw = load_env(output_dir)

    required = ["CONFIG_DIR", "DATA_DIR", "PUID", "PGID", "TZ"]
    missing = [k for k in required if k not in raw]
    if missing:
        raise ValueError(f".env is missing required keys: {', '.join(missing)}")

    config_dir = Path(raw["CONFIG_DIR"])
    if not config_dir.is_absolute():
        config_dir = output_dir / config_dir

    return Env(
        config_dir=config_dir,
        data_dir=Path(raw["DATA_DIR"]),
        output_dir=output_dir,
        puid=raw["PUID"],
        pgid=raw["PGID"],
        tz=raw["TZ"],
    )


def save_yaml(path: Path, data: dict) -> None:
    path.write_text(yaml.dump(data, default_flow_style=False, sort_keys=False))


def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text()) or {}


def ensure_running(output_dir: Path) -> bool:
    """Check if containers are running; if not, start them."""
    try:
        ps = subprocess.run(
            ["docker", "compose", "ps", "--status=running", "-q"],
            capture_output=True,
            text=True,
            cwd=str(output_dir),
        )
        if ps.stdout.strip():
            ui.print_docker_status(running=True)
            return True
    except FileNotFoundError:
        ui.print_docker_not_found()
        return False

    ui.print_docker_status(running=False)
    result = subprocess.run(
        ["docker", "compose", "up", "-d"],
        capture_output=True,
        text=True,
        cwd=str(output_dir),
    )
    if result.stdout:
        ui.print_docker_output(result.stdout)
    if result.stderr:
        ui.print_docker_error(result.stderr)
    return result.returncode == 0


def instantiate_services(
    env: Env,
    registry: list[ServiceEntry],
    names: set[str] | None = None,
    auth: AuthCreds | None = None,
) -> dict[str, BaseService]:
    """Create service instances from registry. If names given, filter to those."""
    result = {}
    for entry in registry:
        if names and entry.service.name not in names:
            continue
        svc = entry.service(env, auth=auth)
        result[entry.service.name] = svc
    return result


# ── System detection ──


TIMEZONES = [
    "UTC",
    "America/New_York",
    "America/Chicago",
    "America/Denver",
    "America/Los_Angeles",
    "America/Sao_Paulo",
    "America/Argentina/Buenos_Aires",
    "America/Mexico_City",
    "Europe/London",
    "Europe/Paris",
    "Europe/Berlin",
    "Europe/Madrid",
    "Europe/Rome",
    "Europe/Amsterdam",
    "Europe/Stockholm",
    "Europe/Lisbon",
    "Asia/Tokyo",
    "Asia/Shanghai",
    "Asia/Kolkata",
    "Asia/Singapore",
    "Australia/Sydney",
    "Australia/Melbourne",
    "Pacific/Auckland",
]


def detect_ids() -> tuple[str, str]:
    try:
        puid = subprocess.check_output(["id", "-u"], text=True).strip()
        pgid = subprocess.check_output(["id", "-g"], text=True).strip()
        return puid, pgid
    except Exception:
        return "1000", "1000"


def detect_timezone() -> str:
    try:
        link = os.readlink("/etc/localtime")
        match = re.search(r"zoneinfo/(.+)$", link)
        if match:
            return match.group(1)
    except Exception:
        pass
    return os.environ.get("TZ", "UTC")
