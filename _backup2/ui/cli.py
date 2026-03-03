"""Questionary CLI adapter — lightweight prompt-based runner."""

from __future__ import annotations

from typing import Any

import questionary
from questionary import Choice

from flow.core import (
    Event,
    InputField,
    RunnerAdapter,
    StepCompleted,
    StepError,
    StepProgress,
    StepSkipped,
    StepStarted,
)
class CliAdapter(RunnerAdapter):
    """Bridges FlowRunner with questionary CLI prompts.

    - collect_inputs() maps InputField types to questionary prompts.
    - on_event() prints status messages to stdout.
    """

    def collect_inputs(self, fields: list[InputField]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for field in fields:
            result[field.key] = self._prompt_field(field)
        return result

    def on_event(self, event: Event) -> None:
        if isinstance(event, StepStarted):
            print(f"\n--- {event.step_name} ---")
        elif isinstance(event, StepProgress):
            msg = event.message
            if event.detail:
                msg += f" ({event.detail})"
            print(msg)
        elif isinstance(event, StepCompleted):
            print(f"Done: {event.step_name}")
        elif isinstance(event, StepSkipped):
            reason = f" ({event.reason})" if event.reason else ""
            print(f"Skipped: {event.step_name}{reason}")
        elif isinstance(event, StepError):
            prefix = "WARNING" if event.recoverable else "ERROR"
            print(f"{prefix}: [{event.step_name}] {event.error}")

    # ── Field prompts ────────────────────────────────────────────

    def _prompt_field(self, field: InputField) -> Any:
        if field.type == "multi_choice":
            return self._prompt_multi_choice(field)
        elif field.type == "choice":
            return self._prompt_choice(field)
        elif field.type == "bool":
            return questionary.confirm(
                field.name, default=bool(field.default)
            ).ask()
        elif field.type == "password":
            return questionary.password(field.name).ask()
        elif field.type == "int":
            raw = questionary.text(
                field.name, default=str(field.default or 0)
            ).ask()
            try:
                return int(raw)
            except (ValueError, TypeError):
                return 0
        elif field.type == "list":
            default = field.default
            if isinstance(default, list):
                default = ", ".join(str(v) for v in default)
            raw = questionary.text(
                field.name, default=str(default or "")
            ).ask()
            if not raw:
                return []
            return [x.strip() for x in raw.split(",") if x.strip()]
        else:
            # str
            return questionary.text(
                field.name, default=str(field.default or "")
            ).ask()

    def _prompt_choice(self, field: InputField) -> Any:
        choices = field.choices or []
        return questionary.select(
            field.name,
            choices=[str(c) for c in choices],
            default=str(field.default) if field.default else None,
        ).ask()

    def _prompt_multi_choice(self, field: InputField) -> set[str]:
        if not field.choices:
            return set()

        defaults: set[str] = set()
        if isinstance(field.default, (list, set)):
            defaults = set(field.default)

        choices: list[Choice] = []
        for choice in field.choices:
            if isinstance(choice, dict):
                name = choice["name"]
                display = choice.get("display_name", name)
                desc = choice.get("description", "")
                required = choice.get("required", False)
                label = f"{display} — {desc}" if desc else display
                checked = required or name in defaults
                # Required items are always checked; we add them as disabled
                choices.append(
                    Choice(title=label, value=name, checked=checked, disabled=required)
                )
            else:
                checked = str(choice) in defaults
                choices.append(
                    Choice(title=str(choice), value=str(choice), checked=checked)
                )

        selected = questionary.checkbox(field.name, choices=choices).ask()
        if selected is None:
            return set()

        # Always include required items
        result = set(selected)
        for choice in field.choices:
            if isinstance(choice, dict) and choice.get("required"):
                result.add(choice["name"])
        return result

