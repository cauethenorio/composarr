# Composarr Simplification Rewrite — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Rewrite composarr from scratch as a CLI-only tool with simplified flow: Compose → Patch Selection → Patch Application. No Sync mode, no Textual TUI, no patch customization.

**Architecture:** `Composarr` orchestrator class with three phase methods (`run_compose`, `run_select`, `run_apply`). Pluggable services via class attributes (`compose_service_class`, `patch_service_class`, `prompt_service_class`). Patches are autonomous with `target` field + `is_applied()`/`apply()` API.

**Tech Stack:** Python 3.12+, httpx, pyyaml, questionary

**Design doc:** `docs/plans/2026-03-03-simplification-rewrite-design.md`

**Reference code:** `_backup2/` (moved there in Task 1)

---

### Task 1: Move existing code to _backup2

**Files:**
- Move: `flow/`, `services/`, `tests/`, `ui/`, `composarr.py`, `composarr-cli.py`, `FLOW.md` → `_backup2/`

**Step 1: Move files**

```bash
mkdir -p _backup2
mv flow services tests ui composarr.py composarr-cli.py FLOW.md _backup2/
```

**Step 2: Update pyproject.toml**

Remove `textual` from dependencies since we're CLI-only now:

```toml
[project]
name = "composarr"
version = "0.1.0"
description = "Wizard for setting up a media server stack"
requires-python = ">=3.12"
dependencies = [
    "httpx>=0.27",
    "pyyaml>=6.0",
    "questionary>=2.1.1",
]

[tool.uv]
dev-dependencies = [
    "ruff",
    "pytest>=8.0",
]
```

**Step 3: Commit**

```bash
git add -A && git commit -m "chore: move existing code to _backup2, drop textual dep"
```

---

### Task 2: Core base classes — Env, Patch ABC, BaseService, BaseArrService

**Files:**
- Create: `services/__init__.py` (empty for now)
- Create: `services/base.py`

**Step 1: Write tests for Env dataclass**

Create `tests/test_base.py`:

```python
from dataclasses import FrozenInstanceError
from pathlib import Path

from services.base import Env


def test_env_fields():
    env = Env(
        config_dir=Path("/config"),
        media_dir=Path("/data"),
        output_dir=Path("/out"),
        puid="1000",
        pgid="1000",
        tz="UTC",
    )
    assert env.config_dir == Path("/config")
    assert env.media_dir == Path("/data")
    assert env.output_dir == Path("/out")
    assert env.puid == "1000"
    assert env.tz == "UTC"
```

**Step 2: Run test to verify it fails**

```bash
uv run pytest tests/test_base.py -v
```

Expected: FAIL (ImportError)

**Step 3: Write services/base.py with Env, Patch, BaseService, BaseArrService**

```python
"""Base classes for services and patches."""

from __future__ import annotations

import time
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import httpx


@dataclass
class Env:
    """Environment/infrastructure settings resolved from .env."""
    config_dir: Path
    media_dir: Path
    output_dir: Path
    puid: str
    pgid: str
    tz: str


class Patch(ABC):
    """A single idempotent configuration action on a service.

    Subclasses set class attributes and implement is_applied/apply.
    """

    key: str                        # "auth", "download_client"
    name: str                       # "Download Client"
    description: str = ""           # Shown in patch selection
    target: str                     # "sonarr" — service this configures
    depends_on: set[str] = set()    # Additional services needed
    mandatory: bool = False         # Always applied, shown but not togglable

    def __init__(
        self,
        services: dict[str, BaseService],
        env: Env,
        auth: dict[str, str],
    ):
        self.services = services
        self.env = env
        self.auth = auth

    @property
    def client(self) -> httpx.Client:
        """Convenience: target service's HTTP client."""
        return self.services[self.target].client

    @abstractmethod
    def is_applied(self) -> bool:
        """Check if this patch is already applied."""
        ...

    @abstractmethod
    def apply(self) -> None:
        """Apply this patch. Should be idempotent."""
        ...


class ComposarrPrompt(ABC):
    """Abstract prompt interface. Subclass to swap UI framework."""

    @abstractmethod
    def select_services(self, registry: list[dict]) -> list[type[BaseService]]:
        ...

    @abstractmethod
    def collect_env(self) -> Env:
        ...

    @abstractmethod
    def collect_auth(self) -> dict[str, str]:
        ...

    @abstractmethod
    def select_patches(
        self, service_names: set[str], registry: list[dict]
    ) -> dict[str, list[str]]:
        ...


class BaseService(ABC):
    """Base class for all services in the media stack."""

    name: str
    display_name: str
    description: str
    image: str
    port: int
    url: str = ""
    depends_on: list[str] = []
    needs_media: bool = True
    api_version: str = "v3"

    def __init__(self, env: Env):
        self.env = env
        self._client: httpx.Client | None = None

    @property
    def base_url(self) -> str:
        return f"http://localhost:{self.port}"

    @property
    def client(self) -> httpx.Client:
        if self._client is None:
            self._client = self.create_client()
        return self._client

    @abstractmethod
    def create_client(self) -> httpx.Client:
        ...

    def authenticate(self, client: httpx.Client, auth: dict[str, str]) -> bool:
        return True

    def is_ready(self) -> bool:
        try:
            resp = httpx.head(self.base_url, timeout=3)
            return resp.status_code < 500
        except Exception:
            return False

    def wait_until_ready(self, timeout: int = 60) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.is_ready():
                return True
            time.sleep(2)
        return False

    @classmethod
    def compose_block(cls, host_port: int | None = None) -> str:
        port = host_port or cls.port
        lines = [
            f"  # {cls.display_name} — {cls.description}",
            f"  # {cls.url}",
            f"  {cls.name}:",
            "    <<: *common",
            f"    image: {cls.image}",
            "    volumes:",
            f"      - ${{CONFIG_DIR}}/{cls.name}:/config",
        ]
        if cls.needs_media:
            lines.append("      - ${MEDIA_DIR}:/data")
        lines.append(f"    ports:")
        lines.append(f"      - {port}:{cls.port}")
        return "\n".join(lines)


class BaseArrService(BaseService):
    """Base for *arr services that use API key auth from config.xml."""

    def create_client(self) -> httpx.Client:
        api_key = self.read_api_key()
        headers = {"X-Api-Key": api_key} if api_key else {}
        return httpx.Client(base_url=self.base_url, headers=headers)

    def read_api_key(self) -> str | None:
        config_path = self.env.config_dir / self.name / "config.xml"
        for _ in range(10):
            if config_path.exists():
                try:
                    tree = ET.parse(config_path)
                    key_el = tree.find("ApiKey")
                    if key_el is not None and key_el.text:
                        return key_el.text
                except ET.ParseError:
                    pass
            time.sleep(2)
        return None
```

