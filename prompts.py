"""QuestionaryPrompt — default CLI prompt implementation using questionary."""

from __future__ import annotations

from pathlib import Path

import questionary

from flow.util import TIMEZONES, detect_ids, detect_timezone
from services.base import BaseService, ComposarrPrompt, Env, ServiceEntry


class QuestionaryPrompt(ComposarrPrompt):
    """All questionary UI code lives here."""

    def select_services(self, registry: list[ServiceEntry]) -> list[type[BaseService]]:
        choices = []
        for entry in registry:
            svc = entry.service
            choices.append(
                questionary.Choice(
                    title=f"{svc.display_name} — {svc.description}",
                    value=svc,
                    checked=True,
                    disabled="(required)" if entry.required else None,
                )
            )

        selected = questionary.checkbox(
            "Select services for your media stack:",
            choices=choices,
        ).ask()

        if selected is None:
            raise SystemExit("Aborted.")

        # Always include required (non-optional) services
        required_svcs = [
            entry.service
            for entry in registry
            if entry.required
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

            choices = []
            for patch_cls in patches:
                # Skip patches whose dependencies aren't met
                dep_names = {d.name for d in patch_cls.dependencies()}
                if dep_names and not dep_names.issubset(service_names):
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
                selections[entry.service.name] = []
                continue

            # Skip prompt when all choices are mandatory (nothing to toggle)
            if all(c.disabled for c in choices):
                selections[entry.service.name] = [c.value for c in choices]
                continue

            selected = questionary.checkbox(
                f"Select patches for {entry.service.display_name}:",
                choices=choices,
            ).ask()

            if selected is None:
                raise SystemExit("Aborted.")

            # Always include mandatory patches
            mandatory_keys = [
                p.key for p in patches if p.mandatory
                and {d.name for d in p.dependencies()}.issubset(service_names)
            ]
            result = list(set(selected + mandatory_keys))
            selections[entry.service.name] = result

        return selections
