# composarr — Code Flow

## Entry Point

- `composarr-tui.py` → `ui/tui.py:ComposarrApp(output_dir)` (Textual TUI)

The app detects the current mode via `detect_mode(output_dir)` and routes to the appropriate screen sequence.

---

## Three-Mode Wizard

Mode is determined by file existence in `output_dir`:

| docker-compose.yml | composarr-settings.yaml | Mode |
|---|---|---|
| missing | — | **Compose** — select services + infra, generate files |
| exists | missing | **Setup** — configure settings, apply to running services |
| exists | exists | **Sync** — compare live vs saved, push/pull |

### Mode 1: Compose

Select services → Infrastructure → Generate files (docker-compose.yml + .env).

No containers are started, no API calls. User is told to run `docker compose up -d` then re-run composarr.

### Mode 2: Setup

Parse `docker-compose.yml` for service list → Configure forms → Save settings YAML → Ensure containers running → Wait for ready → Apply settings via APIs.

### Mode 3: Sync

Parse compose + settings → Read live values from services → Diff against saved → User selects push per setting → Apply selected.

Auth settings (`auth.*`) are excluded from sync.

---

## Class Hierarchy

```
BaseService (ABC)                      — domain/infra only
├── name, display_name, description    — abstract (no defaults)
├── image, port                        — abstract (no defaults)
├── depends_on, needs_media, api_ver   — optional (with defaults)
├── setting_classes()                  — abstract
├── create_client()                    — abstract
├── base_url                           — concrete (property)
├── is_ready()                         — concrete
└── wait_until_ready()                 — concrete

BaseArrService(BaseService)            — shared *arr logic
├── setting_classes()                  — returns [] (override in subclasses)
├── create_client()                    — reads API key → bakes into headers
└── read_api_key()                     — parses config/{name}/config.xml

ServiceEntry (dataclass)               — wraps service + UI metadata
├── service: BaseService               — the actual service instance
├── icon, group, url                   — presentation data
├── required, default_selected         — UI flow data
└── delegates: name, display_name, description, port,
               setting_classes(), create_client(), wait_until_ready()
```

### Concrete services

```
JellyfinService(BaseService)     — bare httpx client, no settings
QBittorrentService(BaseService)  — cookie auth client, has settings
SonarrService(BaseArrService)    — API key client, has settings
RadarrService(BaseArrService)    — stub
ProwlarrService(BaseArrService)  — stub
BazarrService(BaseArrService)    — stub
```

---

## Service Registry (`services/__init__.py`)

```python
ALL_SERVICES: list[ServiceEntry] = [
    ServiceEntry(JellyfinService(),    icon="jellyfin.svg",    group="optional", ...),
    ServiceEntry(QBittorrentService(), icon="qbittorrent.svg", group="core",     required=True, ...),
    ServiceEntry(SonarrService(),      icon="sonarr.svg",      group="arr",      ...),
    ...
]
```

`DEFAULT_SELECTED` is derived: `{e.name for e in ALL_SERVICES if e.default_selected}`.

`get_services(names)` returns only entries with non-empty `setting_classes()` (stubs excluded).

---

## Shared Functions (`ui/shared.py`)

### Mode detection

```python
class Mode(Enum):
    COMPOSE = "compose"
    SETUP = "setup"
    SYNC = "sync"

detect_mode(output_dir) → Mode          # checks file existence
parse_compose_services(output_dir) → set[str]  # reads docker-compose.yml service keys
load_env(output_dir) → dict[str, str]   # parses .env file
ensure_containers_running(output_dir, log) → bool  # checks ps, runs docker compose up
```

### Sync helpers

```python
@dataclass
class SettingDiff:
    key, name, live_value, saved_value, is_different

read_live_settings(svc, config_dir, chosen, auth_hint) → dict[str, Any]
compute_diffs(live, saved, setting_classes) → list[SettingDiff]
```

### File generation

```python
generate_compose(selected_services, output_dir) → Path
generate_env(infra, output_dir) → Path
```

### Settings application

```python
apply_service_settings(svc, service_settings, shared_auth, chosen, config_dir, output_dir, log)
build_settings_data(service_settings, shared_auth) → dict
```

---

## Mode 1 — Compose Flow