Create empty `services/__init__.py`:

```python
"""Service registry."""
```

**Step 4: Run test to verify it passes**

```bash
uv run pytest tests/test_base.py -v
```

**Step 5: Commit**

```bash
git add services/ tests/test_base.py && git commit -m "feat: add core base classes (Env, Patch, BaseService)"
```

---

### Task 3: Utility functions — build_env, YAML I/O, docker helpers

**Files:**
- Create: `flow/__init__.py` (empty)
- Create: `flow/util.py`

**Step 1: Write tests**

Create `tests/test_util.py`:

```python
from pathlib import Path

from flow.util import load_env, build_env, save_yaml, load_yaml, TIMEZONES


def test_load_env(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("PUID=1000\nPGID=1000\nTZ=UTC\nCONFIG_DIR=./config\nMEDIA_DIR=/mnt/data\n")
    result = load_env(tmp_path)
    assert result["PUID"] == "1000"
    assert result["MEDIA_DIR"] == "/mnt/data"


def test_load_env_skips_comments(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("# comment\nKEY=val\n\n")
    result = load_env(tmp_path)
    assert result == {"KEY": "val"}


def test_build_env(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("PUID=1000\nPGID=1000\nTZ=UTC\nCONFIG_DIR=./config\nMEDIA_DIR=/mnt/data\n")
    env = build_env(tmp_path)
    assert env.puid == "1000"
    assert env.config_dir == tmp_path / "config"
    assert env.media_dir == Path("/mnt/data")


def test_save_and_load_yaml(tmp_path):
    data = {"auth": {"username": "admin"}, "patches": {"sonarr": ["auth"]}}
    path = tmp_path / "test.yaml"
    save_yaml(path, data)
    loaded = load_yaml(path)
    assert loaded == data


def test_timezones_not_empty():
    assert len(TIMEZONES) > 10
    assert "UTC" in TIMEZONES
```

**Step 2: Run to verify failure**

```bash
uv run pytest tests/test_util.py -v
```

**Step 3: Write flow/util.py**

```python
"""Shared utilities — env, YAML I/O, docker helpers, system detection."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import yaml

from services.base import Env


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


def build_env(output_dir: Path) -> Env:
    """Build Env from .env file."""
    raw = load_env(output_dir)
    config_dir = Path(raw.get("CONFIG_DIR", "./config"))
    if not config_dir.is_absolute():
        config_dir = output_dir / config_dir
    return Env(
        config_dir=config_dir,
        media_dir=Path(raw.get("MEDIA_DIR", "/mnt/data")),
        output_dir=output_dir,
        puid=raw.get("PUID", "1000"),
        pgid=raw.get("PGID", "1000"),
        tz=raw.get("TZ", "UTC"),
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
            capture_output=True, text=True, cwd=str(output_dir),
        )
        if ps.stdout.strip():
            print("Containers are running.")
            return True
    except FileNotFoundError:
        print("ERROR: docker compose not found.")
        return False

    print("Containers not running. Starting with docker compose up -d ...")
    result = subprocess.run(
        ["docker", "compose", "up", "-d"],
        capture_output=True, text=True, cwd=str(output_dir),
    )
    if result.stdout:
        print(result.stdout.strip())
    if result.stderr:
        print(result.stderr.strip())
    return result.returncode == 0


def instantiate_services(
    env: Env, registry: list[dict], names: set[str] | None = None,
) -> dict[str, object]:
    """Create service instances from registry. If names given, filter to those."""
    result = {}
    for entry in registry:
        svc_cls = entry["service"]
        if names and svc_cls.name not in names:
            continue
        svc = svc_cls(env)
        result[svc_cls.name] = svc
    return result


# ── System detection ──


TIMEZONES = [
    "UTC",
    "America/New_York", "America/Chicago", "America/Denver",
    "America/Los_Angeles", "America/Sao_Paulo",
    "America/Argentina/Buenos_Aires", "America/Mexico_City",
    "Europe/London", "Europe/Paris", "Europe/Berlin", "Europe/Madrid",
    "Europe/Rome", "Europe/Amsterdam", "Europe/Stockholm", "Europe/Lisbon",
    "Asia/Tokyo", "Asia/Shanghai", "Asia/Kolkata", "Asia/Singapore",
    "Australia/Sydney", "Australia/Melbourne", "Pacific/Auckland",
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
```

