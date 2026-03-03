# Composarr Simplification Rewrite

## Goal

Rewrite composarr from scratch. Drop Sync mode, Textual TUI, and patch customization. Keep CLI-only (questionary) with a simpler flow: Compose → Patch Selection → Patch Application.

Move existing code to `_backup2/` and use it as reference.

## Flow

Three phases, gated by file existence. Re-runs skip to phase 3.

| docker-compose.yml | composarr-patches.yaml | Phase |
|---|---|---|
| missing | — | **Compose** — select services, generate files |
| exists | missing | **Select** — collect auth + pick patches per service |
| exists | exists | **Apply** — ensure services running, apply patches |

## Entry Point: `Composarr` class

```python
class Composarr:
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
        services = self.prompter.select_services(self.registry)
        env = self.prompter.collect_env()
        self.composer.generate(services, env)

    def run_select(self):
        service_names = self.composer.parse_services()
        auth = self.prompter.collect_auth()
        selections = self.prompter.select_patches(service_names, self.registry)
        self.patcher.save(auth, selections)

    def run_apply(self):
        env = util.build_env(self.output_dir)
        util.ensure_running(self.output_dir)
        active_services = util.instantiate_services(env, self.registry)
        patches = self.patcher.load(env, self.registry, active_services)
        for patch in patches:
            if not patch.is_applied():
                patch.apply()

    def run(self):
        if not self.composer.exists():
            self.run_compose()
        if not self.patcher.exists():
            self.run_select()
        self.run_apply()
```

Entry point:

```python
if __name__ == "__main__":
    Composarr(
        output_dir=Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd(),
        registry=ALL_SERVICES,
    ).run()
```

Extensibility via subclass:

```python
class MyStack(Composarr):
    compose_service_class = MyComposeService
    patch_service_class = MyPatchService
    prompt_service_class = MyPrompt
```

## ComposeService

Owns docker-compose.yml generation and parsing.

```python
class ComposeService:
    def __init__(self, compose_file: Path):
        self.compose_file = compose_file

    def exists(self) -> bool:
        return self.compose_file.exists()

    def generate(self, services: list[type[BaseService]], env: Env) -> None:
        """Generate docker-compose.yml + .env in the same directory."""
        ...

    def parse_services(self) -> set[str]:
        """Read docker-compose.yml and return service names."""
        ...
```

## PatchService

Owns composarr-patches.yaml I/O and patch instantiation.

```python
class PatchService:
    def __init__(self, patches_file: Path):
        self.patches_file = patches_file

    def exists(self) -> bool:
        return self.patches_file.exists()

    def save(self, auth: dict, patches: dict) -> None:
        """Write composarr-patches.yaml."""
        util.save_yaml(self.patches_file, {"auth": auth, "patches": patches})

    def load(self, env: Env, registry: list[dict],
             active_services: dict[str, BaseService]) -> list[Patch]:
        """Read YAML and return instantiated Patch objects ready to apply."""
        config = util.load_yaml(self.patches_file)
        auth = config["auth"]
        patch_map = config["patches"]

        instances = []
        for svc_name, patch_keys in patch_map.items():
            all_for_svc = [p for entry in registry
                           for p in entry["patches"]
                           if p.target == svc_name]
            for patch_cls in all_for_svc:
                if patch_cls.key in patch_keys:
                    needed = {svc_name: active_services[svc_name]}
                    for dep in patch_cls.depends_on:
                        if dep in active_services:
                            needed[dep] = active_services[dep]
                    instances.append(
                        patch_cls(services=needed, env=env, auth=auth))
        return instances
```

## Prompt Abstraction

Abstract base class defines the prompt interface. `QuestionaryPrompt` contains all questionary code directly.

```python
class ComposarrPrompt(ABC):
    @abstractmethod
    def select_services(self, registry: list[dict]) -> list[type[BaseService]]: ...

    @abstractmethod
    def collect_env(self) -> Env: ...

    @abstractmethod
    def collect_auth(self) -> dict: ...

    @abstractmethod
    def select_patches(self, service_names: set[str], registry: list[dict]) -> dict: ...
```

```python
# prompts.py
class QuestionaryPrompt(ComposarrPrompt):
    def select_services(self, registry):
        # questionary.checkbox with groups, required items pre-checked + disabled
        ...

    def collect_env(self):
        # questionary.text for media_dir, config_dir, puid, pgid, tz
        ...

    def collect_auth(self):
        # questionary.text + questionary.password
        ...

    def select_patches(self, service_names, registry):
        # questionary.checkbox per service, mandatory patches pre-checked + disabled
        ...
```

## Patch ABC

Simplified to binary: `is_applied()` + `apply()`. No customization.

```python
class Patch(ABC):
    key: str                        # "auth", "download_client"
    name: str                       # "Download Client"
    description: str                # Shown in patch selection
    target: str                     # "sonarr" — service this configures
    depends_on: set[str] = set()    # Additional services needed
    mandatory: bool = False         # Always applied, shown but not togglable

    def __init__(self, services: dict[str, BaseService],
                 env: Env, auth: dict):
        self.services = services
        self.env = env
        self.auth = auth

    @property
    def client(self) -> httpx.Client:
        """Convenience: target service's client."""
        return self.services[self.target].client

    @abstractmethod
    def is_applied(self) -> bool:
        """Check if this patch is already applied."""
        ...

    @abstractmethod
    def apply(self) -> None:
        """Apply this patch. Should be idempotent."""
        ...
```

Values (paths, passwords, connection info) come from `env` and `auth` — not from user input per patch.

## Service Base

Services are pure metadata + client factory. No `patches()` method — patches declare their target via `target` field.

