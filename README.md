# composarr

Wizard for setting up a media server stack -- answer the prompts, get a fully configured stack.

`composarr` is a CLI tool that generates a `docker-compose.yml`, collects service credentials, and configures all services to work together via their APIs. It covers Jellyfin, Sonarr, Radarr, Prowlarr, qBittorrent, Bazarr, and Recyclarr.

## Quick Start

```bash
git clone https://github.com/YOUR_USERNAME/composarr.git
cd composarr
uv run composarr
```

The wizard auto-detects which phase to run based on existing files.

## Prerequisites

- Docker with Compose plugin (`docker compose` command)
- Python 3.12+
- [uv](https://docs.astral.sh/uv/) package manager

## Installation

```bash
git clone https://github.com/YOUR_USERNAME/composarr.git
cd composarr
uv sync
```

## Usage

`composarr` runs a three-phase wizard. It auto-detects which phase to run based on file existence.

| `docker-compose.yml` | `composarr-patches.yaml` | Phase |
|---|---|---|
| missing | -- | **Compose** |
| exists | missing | **Select** |
| exists | exists | **Apply** |

### 1. Compose

Runs when `docker-compose.yml` is missing.

Select services, configure paths, timezone, and user IDs. Generates `docker-compose.yml` and `.env` in the current directory.

```bash
uv run composarr
```

### 2. Select

Runs when `docker-compose.yml` exists but `composarr-patches.yaml` is missing.

Collects service credentials (API keys, passwords) and lets you choose which patches to apply. Saves selections to `composarr-patches.yaml`.

```bash
uv run composarr
```

### 3. Apply

Runs when both `docker-compose.yml` and `composarr-patches.yaml` exist.

Starts containers via `docker compose up -d` and applies selected patches to running services via their APIs. All patches are idempotent -- safe to re-run.

```bash
uv run composarr
```

## Services

`composarr` supports 7 services across three tiers.

| Service | Tier | What Gets Configured |
|---------|------|---------------------|
| qBittorrent | Core | Authentication, download paths, categories, connection/speed/BitTorrent preferences |
| Prowlarr | Core | Authentication, app profiles, indexers, sync to Sonarr/Radarr |
| Sonarr | Arr | Authentication, root folders, download client, naming, quality profiles, media management, Jellyfin notifications |
| Radarr | Arr | Authentication, root folders, download client, naming, quality profiles, media management |
| Jellyfin | Optional | Media libraries |
| Bazarr | Optional | Authentication, Sonarr/Radarr connections, languages, subtitle providers, subtitle sync |
| Recyclarr | Optional | Quality profile sync (config-only, no API patches) |

## How It Works

`composarr` generates a `docker-compose.yml` with your selected services and infrastructure settings. On the next run, it collects API keys and patch selections from you. On subsequent runs, it connects to each running service's API and applies the selected configuration. All interactions are idempotent using a check-then-apply pattern.

## License

MIT