Create empty `flow/__init__.py`.

**Step 4: Run tests**

```bash
uv run pytest tests/test_util.py -v
```

**Step 5: Commit**

```bash
git add flow/ tests/test_util.py && git commit -m "feat: add flow utilities (env, YAML I/O, docker helpers)"
```

---

### Task 4: ComposeService class

**Files:**
- Create: `flow/compose.py`

**Step 1: Write tests**

Create `tests/test_compose_service.py`:

```python
from pathlib import Path

import yaml

from flow.compose import ComposeService
from services.base import BaseArrService, BaseService, Env


class FakeService(BaseService):
    name = "fake"
    display_name = "Fake"
    description = "A fake service"
    image = "fake:latest"
    port = 9999
    url = "https://fake.example"
    needs_media = True

    def create_client(self):
        raise NotImplementedError


class FakeNoMedia(BaseService):
    name = "fakeno"
    display_name = "FakeNoMedia"
    description = "No media"
    image = "fakeno:latest"
    port = 8888
    url = "https://fakeno.example"
    needs_media = False

    def create_client(self):
        raise NotImplementedError


def _make_env(tmp_path):
    return Env(
        config_dir=tmp_path / "config",
        media_dir=Path("/mnt/data"),
        output_dir=tmp_path,
        puid="1000", pgid="1000", tz="UTC",
    )


def test_generate_creates_files(tmp_path):
    cs = ComposeService(tmp_path / "docker-compose.yml")
    env = _make_env(tmp_path)
    cs.generate([FakeService, FakeNoMedia], env)

    assert cs.exists()
    assert (tmp_path / ".env").exists()

    # Check .env content
    env_text = (tmp_path / ".env").read_text()
    assert "PUID=1000" in env_text
    assert "MEDIA_DIR=/mnt/data" in env_text

    # Check compose content
    data = yaml.safe_load(cs.compose_file.read_text())
    assert "fake" in data["services"]
    assert "fakeno" in data["services"]


def test_parse_services(tmp_path):
    cs = ComposeService(tmp_path / "docker-compose.yml")
    env = _make_env(tmp_path)
    cs.generate([FakeService], env)

    names = cs.parse_services()
    assert names == {"fake"}


def test_exists_false(tmp_path):
    cs = ComposeService(tmp_path / "docker-compose.yml")
    assert not cs.exists()
```

**Step 2: Run to verify failure**

```bash
uv run pytest tests/test_compose_service.py -v
```

**Step 3: Write flow/compose.py**

```python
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
```

**Step 4: Run tests**

```bash
uv run pytest tests/test_compose_service.py -v
```

**Step 5: Commit**

```bash
git add flow/compose.py tests/test_compose_service.py && git commit -m "feat: add ComposeService class"
```

---

### Task 5: PatchService class

**Files:**
- Create: `flow/patches.py`

**Step 1: Write tests**

Create `tests/test_patch_service.py`:

```python
from pathlib import Path

from flow.patches import PatchService
from services.base import BaseService, Env, Patch


class FakeService(BaseService):
    name = "fake"
    display_name = "Fake"
    description = "A fake service"
    image = "fake:latest"
    port = 9999
    url = ""

    def create_client(self):
        return None


class FakePatch(Patch):
    key = "fake_patch"
    name = "Fake Patch"
    description = "A fake patch"
    target = "fake"
    mandatory = False

    def is_applied(self):
        return False

    def apply(self):
        pass


class FakeMandatory(Patch):
    key = "fake_mandatory"
    name = "Fake Mandatory"
    description = "Mandatory"
    target = "fake"
    mandatory = True

    def is_applied(self):
        return False

    def apply(self):
        pass


FAKE_REGISTRY = [
    {
        "service": FakeService,
        "group": "core",
        "patches": [FakeMandatory, FakePatch],
    }
]


def _make_env(tmp_path):
    return Env(
        config_dir=tmp_path / "config",
        media_dir=Path("/data"),
        output_dir=tmp_path,
        puid="1000", pgid="1000", tz="UTC",
    )


def test_save_and_exists(tmp_path):
    ps = PatchService(tmp_path / "composarr-patches.yaml")
    assert not ps.exists()
    ps.save({"username": "admin", "password": "pass"}, {"fake": ["fake_mandatory", "fake_patch"]})
    assert ps.exists()


def test_load_returns_patch_instances(tmp_path):
    ps = PatchService(tmp_path / "composarr-patches.yaml")
    ps.save(
        {"username": "admin", "password": "pass"},
        {"fake": ["fake_mandatory", "fake_patch"]},
    )
    env = _make_env(tmp_path)
    active = {"fake": FakeService(env)}
    patches = ps.load(env, FAKE_REGISTRY, active)
    assert len(patches) == 2
    keys = [p.key for p in patches]
    assert "fake_mandatory" in keys
    assert "fake_patch" in keys


def test_load_skips_unknown_keys(tmp_path):
    ps = PatchService(tmp_path / "composarr-patches.yaml")
    ps.save({"username": "admin", "password": "pass"}, {"fake": ["nonexistent"]})
    env = _make_env(tmp_path)
    active = {"fake": FakeService(env)}
    patches = ps.load(env, FAKE_REGISTRY, active)
    assert len(patches) == 0
```