```
1. Service selection (checkboxes grouped by core/arr/optional)
2. Infrastructure: media_dir, config_dir, puid, pgid, tz
3. generate_env(infra, output_dir)  → .env
   generate_compose(chosen, output_dir) → docker-compose.yml
4. Done message: "Run docker compose up -d, then run composarr again"
```

## Mode 2 — Setup Flow

```
1. parse_compose_services(output_dir) → service names from docker-compose.yml
2. load_env(output_dir) → config_dir from .env
3. Configure forms (shared auth + per-service settings)
4. save_settings_yaml(output_dir, ...) → composarr-settings.yaml
5. ensure_containers_running(output_dir) → docker compose up if needed
6. Wait for services: svc.wait_until_ready()
7. apply_service_settings() for each service
```

## Mode 3 — Sync Flow

```
1. parse_compose_services() + load_env() for service list and config_dir
2. load_settings_yaml() for saved values
3. read_live_settings(svc, config_dir, chosen, auth_hint) for each service
4. compute_diffs(live, saved, setting_classes) per service
5. Display diff table with push checkboxes (auth.* excluded)
6. Apply selected: instantiate setting, call setting.apply(saved_value)
```

---

## `apply_service_settings()` — ui/shared.py

```
apply_service_settings(svc, service_settings, shared_auth, chosen, config_dir, output_dir)
    │
    ├── client = svc.create_client(config_dir)
    │       │
    │       ├── SonarrService (BaseArrService default):
    │       │       → parses config/sonarr/config.xml for <ApiKey>
    │       │       → returns httpx.Client(base_url=..., headers={"X-Api-Key": ...})
    │       │
    │       └── QBittorrentService (override):
    │               → returns httpx.Client(base_url=...) (cookie auth)
    │
    ├── merged = {**svc_vals, "auth.username": ..., "auth.password": ..., "_output_dir": ...}
    │
    └── for setting_cls in svc.setting_classes():
            │
            ├── skip if setting_cls.depends_on not in chosen
            ├── setting = setting_cls(client=client, settings=merged)
            └── setting.apply(merged.get(setting.key, setting.default))
```

---

## qBittorrent Settings Flow

```
Auth.apply()          ← runs first, mutates client.cookies
  │  1. try login with desired username/password
  │  2. if fails → get temp password from docker logs
  │  3. login with temp password
  │  4. POST /api/v2/app/setPreferences (new creds + paths)
  │  5. client.cookies.clear() + re-login with new creds
  ↓  (same client instance, now authenticated via cookies)
AuthPassword.apply()  ← no-op (handled by Auth)
SavePath.apply()      ← POST /api/v2/app/setPreferences {"save_path": ...}
TempPath.apply()      ← POST /api/v2/app/setPreferences {"temp_path": ...}
Categories.apply()    ← POST /api/v2/torrents/createCategory for each missing
```

## Sonarr Settings Flow

```
Auth.apply()              ← PUT /api/v3/config/host (sets auth method + creds)
AuthPassword.apply()      ← no-op
RootFolders.apply()       ← POST /api/v3/rootfolder for each missing path
DownloadClient.apply()    ← POST /api/v3/downloadclient (connects qBittorrent)
JellyfinNotification()    ← POST /api/v3/notification (if jellyfin in chosen)
```

---

## Key Design Points

- **ServiceEntry = presentation wrapper** — UI metadata (icon, group, required) lives on the dataclass, not on the service class. Service classes are pure domain/infra.
- **Stubs for unimplemented services** — jellyfin, radarr, prowlarr, bazarr have classes with metadata but no `setting_classes()`. They appear in the UI selection screen but are excluded from configure/deploy.
- **Client is shared** across all settings of a service (one `httpx.Client` per service, created at deploy time, closed after)
- **Settings access siblings** via `self.settings` dict (e.g. Auth reads both `auth.username` and `auth.password`)
- **Class attributes for UI, instances for deploy** — Configure step reads `setting_cls.key`, `.type`, `.default` without instantiation; Apply step instantiates with `client` + `settings`
- **Order matters** — `Auth` must be first in `setting_classes()` since it authenticates the client for subsequent settings
- **`depends_on`** — settings like `DownloadClient` (depends_on="qbittorrent") and `JellyfinNotification` (depends_on="jellyfin") are skipped if the dependency isn't in `chosen`
- **Three modes** — each run does one focused thing based on what files exist, preventing accidental re-generation of compose files
