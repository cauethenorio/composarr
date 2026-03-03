"""Flow control framework — core abstractions."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Generator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class FlowContext:
    """Shared state bag passed through all steps in a flow."""
    output_dir: Path
    data: dict[str, Any] = field(default_factory=dict)

    def get(self, key: str) -> Any:
        return self.data[key]

    def set(self, key: str, value: Any) -> None:
        self.data[key] = value

    def has(self, key: str) -> bool:
        return key in self.data


@dataclass
class InputField:
    """Declarative description of one user input a step needs."""
    key: str
    type: str  # "str", "int", "bool", "password", "choice", "multi_choice"
    name: str
    description: str = ""
    default: Any = None
    choices: list[Any] | None = None
    required: bool = True
    group: str = ""


@dataclass
class StepStarted:
    step_name: str

@dataclass
class StepProgress:
    message: str
    detail: str = ""

@dataclass
class StepCompleted:
    step_name: str
    result: Any = None

@dataclass
class StepSkipped:
    step_name: str
    reason: str = ""

@dataclass
class StepError:
    step_name: str
    error: str
    recoverable: bool = True

Event = StepStarted | StepProgress | StepCompleted | StepSkipped | StepError


class Step(ABC):
    """One unit of work in a flow."""
    name: str
    description: str

    def inputs(self, ctx: FlowContext) -> list[InputField]:
        return []

    def skip_if(self, ctx: FlowContext) -> str | None:
        return None

    @abstractmethod
    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        ...


@dataclass
class Flow:
    """Named, ordered sequence of steps."""
    name: str
    description: str
    steps: list[Step]


class RunnerAdapter(ABC):
    """Interface runners implement to collect inputs and handle events."""
    @abstractmethod
    def collect_inputs(self, fields: list[InputField]) -> dict[str, Any]:
        ...

    @abstractmethod
    def on_event(self, event: Event) -> None:
        ...


class FlowRunner:
    """Iterates through flow steps, delegating I/O to the adapter."""
    def __init__(self, adapter: RunnerAdapter) -> None:
        self.adapter = adapter

    def run(self, flow: Flow, output_dir: Path, ctx: FlowContext | None = None) -> FlowContext:
        if ctx is None:
            ctx = FlowContext(output_dir=output_dir)
        for step in flow.steps:
            skip_reason = step.skip_if(ctx)
            if skip_reason:
                self.adapter.on_event(StepSkipped(step.name, skip_reason))
                continue

            fields = step.inputs(ctx)
            if fields:
                values = self.adapter.collect_inputs(fields)
                for k, v in values.items():
                    ctx.set(k, v)

            self.adapter.on_event(StepStarted(step.name))
            try:
                for event in step.execute(ctx):
                    self.adapter.on_event(event)
                    if isinstance(event, StepError) and not event.recoverable:
                        return ctx
                self.adapter.on_event(StepCompleted(step.name))
            except Exception as e:
                self.adapter.on_event(
                    StepError(step.name, str(e), recoverable=False)
                )
                return ctx

        return ctx