**Step 2: Run to verify failure**

```bash
uv run pytest tests/test_patch_service.py -v
```

**Step 3: Write flow/patches.py**

```python
"""PatchService — composarr-patches.yaml I/O and patch instantiation."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from flow.util import load_yaml, save_yaml

if TYPE_CHECKING:
    from services.base import BaseService, Env, Patch


class PatchService:
    """Owns composarr-patches.yaml I/O and patch instantiation."""

    def __init__(self, patches_file: Path):
        self.patches_file = patches_file

    def exists(self) -> bool:
        return self.patches_file.exists()

    def save(self, auth: dict, patches: dict) -> None:
        """Write composarr-patches.yaml."""
        save_yaml(self.patches_file, {"auth": auth, "patches": patches})

    def load(
        self,
        env: Env,
        registry: list[dict],
        active_services: dict[str, BaseService],
    ) -> list[Patch]:
        """Read YAML and return instantiated Patch objects ready to apply."""
        config = load_yaml(self.patches_file)
        auth = config["auth"]
        patch_map = config["patches"]

        instances = []
        for svc_name, patch_keys in patch_map.items():
            all_for_svc = [
                p
                for entry in registry
                for p in entry["patches"]
                if p.target == svc_name
            ]
            for patch_cls in all_for_svc:
                if patch_cls.key in patch_keys:
                    needed = {}
                    if svc_name in active_services:
                        needed[svc_name] = active_services[svc_name]
                    for dep in patch_cls.depends_on:
                        if dep in active_services:
                            needed[dep] = active_services[dep]
                    instances.append(
                        patch_cls(services=needed, env=env, auth=auth)
                    )
        return instances
```

**Step 4: Run tests**

```bash
uv run pytest tests/test_patch_service.py -v
```

**Step 5: Commit**

```bash
git add flow/patches.py tests/test_patch_service.py && git commit -m "feat: add PatchService class"
```

---

### Task 6: QuestionaryPrompt

**Files:**
- Create: `prompts.py`

**Step 1: Write prompts.py**

This is UI code that calls questionary directly — hard to unit test. Write the implementation referencing `_backup2/ui/cli.py` for patterns.

```python
"""QuestionaryPrompt — default CLI prompt implementation using questionary."""

from __future__ import annotations

from pathlib import Path

import questionary

from flow.util import TIMEZONES, detect_ids, detect_timezone
from services.base import BaseService, ComposarrPrompt, Env


class QuestionaryPrompt(ComposarrPrompt):
    """All questionary UI code lives here."""

    def select_services(self, registry: list[dict]) -> list[type[BaseService]]:
        choices = []
        for entry in registry:
            svc = entry["service"]
            required = entry.get("required", False)
            choices.append(
                questionary.Choice(
                    title=f"{svc.display_name} — {svc.description}",
                    value=svc,
                    checked=True,
                    disabled="(required)" if required else None,
                )
            )

        selected = questionary.checkbox(
            "Select services for your media stack:",
            choices=choices,
        ).ask()

        if selected is None:
            raise SystemExit("Aborted.")

        # Always include required services
        required_svcs = [
            entry["service"]
            for entry in registry
            if entry.get("required", False)
        ]
        result = list(set(selected + required_svcs))
        return result

    def collect_env(self) -> Env:
        puid, pgid = detect_ids()
        tz = detect_timezone()

        media_dir = questionary.text(
            "Media directory (host path to your media library):",
            default="/mnt/data",
        ).ask()
        config_dir = questionary.text(
            "Config directory (host path for service configs):",
            default="./config",
        ).ask()
        puid = questionary.text("PUID (user ID for file permissions):", default=puid).ask()
        pgid = questionary.text("PGID (group ID for file permissions):", default=pgid).ask()
        tz = questionary.select("Timezone:", choices=TIMEZONES, default=tz).ask()

        if any(v is None for v in [media_dir, config_dir, puid, pgid, tz]):
            raise SystemExit("Aborted.")

        return Env(
            config_dir=Path(config_dir),
            media_dir=Path(media_dir),
            output_dir=Path("."),  # placeholder, overridden by Composarr
            puid=puid,
            pgid=pgid,
            tz=tz,
        )

    def collect_auth(self) -> dict[str, str]:
        username = questionary.text(
            "Admin username (shared across all services):",
            default="admin",
        ).ask()
        password = questionary.password(
            "Admin password (shared across all services):",
        ).ask()

        if username is None or password is None:
            raise SystemExit("Aborted.")

        return {"username": username, "password": password}

    def select_patches(
        self, service_names: set[str], registry: list[dict]
    ) -> dict[str, list[str]]:
        selections: dict[str, list[str]] = {}

        for entry in registry:
            svc = entry["service"]
            if svc.name not in service_names:
                continue

            patches = entry.get("patches", [])
            if not patches:
                selections[svc.name] = []
                continue

            choices = []
            for patch_cls in patches:
                # Skip patches whose dependencies aren't met
                if patch_cls.depends_on and not patch_cls.depends_on.issubset(
                    service_names
                ):
                    continue
                choices.append(
                    questionary.Choice(
                        title=f"{patch_cls.name} — {patch_cls.description}",
                        value=patch_cls.key,
                        checked=True,
                        disabled="(required)" if patch_cls.mandatory else None,
                    )
                )

            if not choices:
                selections[svc.name] = []
                continue

            selected = questionary.checkbox(
                f"Select patches for {svc.display_name}:",
                choices=choices,
            ).ask()

            if selected is None:
                raise SystemExit("Aborted.")

            # Always include mandatory patches
            mandatory_keys = [
                p.key for p in patches if p.mandatory
                and (not p.depends_on or p.depends_on.issubset(service_names))
            ]
            result = list(set(selected + mandatory_keys))
            selections[svc.name] = result

        return selections
```

