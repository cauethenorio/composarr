"""CLI prompts via beaupy."""

from __future__ import annotations

from pathlib import Path

import beaupy

import ui
from flow.util import TIMEZONES, detect_ids, detect_timezone
from services.base import AuthCreds, BaseService, ComposarrPrompt, Env, ServiceEntry


def _abort_guard(func):
    """Decorator to convert KeyboardInterrupt to SystemExit('Aborted.')."""

    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except KeyboardInterrupt:
            raise SystemExit("Aborted.")

    return wrapper


class BeaupyPrompt(ComposarrPrompt):
    """Inline CLI prompts via beaupy."""

    @_abort_guard
    def select_services(self, registry: list[ServiceEntry]) -> list[type[BaseService]]:
        required: list[type[BaseService]] = []
        optional_entries: list[ServiceEntry] = []

        for entry in registry:
            if entry.required:
                required.append(entry.service)
                svc = entry.service
                ui.console.print(
                    f"  [green]\u2713[/green] {svc.display_name} \u2014 {svc.description} [dim](required)[/dim]"
                )
            else:
                optional_entries.append(entry)

        if not optional_entries:
            return required

        options = [
            f"{e.service.display_name} \u2014 {e.service.description}"
            for e in optional_entries
        ]
        # Pre-select all optional services (all ticked by default)
        ticked = list(range(len(options)))

        selected_indices = beaupy.select_multiple(
            options, ticked_indices=ticked, return_indices=True
        )

        if selected_indices is None:
            raise SystemExit("Aborted.")

        selected = [optional_entries[i].service for i in selected_indices]
        return list(dict.fromkeys(required + selected))

    @_abort_guard
    def collect_env(self) -> Env:
        puid, pgid = detect_ids()
        tz = detect_timezone()

        while True:
            data_dir = beaupy.prompt(
                "Data directory (host path to your data dir, that will host your media and downloads):",
                initial_value="./data",
            )
            if data_dir is None:
                raise SystemExit("Aborted.")

            config_dir = beaupy.prompt(
                "Config directory (host path for service configs):",
                initial_value="./config",
            )
            if config_dir is None:
                raise SystemExit("Aborted.")

            resolved_data = Path(data_dir).resolve()
            resolved_config = Path(config_dir).resolve()

            data_status = "exists" if resolved_data.exists() else "will be created"
            config_status = "exists" if resolved_config.exists() else "will be created"

            ui.console.print()
            ui.console.print(
                f"  Data:   [bold]{resolved_data}[/bold] [dim]({data_status})[/dim]"
            )
            ui.console.print(
                f"  Config: [bold]{resolved_config}[/bold] [dim]({config_status})[/dim]"
            )
            ui.console.print()

            ok = beaupy.confirm("Use these directories?", default_is_yes=True)
            if ok is None:
                raise SystemExit("Aborted.")
            if ok:
                break

        puid = beaupy.prompt("PUID (user ID for file permissions):", initial_value=puid)
        if puid is None:
            raise SystemExit("Aborted.")

        pgid = beaupy.prompt(
            "PGID (group ID for file permissions):", initial_value=pgid
        )
        if pgid is None:
            raise SystemExit("Aborted.")

        selected_tz = beaupy.select(
            TIMEZONES,
            preprocessor=lambda val: val,
            cursor_index=TIMEZONES.index(tz) if tz in TIMEZONES else 0,
        )
        if selected_tz is None:
            raise SystemExit("Aborted.")

        return Env(
            config_dir=Path(config_dir),
            data_dir=Path(data_dir),
            output_dir=Path("."),
            puid=puid,
            pgid=pgid,
            tz=selected_tz,
        )

    @_abort_guard
    def collect_auth(self) -> AuthCreds:
        username = beaupy.prompt(
            "Admin username (shared across all services):", initial_value="admin"
        )
        if username is None:
            raise SystemExit("Aborted.")

        password = beaupy.prompt(
            "Admin password (shared across all services):", secure=True
        )
        if password is None:
            raise SystemExit("Aborted.")

        return AuthCreds(username=username, password=password)

    @_abort_guard
    def select_patches(
        self, service_names: set[str], registry: list[ServiceEntry]
    ) -> dict[str, list[str]]:
        selections: dict[str, list[str]] = {}

        for entry in registry:
            if entry.service.name not in service_names:
                continue

            patches = entry.patches
            if not patches:
                selections[entry.service.name] = []
                continue

            eligible: list[tuple[type, bool]] = []
            for patch_cls in patches:
                dep_names = {d.name for d in patch_cls.dependencies()}
                if dep_names and not dep_names.issubset(service_names):
                    continue
                eligible.append((patch_cls, patch_cls.mandatory))

            if not eligible:
                selections[entry.service.name] = []
                continue

            # Skip prompt when all are mandatory
            if all(m for _, m in eligible):
                selections[entry.service.name] = [p.key for p, _ in eligible]
                continue

            mandatory_keys: list[str] = []
            optional_patches: list[type] = []

            ui.print_service_header(entry.service.display_name)
            for patch_cls, mandatory in eligible:
                if mandatory:
                    mandatory_keys.append(patch_cls.key)
                    ui.console.print(
                        f"    [green]\u2713[/green] {patch_cls.name} \u2014 {patch_cls.description} [dim](required)[/dim]"
                    )
                else:
                    optional_patches.append(patch_cls)

            if not optional_patches:
                selections[entry.service.name] = mandatory_keys
                continue

            options = [f"{p.name} \u2014 {p.description}" for p in optional_patches]
            ticked = list(range(len(options)))

            selected_indices = beaupy.select_multiple(
                options,
                tick_character="\u2713",
                ticked_indices=ticked,
                return_indices=True,
            )

            if selected_indices is None:
                raise SystemExit("Aborted.")

            selected_keys = [optional_patches[i].key for i in selected_indices]
            selections[entry.service.name] = list(
                dict.fromkeys(mandatory_keys + selected_keys)
            )

        return selections