```python
@dataclass
class Env:
    config_dir: Path
    media_dir: Path
    output_dir: Path
    puid: str
    pgid: str
    tz: str

class BaseService(ABC):
    name: str
    display_name: str
    image: str
    port: int
    depends_on: list[str] = []
    needs_media: bool = False

    @classmethod
    @abstractmethod
    def create_client(cls, env: Env) -> httpx.Client: ...

    @classmethod
    def authenticate(cls, client: httpx.Client, auth: dict) -> bool:
        return True

    @classmethod
    def compose_block(cls, host_port: int) -> str: ...
```

`BaseArrService` extends this for *arr services (reads API key from config.xml, bakes into headers).

## Unified Registry

Single `ALL_SERVICES` list contains services and their patches:

```python
ALL_SERVICES = [
    {
        "service": QBittorrentService,
        "group": "core",
        "required": True,
        "patches": [SetQbtAuth, SetSavePath, SetTempPath, SetCategories,
                    SetDownloadPrefs, SetConnectionPrefs, SetBitTorrentPrefs,
                    SetSpeedPrefs],
    },
    {
        "service": SonarrService,
        "group": "arr",
        "patches": [SetSonarrAuth, SetRootFolders, SetDownloadClient,
                    SetNaming, SetQualityDefs, SetMediaManagement,
                    SetJellyfinNotification],
    },
    {
        "service": RadarrService,
        "group": "arr",
        "patches": [SetRadarrAuth, SetRootFolders, SetDownloadClient,
                    SetNaming, SetQualityDefs, SetMediaManagement],
    },
    {
        "service": ProwlarrService,
        "group": "core",
        "required": True,
        "patches": [SetProwlarrAuth, SetAppProfile, SetIndexers, SetSyncApps],
    },
    {
        "service": BazarrService,
        "group": "optional",
        "patches": [SetBazarrAuth, ConnectSonarr, ConnectRadarr,
                    SetLanguages, SetProviders, SetSubtitleSync],
    },
    {
        "service": JellyfinService,
        "group": "optional",
        "patches": [SetLibraries],
    },
    {
        "service": RecyclarrService,
        "group": "optional",
        "patches": [],
    },
]
```

## composarr-patches.yaml

All patches listed (including mandatory) for visibility. Mandatory patches shown but not togglable during selection.

```yaml
auth:
  username: admin
  password: mypassword

patches:
  sonarr:
    - auth
    - root_folders
    - download_client
    - naming
    - quality_defs
    - media_management
  qbittorrent:
    - auth
    - save_path
    - categories
    - download_prefs
    - bittorrent_prefs
  radarr:
    - auth
    - root_folders
    - download_client
    - naming
```

## File Structure

```
composarr.py                  # Composarr class + __main__ entry point
prompts.py                    # QuestionaryPrompt (ComposarrPrompt impl)
flow/
  compose.py                  # ComposeService class
  patches.py                  # PatchService class
  util.py                     # Env dataclass, YAML I/O, docker helpers,
                              #   build_env, ensure_running,
                              #   instantiate_services
services/
  __init__.py                 # ALL_SERVICES registry
  base.py                     # Patch ABC, ComposarrPrompt ABC,
                              #   BaseService, BaseArrService, Env
  sonarr/
    __init__.py               # SonarrService
    patches/
      __init__.py
      auth.py
      root_folders.py
      download_client.py
      naming.py
      quality_defs.py
      media_management.py
      jellyfin_notification.py
  radarr/
    __init__.py               # RadarrService
    patches/
      __init__.py
      auth.py
      root_folders.py
      download_client.py
      naming.py
      quality_defs.py
      media_management.py
  qbittorrent/
    __init__.py               # QBittorrentService (cookie auth)
    patches/
      __init__.py
      auth.py
      _prefs.py               # Base pref helpers
      save_path.py
      temp_path.py
      categories.py
      download_prefs.py
      connection_prefs.py
      bittorrent_prefs.py
      speed_prefs.py
  prowlarr/
    __init__.py               # ProwlarrService
    patches/
      __init__.py
      auth.py
      app_profile.py
      indexers.py
      sync_apps.py
  bazarr/
    __init__.py               # BazarrService
    patches/
      __init__.py
      auth.py
      connect_sonarr.py
      connect_radarr.py
      languages.py
      providers.py
      subtitle_sync.py
  jellyfin/
    __init__.py               # JellyfinService (wizard + token auth)
    patches/
      __init__.py
      libraries.py
  recyclarr/
    __init__.py               # RecyclarrService (config-only)
```

## Key Differences from Current Codebase

| Before | After |
|---|---|
| Three modes: Compose, Setup, Sync | Two phases: Compose, Select + Apply (no Sync) |
| Textual TUI + CLI | CLI only (questionary) |
| Patches have configurable values (type, choices, default) | Patches are binary: apply or not |
| `Patch.current`/`desired`/`is_dirty`/`push`/`pull` | `Patch.is_applied()` / `Patch.apply()` |
| `BaseService.patches()` couples services to patches | `target` field on Patch, unified registry |
| `Infra` dataclass | `Env` dataclass |
| `composarr-settings.yaml` with nested values | `composarr-patches.yaml` with flat key lists |
| FlowRunner/Step/RunnerAdapter abstraction | `Composarr` class with phase methods |
| Prompts in adapter or scattered | `ComposarrPrompt` ABC + `QuestionaryPrompt` |
| Compose logic as module functions | `ComposeService` class |
| Patch file I/O + instantiation in flow | `PatchService` class |

## Dependencies

```toml
dependencies = [
    "pyyaml>=6.0",
    "httpx>=0.27",
    "questionary>=2.1.1",
]
```

Drop `textual` since we're CLI-only.