**Step 2: Commit**

```bash
git add prompts.py && git commit -m "feat: add QuestionaryPrompt implementation"
```

---

### Task 7: Composarr orchestrator class

**Files:**
- Create: `composarr.py`

**Step 1: Write tests**

Create `tests/test_composarr.py`:

```python
from pathlib import Path

import yaml

from composarr import Composarr
from services.base import BaseService, ComposarrPrompt, Env, Patch


# ── Fakes ──

class FakeService(BaseService):
    name = "fake"
    display_name = "Fake"
    description = "Fake"
    image = "fake:latest"
    port = 9999
    url = ""

    def create_client(self):
        return None


class FakePatch(Patch):
    key = "fake_patch"
    name = "Fake"
    target = "fake"
    mandatory = True
    _applied = False

    def is_applied(self):
        return self.__class__._applied

    def apply(self):
        self.__class__._applied = True


FAKE_REGISTRY = [
    {"service": FakeService, "group": "core", "required": True, "patches": [FakePatch]},
]


class FakePrompt(ComposarrPrompt):
    def select_services(self, registry):
        return [entry["service"] for entry in registry]

    def collect_env(self):
        return Env(
            config_dir=Path("./config"), media_dir=Path("/data"),
            output_dir=Path("."), puid="1000", pgid="1000", tz="UTC",
        )

    def collect_auth(self):
        return {"username": "admin", "password": "test"}

    def select_patches(self, service_names, registry):
        result = {}
        for entry in registry:
            svc = entry["service"]
            if svc.name in service_names:
                result[svc.name] = [p.key for p in entry["patches"]]
        return result


# ── Tests ──

def test_run_compose_creates_files(tmp_path):
    class TestComposarr(Composarr):
        prompt_service_class = FakePrompt

    c = TestComposarr(output_dir=tmp_path, registry=FAKE_REGISTRY)
    c.run_compose()

    assert c.composer.exists()
    assert (tmp_path / ".env").exists()


def test_run_select_creates_patches_yaml(tmp_path):
    class TestComposarr(Composarr):
        prompt_service_class = FakePrompt

    c = TestComposarr(output_dir=tmp_path, registry=FAKE_REGISTRY)
    # Need compose file first so parse_services works
    c.run_compose()
    c.run_select()

    assert c.patcher.exists()
    data = yaml.safe_load((tmp_path / "composarr-patches.yaml").read_text())
    assert "auth" in data
    assert "fake" in data["patches"]


def test_run_gates_on_file_existence(tmp_path):
    """run() should call run_compose when no compose file, run_select when no patches file."""

    class TestComposarr(Composarr):
        prompt_service_class = FakePrompt

    calls = []
    c = TestComposarr(output_dir=tmp_path, registry=FAKE_REGISTRY)

    orig_compose = c.run_compose
    orig_select = c.run_select
    orig_apply = c.run_apply

    def mock_compose():
        calls.append("compose")
        orig_compose()

    def mock_select():
        calls.append("select")
        orig_select()

    def mock_apply():
        calls.append("apply")
        # skip actual apply (needs running services)

    c.run_compose = mock_compose
    c.run_select = mock_select
    c.run_apply = mock_apply

    c.run()
    assert calls == ["compose", "select", "apply"]
```

**Step 2: Run to verify failure**

```bash
uv run pytest tests/test_composarr.py -v
```

**Step 3: Write composarr.py**

