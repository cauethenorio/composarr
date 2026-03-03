"""Textual TUI wizard for composarr setup — FlowRunner adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import (
    Button,
    Checkbox,
    Footer,
    Header,
    Input,
    Label,
    Log,
    ProgressBar,
    Rule,
    Select,
)

from flow import (
    Event as FlowEvent,
    InputField,
    RunnerAdapter,
    StepCompleted,
    StepError,
    StepProgress,
    StepSkipped,
    StepStarted,
    compose_flow,
    setup_flow,
    sync_flow,
)
from flow.util import Mode, detect_mode


# ── Helpers ──────────────────────────────────────────────────────────


def _widget_id(key: str) -> str:
    """Convert a field key to a valid Textual widget ID (no dots allowed)."""
    return f"field-{key.replace('.', '-')}"


class _FormScroll(VerticalScroll):
    """VerticalScroll that doesn't steal arrow keys from focus navigation."""

    BINDINGS = []


# ── InputScreen ──────────────────────────────────────────────────────


class InputScreen(Screen[dict[str, Any]]):
    """Generic screen that renders any list of InputFields.

    Groups fields by field.group with Rule() + Label separators.
    Dismisses with a dict mapping field.key -> collected value.
    """

    BINDINGS = [
        Binding("up", "focus_previous", "Focus previous", show=False, priority=True),
        Binding("down", "focus_next", "Focus next", show=False, priority=True),
    ]

    CSS = """
    .step-body { padding: 1 2; }
    .section-title { text-style: bold; color: $text-muted; margin: 1 0 0 0; }
    .field-hint { color: $text-muted; margin: 0 0 0 0; }
    .nav-bar { height: 3; padding: 0 2; dock: bottom; }
    """

    def __init__(self, fields: list[InputField], **kwargs) -> None:
        super().__init__(**kwargs)
        self._fields = fields

    def compose(self) -> ComposeResult:
        yield Header()
        with _FormScroll(classes="step-body", can_focus=False):
            current_group = None
            for field in self._fields:
                # Group separator
                if field.group and field.group != current_group:
                    if current_group is not None:
                        yield Rule()
                    yield Label(field.group.upper(), classes="section-title")
                    current_group = field.group

                if field.type == "multi_choice":
                    yield from self._compose_multi_choice(field)
                elif field.type == "choice":
                    yield from self._compose_choice(field)
                elif field.type == "bool":
                    yield from self._compose_bool(field)
                elif field.type == "password":
                    yield from self._compose_password(field)
                elif field.type == "list":
                    yield from self._compose_list(field)
                elif field.type == "int":
                    yield from self._compose_int(field)
                else:
                    yield from self._compose_str(field)

        with Horizontal(classes="nav-bar"):
            yield Button("Submit", variant="primary", id="submit")
        yield Footer()

    # ── Field renderers ──────────────────────────────────────────

    def _compose_multi_choice(self, field: InputField) -> ComposeResult:
        """Render multi_choice as a group of checkboxes.

        Choices can be dicts with keys: name, display_name, description,
        group, required. Required items are checked and disabled.
        """
        if not field.choices:
            return

        # Determine which items are pre-selected (default is a set/list of names)
        defaults: set[str] = set()
        if isinstance(field.default, (list, set)):
            defaults = set(field.default)

        current_choice_group = None
        for choice in field.choices:
            if isinstance(choice, dict):
                name = choice["name"]
                display = choice.get("display_name", name)
                desc = choice.get("description", "")
                group = choice.get("group", "")
                required = choice.get("required", False)

                if group and group != current_choice_group:
                    yield Label(group.upper(), classes="section-title")
                    if group == "required":
                        yield Label("[dim]Always included in your stack[/]")
                    current_choice_group = group

                label = f"{display}  [dim]{desc}[/]" if desc else display
                checked = required or name in defaults
                cb = Checkbox(label, value=checked, id=f"{_widget_id(field.key)}-{name}")
                if required:
                    cb.disabled = True
                yield cb
            else:
                # Simple string choice
                checked = str(choice) in defaults
                yield Checkbox(
                    str(choice),
                    value=checked,
                    id=f"{_widget_id(field.key)}-{choice}",
                )

    def _compose_choice(self, field: InputField) -> ComposeResult:
        yield Label(field.name)
        options = [(str(c), c) for c in (field.choices or [])]
        default = field.default
        if default and default not in [c for _, c in options]:
            options = [(str(default), default)] + options
        yield Select(options, value=default, allow_blank=False, id=_widget_id(field.key))
        if field.description:
            yield Label(f"[dim]{field.description}[/]", classes="field-hint")

    def _compose_bool(self, field: InputField) -> ComposeResult:
        yield Checkbox(
            field.name,
            value=bool(field.default),
            id=_widget_id(field.key),
        )
        if field.description:
            yield Label(f"[dim]{field.description}[/]", classes="field-hint")

    def _compose_password(self, field: InputField) -> ComposeResult:
        yield Label(field.name)
        yield Input(
            value=str(field.default or ""),
            password=True,
            id=_widget_id(field.key),
        )
        if field.description:
            yield Label(f"[dim]{field.description}[/]", classes="field-hint")

    def _compose_list(self, field: InputField) -> ComposeResult:
        yield Label(field.name)
        val = field.default
        if isinstance(val, list):
            val = ", ".join(str(v) for v in val)
        yield Input(value=str(val or ""), id=_widget_id(field.key))
        if field.description:
            yield Label(f"[dim]{field.description}[/]", classes="field-hint")

    def _compose_int(self, field: InputField) -> ComposeResult:
        yield Label(field.name)
        yield Input(value=str(field.default or 0), id=_widget_id(field.key))
        if field.description:
            yield Label(f"[dim]{field.description}[/]", classes="field-hint")

    def _compose_str(self, field: InputField) -> ComposeResult:
        yield Label(field.name)
        yield Input(value=str(field.default or ""), id=_widget_id(field.key))
        if field.description:
            yield Label(f"[dim]{field.description}[/]", classes="field-hint")

    # ── Collection ───────────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "submit":
            self.dismiss(self._collect())

    def _collect(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for field in self._fields:
            if field.type == "multi_choice":
                result[field.key] = self._collect_multi_choice(field)
            elif field.type == "choice":
                widget = self.query_one(f"#{_widget_id(field.key)}", Select)
                result[field.key] = widget.value
            elif field.type == "bool":
                widget = self.query_one(f"#{_widget_id(field.key)}", Checkbox)
                result[field.key] = widget.value
            elif field.type == "list":
                widget = self.query_one(f"#{_widget_id(field.key)}", Input)
                result[field.key] = [
                    x.strip() for x in widget.value.split(",") if x.strip()
                ]
            elif field.type == "int":
                widget = self.query_one(f"#{_widget_id(field.key)}", Input)
                try:
                    result[field.key] = int(widget.value)
                except ValueError:
                    result[field.key] = 0
            else:
                # str, password
                widget = self.query_one(f"#{_widget_id(field.key)}", Input)
                result[field.key] = widget.value
        return result

    def _collect_multi_choice(self, field: InputField) -> set[str]:
        selected: set[str] = set()
        if not field.choices:
            return selected
        for choice in field.choices:
            name = choice["name"] if isinstance(choice, dict) else str(choice)
            try:
                cb = self.query_one(f"#{_widget_id(field.key)}-{name}", Checkbox)
                if cb.value:
                    selected.add(name)
            except Exception:
                pass
        return selected


# ── ExecutionScreen ──────────────────────────────────────────────────


class ExecutionScreen(Screen):
    """Shows log output and a progress bar during step execution."""

    CSS = """
    .step-body { padding: 1 2; }
    .nav-bar { height: 3; padding: 0 2; dock: bottom; }
    #exec-log { height: 1fr; }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(classes="step-body"):
            yield ProgressBar(total=100, show_eta=False, id="exec-progress")
            yield Log(id="exec-log")
        with Horizontal(classes="nav-bar"):
            btn = Button("Exit", id="exit-btn")
            btn.disabled = True
            yield btn
        yield Footer()

    def write_log(self, msg: str) -> None:
        try:
            log = self.query_one("#exec-log", Log)
            log.write_line(msg)
        except Exception:
            pass

    def set_progress(self, value: float) -> None:
        try:
            bar = self.query_one("#exec-progress", ProgressBar)
            bar.update(progress=value)
        except Exception:
            pass

    def enable_exit(self) -> None:
        try:
            btn = self.query_one("#exit-btn", Button)
            btn.disabled = False
        except Exception:
            pass

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "exit-btn":
            self.app.exit()


# ── TextualAdapter ───────────────────────────────────────────────────


class TextualAdapter(RunnerAdapter):
    """Bridges FlowRunner with Textual TUI.

    - collect_inputs() blocks the worker thread until the user submits a screen.
    - on_event() updates the ExecutionScreen from the worker thread.
    """

    def __init__(self, app: ComposarrApp) -> None:
        self._app = app
        self._exec_screen: ExecutionScreen | None = None
        self._step_count: int = 0
        self._steps_done: int = 0

    def set_step_count(self, count: int) -> None:
        self._step_count = count

    def collect_inputs(self, fields: list[InputField]) -> dict[str, Any]:
        screen = InputScreen(fields)
        result = self._app.call_from_thread(self._app.push_screen_wait, screen)
        return result

    def on_event(self, event: FlowEvent) -> None:
        if isinstance(event, StepStarted):
            self._ensure_exec_screen()
            self._app.call_from_thread(
                self._exec_screen.write_log,
                f"--- {event.step_name} ---",
            )
        elif isinstance(event, StepProgress):
            self._ensure_exec_screen()
            msg = event.message
            if event.detail:
                msg += f" ({event.detail})"
            self._app.call_from_thread(self._exec_screen.write_log, msg)
        elif isinstance(event, StepCompleted):
            self._steps_done += 1
            if self._exec_screen and self._step_count > 0:
                pct = (self._steps_done / self._step_count) * 100
                self._app.call_from_thread(self._exec_screen.set_progress, pct)
            self._app.call_from_thread(
                self._exec_screen.write_log,
                f"Completed: {event.step_name}",
            )
        elif isinstance(event, StepSkipped):
            self._ensure_exec_screen()
            reason = f" ({event.reason})" if event.reason else ""
            self._app.call_from_thread(
                self._exec_screen.write_log,
                f"Skipped: {event.step_name}{reason}",
            )
        elif isinstance(event, StepError):
            self._ensure_exec_screen()
            prefix = "ERROR" if not event.recoverable else "WARNING"
            self._app.call_from_thread(
                self._exec_screen.write_log,
                f"{prefix}: [{event.step_name}] {event.error}",
            )

    def finish(self) -> None:
        self._ensure_exec_screen()
        self._app.call_from_thread(self._exec_screen.write_log, "")
        self._app.call_from_thread(self._exec_screen.write_log, "=" * 40)
        self._app.call_from_thread(self._exec_screen.write_log, "Done!")
        self._app.call_from_thread(self._exec_screen.set_progress, 100)
        self._app.call_from_thread(self._exec_screen.enable_exit)

    def _ensure_exec_screen(self) -> None:
        if self._exec_screen is None:
            self._exec_screen = ExecutionScreen()
            self._app.call_from_thread(self._app.push_screen, self._exec_screen)


# ── App ──────────────────────────────────────────────────────────────


class ComposarrApp(App):
    TITLE = "composarr"
    SUB_TITLE = "Media server stack setup wizard"

    CSS = """
    Screen { background: $surface; }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, output_dir: Path):
        super().__init__()
        self.output_dir = output_dir

    def on_mount(self) -> None:
        self._run_flow()

    @work(thread=True)
    def _run_flow(self) -> None:
        from flow.core import FlowRunner

        mode = detect_mode(self.output_dir)
        if mode == Mode.COMPOSE:
            flow = compose_flow()
        elif mode == Mode.SETUP:
            flow = setup_flow(self.output_dir)
        else:
            flow = sync_flow(self.output_dir)

        adapter = TextualAdapter(self)
        adapter.set_step_count(len(flow.steps))

        runner = FlowRunner(adapter)
        runner.run(flow, self.output_dir)

        adapter.finish()
