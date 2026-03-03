"""Shared utilities used across flow classes."""

from __future__ import annotations

import os
import re
import subprocess
from enum import Enum
from pathlib import Path

import yaml


# ── Mode detection ────────────────────────────────────────────────────


class Mode(Enum):
    COMPOSE = "compose"  # no docker-compose.yml → select services + infra + generate
    SETUP = "setup"  # docker-compose.yml exists, no settings yaml → configure + apply
    SYNC = "sync"  # both exist → diff live vs saved, push/pull


def detect_mode(output_dir: Path) -> Mode:
    has_compose = (output_dir / "docker-compose.yml").exists()
    has_settings = (output_dir / "composarr-settings.yaml").exists()
    if not has_compose:
        return Mode.COMPOSE

    if not has_settings:
        return Mode.SETUP

    return Mode.SYNC


def parse_compose_services(output_dir: Path) -> set[str]:
    """Read docker-compose.yml and return the set of service names."""
    compose_path = output_dir / "docker-compose.yml"
    data = yaml.safe_load(compose_path.read_text())
    return set(data.get("services", {}).keys())


# ── .env / infra ──────────────────────────────────────────────────────


def load_env(output_dir: Path) -> dict[str, str]:
    """Parse .env file into a dict."""
    env_path = output_dir / ".env"
    result: dict[str, str] = {}
    if not env_path.exists():
        return result
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, value = line.partition("=")
            result[key.strip()] = value.strip()
    return result


def build_infra(output_dir: Path):
    """Build Infra from .env file."""
    from services.base import Infra

    env = load_env(output_dir)
    config_dir = Path(env.get("CONFIG_DIR", "./config"))
    if not config_dir.is_absolute():
        config_dir = output_dir / config_dir
    return Infra(
        config_dir=config_dir,
        media_dir=Path(env.get("MEDIA_DIR", "/mnt/data")),
        output_dir=output_dir,
        puid=env.get("PUID", "1000"),
        pgid=env.get("PGID", "1000"),
        tz=env.get("TZ", "UTC"),
    )


# ── Docker helpers ────────────────────────────────────────────────────


def ensure_containers_running(output_dir: Path, log) -> bool:
    """Check if containers are running; if not, start them.

    Returns True if containers are running after the call.
    """
    try:
        ps = subprocess.run(
            ["docker", "compose", "ps", "--status=running", "-q"],
            capture_output=True,
            text=True,
            cwd=str(output_dir),
        )
        if ps.stdout.strip():
            log("Containers are running.")
            return True
    except FileNotFoundError:
        log("ERROR: docker compose not found.")
        return False

    log("Containers not running. Starting with docker compose up -d ...")
    result = subprocess.run(
        ["docker", "compose", "up", "-d"],
        capture_output=True,
        text=True,
        cwd=str(output_dir),
    )
    if result.stdout:
        for line in result.stdout.strip().split("\n"):
            log(f"  {line}")
    if result.stderr:
        for line in result.stderr.strip().split("\n"):
            log(f"  {line}")
    return result.returncode == 0


# ── Nested dict helpers ───────────────────────────────────────────────


def resolve_nested(d: dict, dotted_key: str) -> object | None:
    parts = dotted_key.split(".")
    current = d
    for part in parts:
        if not isinstance(current, dict):
            return None
        current = current.get(part)
        if current is None:
            return None
    return current


def set_nested(d: dict, dotted_key: str, value: object) -> None:
    parts = dotted_key.split(".")
    current = d
    for part in parts[:-1]:
        if part not in current:
            current[part] = {}
        current = current[part]
    current[parts[-1]] = value


# ── Settings YAML ─────────────────────────────────────────────────────


def load_settings_yaml(output_dir: Path) -> dict | None:
    path = output_dir / "composarr-settings.yaml"
    if path.exists():
        with open(path) as f:
            return yaml.safe_load(f) or {}
    return None


def save_settings_yaml(output_dir: Path, data: dict) -> Path:
    path = output_dir / "composarr-settings.yaml"
    with open(path, "w") as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False)
    return path


# ── System detection ──────────────────────────────────────────────────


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
    tz = os.environ.get("TZ")
    if tz:
        return tz
    return "UTC"