```python
"""Composarr — media stack setup wizard."""

from __future__ import annotations

import sys
from pathlib import Path

from flow.compose import ComposeService
from flow.patches import PatchService
from flow.util import build_env, ensure_running, instantiate_services
from prompts import QuestionaryPrompt
from services.base import ComposarrPrompt


class Composarr:
    """Orchestrates the three-phase setup flow.

    Customize by subclassing and overriding class attributes:
        compose_service_class, patch_service_class, prompt_service_class
    """

    compose_service_class = ComposeService
    patch_service_class = PatchService
    prompt_service_class = QuestionaryPrompt

    def __init__(self, output_dir: Path, registry: list[dict]):
        self.output_dir = output_dir
        self.registry = registry
        self.prompter = self.prompt_service_class()
        self.composer = self.compose_service_class(output_dir / "docker-compose.yml")
        self.patcher = self.patch_service_class(output_dir / "composarr-patches.yaml")

    def run_compose(self):
        """Phase 1: Select services and generate docker-compose."""
        services = self.prompter.select_services(self.registry)
        env = self.prompter.collect_env()
        # Override output_dir in env to match our output_dir
        env = Env(
            config_dir=env.config_dir,
            media_dir=env.media_dir,
            output_dir=self.output_dir,
            puid=env.puid,
            pgid=env.pgid,
            tz=env.tz,
        )
        self.composer.generate(services, env)

    def run_select(self):
        """Phase 2: Collect auth and patch selections."""
        service_names = self.composer.parse_services()
        auth = self.prompter.collect_auth()
        selections = self.prompter.select_patches(service_names, self.registry)
        self.patcher.save(auth, selections)

    def run_apply(self):
        """Phase 3: Apply patches to running services."""
        env = build_env(self.output_dir)
        ensure_running(self.output_dir)

        # Determine which services are mentioned in patches
        config = self.patcher._load_config()
        patch_map = config["patches"]

        # Also collect all depends_on services
        all_needed = set(patch_map.keys())
        for entry in self.registry:
            for patch_cls in entry.get("patches", []):
                if patch_cls.target in patch_map:
                    all_needed.update(patch_cls.depends_on)

        active_services = instantiate_services(env, self.registry, all_needed)

        # Authenticate all services
        auth = config["auth"]
        for svc in active_services.values():
            client = svc.client
            svc.authenticate(client, auth)

        # Wait for services to be ready
        for svc in active_services.values():
            if svc.port > 0:
                print(f"Waiting for {svc.display_name}...")
                if svc.wait_until_ready(timeout=60):
                    print(f"  {svc.display_name} is ready")
                else:
                    print(f"  WARNING: {svc.display_name} not responding")

        # Load and apply patches
        patches = self.patcher.load(env, self.registry, active_services)
        for patch in patches:
            try:
                if not patch.is_applied():
                    patch.apply()
                    print(f"  [{patch.target}] {patch.name}: applied")
                else:
                    print(f"  [{patch.target}] {patch.name}: already applied")
            except Exception as e:
                print(f"  [{patch.target}] {patch.name}: ERROR — {e}")

    def run(self):
        """Main flow: compose → select → apply."""
        if not self.composer.exists():
            self.run_compose()
        if not self.patcher.exists():
            self.run_select()
        self.run_apply()


# Need this import here for run_compose
from services.base import Env


def main():
    from services import ALL_SERVICES

    output_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    Composarr(output_dir=output_dir, registry=ALL_SERVICES).run()


if __name__ == "__main__":
    main()
```

Note: `PatchService` needs a `_load_config` helper (just `load_yaml` on the file). Add this method to `PatchService`:

```python
def _load_config(self) -> dict:
    return load_yaml(self.patches_file)
```

**Step 4: Run tests**

```bash
uv run pytest tests/test_composarr.py -v
```

**Step 5: Commit**

```bash
git add composarr.py tests/test_composarr.py flow/patches.py && git commit -m "feat: add Composarr orchestrator class"
```

---

### Task 8: qBittorrent service + patches

**Files:**
- Create: `services/qbittorrent/__init__.py`, `services/qbittorrent/service.py`
- Create: `services/qbittorrent/patches/__init__.py`, `services/qbittorrent/patches/auth.py`, `services/qbittorrent/patches/_prefs.py`, `services/qbittorrent/patches/save_path.py`, `services/qbittorrent/patches/temp_path.py`, `services/qbittorrent/patches/categories.py`, `services/qbittorrent/patches/download_prefs.py`, `services/qbittorrent/patches/connection_prefs.py`, `services/qbittorrent/patches/bittorrent_prefs.py`, `services/qbittorrent/patches/speed_prefs.py`

Port from `_backup2/services/qbittorrent/` adapting to the new Patch API (`is_applied`/`apply` instead of `current`/`push`, values from `self.env`/`self.auth` instead of `self.desired`/`self._saved_config`).

Key adaptations:
- `SetAuth`: `is_applied()` = try login with `self.auth` creds, return True if success. `apply()` = get temp password from docker logs, login, change creds, re-login.
- `_QbtPrefsPatch` → base that applies a `_prefs` dict. `is_applied()` = check if all prefs match. `apply()` = POST setPreferences.
- `QbtPrefPatch[T]` → base for single-pref patches. `is_applied()` = check `_remote_key` value. `apply()` = POST setPreferences.
- `SetSavePath`: `is_applied()` = prefs["save_path"] == default. `apply()` = set it.
- `SetCategories`: `is_applied()` = all expected categories exist. `apply()` = create missing ones. Categories derived from `self.env` context rather than YAML config.

