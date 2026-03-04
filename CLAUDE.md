# composarr

Wizard for setting up a media server stack (Jellyfin, Sonarr, Radarr, Prowlarr, qBittorrent, Bazarr, Recyclarr).
CLI frontend via beaupy + Rich.

## Architecture

- **`flow/` package** — business logic: `ComposeService` (docker-compose generation), `PatchService` (patch YAML I/O), shared utilities in `flow/util.py`
- **`prompts.py`** — beaupy prompts implementing `ComposarrPrompt` ABC
- **`ui.py`** — Rich console output helpers (phase headers, patch status, spinners, summary)
- **`composarr.py`** — `Composarr` orchestrator: pluggable via class attributes, runs the 3-phase wizard
- **`main.py`** — CLI entry point, wires concrete defaults
- **Two-phase wizard** based on file existence: Compose → Patch (select + apply)
- **Service classes** inherit from `BaseService` / `BaseArrService` — metadata + client factory
- **Patches** are classes inheriting from `Patch` ABC, one class per patch, with `is_applied()` and `apply()` methods
- **httpx** for all HTTP: each service creates a configured `httpx.Client` via `create_client()`
- **Docker-compose generation** via `ComposeService` calling `svc.compose_block()` per service
- **Patch persistence** via `composarr-patches.yaml`

## Key Files

- `main.py` — CLI entry point (`composarr` console script)
- `composarr.py` — `Composarr` orchestrator class (generic, no concrete defaults)
- `prompts.py` — `BeaupyPrompt` implementing `ComposarrPrompt` ABC
- `ui.py` — Rich console output (spinners, patch status, docker status, summary)
- `flow/__init__.py` — re-exports `ComposeService`, `PatchService`
- `flow/util.py` — shared utilities: `load_env`, `save_env`, `build_env`, `save_yaml`, `load_yaml`, `ensure_running`, `instantiate_services`, `TIMEZONES`
- `flow/compose.py` — `ComposeService` class (generate/parse docker-compose.yml)
- `flow/patches.py` — `PatchService` class (save/load composarr-patches.yaml)
- `services/base.py` — `Env` dataclass, `Patch` ABC, `ComposarrPrompt` ABC, `BaseService`, `BaseArrService`
- `services/__init__.py` — unified registry (`ALL_SERVICES`: 7 services, 32 patches)
- `services/qbittorrent/` — QBittorrentService + 8 patches (auth, paths, categories, prefs)
- `services/sonarr/` — SonarrService + 7 patches (auth, root folders, download client, naming, quality, media mgmt, jellyfin notification)
- `services/radarr/` — RadarrService + 6 patches (same as sonarr minus jellyfin notification)
- `services/prowlarr/` — ProwlarrService + 4 patches (auth, app profile, indexers, sync apps)
- `services/bazarr/` — BazarrService + 6 patches (auth, sonarr/radarr connections, languages, providers, subtitle sync)
- `services/jellyfin/` — JellyfinService + 1 patch (media libraries)
- `services/recyclarr/` — RecyclarrService (config-only, no patches)

## Modes

| docker-compose.yml | composarr-patches.yaml | Phase |
|---|---|---|
| missing | — | **Compose** — select services + infra, generate docker-compose.yml + .env |
| exists | missing | **Select** — collect auth, pick patches, save composarr-patches.yaml |
| exists | exists | **Apply** — instantiate patches and apply to running services |

## Conventions

- All API interactions are idempotent (check-then-apply)
- Patches use binary `is_applied()` / `apply()` — no customization, values from `self.env` and `self.auth`
- HTTP via `httpx.Client` — *arr services bake API key into headers, qBittorrent uses cookie auth
- Services use `*arr` API v3 (Prowlarr uses v1)
- Docker-compose template uses `${VAR}` placeholders resolved by Docker Compose from `.env`
- `.env` I/O via python-dotenv (`dotenv_values`, `set_key`)
- Imports within the project are relative
- Service/patch metadata defined as class attributes (not `__init__` args)
- `Composarr` orchestrator is generic — concrete defaults wired in `main.py`

## Running

```bash
uv run composarr          # via console script
uv run python main.py     # direct
```