Each patch must set `target = "qbittorrent"`.

**Step 1: Write service and all patches**

Reference: `_backup2/services/qbittorrent/service.py` and `_backup2/services/qbittorrent/patches/`

**Step 2: Run full test suite**

```bash
uv run pytest -v
```

**Step 3: Commit**

```bash
git add services/qbittorrent/ && git commit -m "feat: add qBittorrent service + patches"
```

---

### Task 9: Sonarr service + patches

**Files:**
- Create: `services/sonarr/__init__.py`, `services/sonarr/service.py`
- Create: `services/sonarr/patches/__init__.py` and all patch files

Port from `_backup2/services/sonarr/`. Key adaptations:
- `SetAuth(BaseSetAuth)` → `is_applied()` checks authenticationMethod != "none". `apply()` sets forms auth with `self.auth` creds.
- `SetRootFolders` → `is_applied()` = default paths exist. `apply()` = POST missing.
- `SetDownloadClient` → `is_applied()` = QBittorrent client exists. `apply()` = POST with `self.auth` creds.
- `SetNaming` → `is_applied()` = check renameEpisodes True. `apply()` = PUT config.
- `SetQualityDefs` → `is_applied()` = True (always re-apply, safe). `apply()` = PUT defs.
- `SetMediaManagement` → `is_applied()` = check copyUsingHardlinks. `apply()` = PUT config.
- `SetJellyfinNotification` → `is_applied()` = MediaBrowser notif exists. `apply()` = create API key + POST.

Each patch: `target = "sonarr"`.

**Step 1: Write service and patches**

Reference: `_backup2/services/sonarr/`

**Step 2: Run tests**

```bash
uv run pytest -v
```

**Step 3: Commit**

```bash
git add services/sonarr/ && git commit -m "feat: add Sonarr service + patches"
```

---

### Task 10: Radarr service + patches

**Files:**
- Create: `services/radarr/__init__.py`, `services/radarr/service.py`
- Create: `services/radarr/patches/` with same structure as Sonarr

Port from `_backup2/services/radarr/`. Same patch classes as Sonarr but with:
- Different naming config (movie format)
- Different quality sizes
- `_category_field = "movieCategory"`, `_category_value = "radarr"`
- `SetRootFolders` default = `["/data/movies"]`

Each patch: `target = "radarr"`.

**Step 1: Write service and patches**

**Step 2: Run tests and commit**

```bash
uv run pytest -v
git add services/radarr/ && git commit -m "feat: add Radarr service + patches"
```

---

### Task 11: Prowlarr service + patches

**Files:**
- Create: `services/prowlarr/__init__.py`, `services/prowlarr/service.py`
- Create: `services/prowlarr/patches/` — auth, app_profile, indexers, sync_apps

Port from `_backup2/services/prowlarr/`. Key: `api_version = "v1"`.

Each patch: `target = "prowlarr"`.

**Step 1: Write service and patches**

**Step 2: Run tests and commit**

```bash
uv run pytest -v
git add services/prowlarr/ && git commit -m "feat: add Prowlarr service + patches"
```

---

### Task 12: Bazarr service + patches

**Files:**
- Create: `services/bazarr/__init__.py`, `services/bazarr/service.py`
- Create: `services/bazarr/patches/` — auth, connect_sonarr, connect_radarr, languages, providers, subtitle_sync

Port from `_backup2/services/bazarr/`. Key differences:
- Reads API key from `config/config.yaml` (YAML, not XML)
- Uses `X-API-KEY` header
- `bazarr_settings()` helper for POSTing settings
- `ConnectSonarr`/`ConnectRadarr` have `depends_on = {"sonarr"}` / `depends_on = {"radarr"}`

Each patch: `target = "bazarr"`.

**Step 1: Write service and patches**

**Step 2: Run tests and commit**

```bash
uv run pytest -v
git add services/bazarr/ && git commit -m "feat: add Bazarr service + patches"
```

---

### Task 13: Jellyfin service + patches

**Files:**
- Create: `services/jellyfin/__init__.py`, `services/jellyfin/service.py`
- Create: `services/jellyfin/patches/__init__.py`, `services/jellyfin/patches/libraries.py`

Port from `_backup2/services/jellyfin/`. Key:
- `authenticate()` runs startup wizard if needed, then authenticates for token
- `_MEDIA_BROWSER_AUTH` header required
- `SetLibraries` creates Movies + TV Shows virtual folders

Each patch: `target = "jellyfin"`.

**Step 1: Write service and patches**

**Step 2: Run tests and commit**

```bash
uv run pytest -v
git add services/jellyfin/ && git commit -m "feat: add Jellyfin service + patches"
```

---

### Task 14: Recyclarr service

**Files:**
- Create: `services/recyclarr/__init__.py`, `services/recyclarr/service.py`

Port from `_backup2/services/recyclarr/`. Config-only service, no patches, no API client. Custom `compose_block()` without ports/media.

**Step 1: Write service**

**Step 2: Commit**

```bash
git add services/recyclarr/ && git commit -m "feat: add Recyclarr service (config-only)"
```

---

### Task 15: Service registry (ALL_SERVICES)

**Files:**
- Modify: `services/__init__.py`

**Step 1: Write the unified registry**

```python
"""Service registry — single source of truth for all services and patches."""

from .qbittorrent import QBittorrentService
from .qbittorrent.patches import (
    SetAuth as SetQbtAuth,
    SetSavePath, SetTempPath, SetCategories,
    SetDownloadPrefs, SetConnectionPrefs, SetBitTorrentPrefs, SetSpeedPrefs,
)
from .sonarr import SonarrService
from .sonarr.patches import (
    SetAuth as SetSonarrAuth, SetRootFolders as SetSonarrRootFolders,
    SetDownloadClient as SetSonarrDownloadClient, SetNaming as SetSonarrNaming,
    SetQualityDefs as SetSonarrQualityDefs,
    SetMediaManagement as SetSonarrMediaMgmt,
    SetJellyfinNotification,
)
from .radarr import RadarrService
from .radarr.patches import (
    SetAuth as SetRadarrAuth, SetRootFolders as SetRadarrRootFolders,
    SetDownloadClient as SetRadarrDownloadClient, SetNaming as SetRadarrNaming,
    SetQualityDefs as SetRadarrQualityDefs,
    SetMediaManagement as SetRadarrMediaMgmt,
)
from .prowlarr import ProwlarrService
from .prowlarr.patches import (
    SetAuth as SetProwlarrAuth, SetAppProfile, SetIndexers, SyncApps,
)
from .bazarr import BazarrService
from .bazarr.patches import (
    SetAuth as SetBazarrAuth, ConnectSonarr, ConnectRadarr,
    SetLanguages, SetProviders, SetSubtitleSync,
)
from .jellyfin import JellyfinService
from .jellyfin.patches import SetLibraries
from .recyclarr import RecyclarrService

ALL_SERVICES: list[dict] = [
    {
        "service": QBittorrentService,
        "group": "core",
        "required": True,
        "patches": [
            SetQbtAuth, SetSavePath, SetTempPath, SetCategories,
            SetDownloadPrefs, SetConnectionPrefs, SetBitTorrentPrefs, SetSpeedPrefs,
        ],
    },
    {
        "service": ProwlarrService,
        "group": "core",
        "required": True,
        "patches": [SetProwlarrAuth, SetAppProfile, SetIndexers, SyncApps],
    },
    {
        "service": SonarrService,
        "group": "arr",
        "patches": [
            SetSonarrAuth, SetSonarrRootFolders, SetSonarrDownloadClient,
            SetSonarrNaming, SetSonarrQualityDefs, SetSonarrMediaMgmt,
            SetJellyfinNotification,
        ],
    },
    {
        "service": RadarrService,
        "group": "arr",
        "patches": [
            SetRadarrAuth, SetRadarrRootFolders, SetRadarrDownloadClient,
            SetRadarrNaming, SetRadarrQualityDefs, SetRadarrMediaMgmt,
        ],
    },
    {
        "service": JellyfinService,
        "group": "optional",
        "patches": [SetLibraries],
    },
    {
        "service": BazarrService,
        "group": "optional",
        "patches": [
            SetBazarrAuth, ConnectSonarr, ConnectRadarr,
            SetLanguages, SetProviders, SetSubtitleSync,
        ],
    },
    {
        "service": RecyclarrService,
        "group": "optional",
        "patches": [],
    },
]
```

**Step 2: Run full test suite**

```bash
uv run pytest -v
```

**Step 3: Commit**

```bash
git add services/__init__.py && git commit -m "feat: add unified service registry (ALL_SERVICES)"
```

---

### Task 16: Update CLAUDE.md and final integration test

**Files:**
- Modify: `CLAUDE.md`

**Step 1: Update CLAUDE.md to reflect new architecture**

Update the architecture section, key files, modes, and conventions to match the new design.

**Step 2: Manual smoke test**

```bash
uv run python composarr.py /tmp/test-composarr
```

Verify: service selection → env collection → docker-compose.yml + .env generated.

**Step 3: Run full test suite**

```bash
uv run pytest -v
```

**Step 4: Commit**

```bash
git add CLAUDE.md && git commit -m "docs: update CLAUDE.md for new architecture"
```

---

## Task Dependency Summary

```
Task 1 (backup)
  └─ Task 2 (base classes)
       ├─ Task 3 (utils)
       │    ├─ Task 4 (ComposeService)
       │    └─ Task 5 (PatchService)
       │         └─ Task 7 (Composarr orchestrator)
       ├─ Task 6 (QuestionaryPrompt)
       ├─ Task 8 (qBittorrent)
       ├─ Task 9 (Sonarr)
       ├─ Task 10 (Radarr)
       ├─ Task 11 (Prowlarr)
       ├─ Task 12 (Bazarr)
       ├─ Task 13 (Jellyfin)
       └─ Task 14 (Recyclarr)
            └─ Task 15 (Registry)
                 └─ Task 16 (CLAUDE.md + integration)
```

Tasks 8-14 (all services) are independent of each other and can be parallelized.
