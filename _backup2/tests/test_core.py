"""Tests for flow.core — FlowContext, Step, FlowRunner."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest

from flow.core import (
    Event,
    Flow,
    FlowContext,
    FlowRunner,
    InputField,
    RunnerAdapter,
    Step,
    StepCompleted,
    StepError,
    StepProgress,
    StepSkipped,
    StepStarted,
)


# ---------------------------------------------------------------------------
# TestFlowContext
# ---------------------------------------------------------------------------


class TestFlowContext:
    def test_set_and_get(self, tmp_output_dir: Path) -> None:
        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("key", "value")
        assert ctx.get("key") == "value"

    def test_get_missing_raises_key_error(self, tmp_output_dir: Path) -> None:
        ctx = FlowContext(output_dir=tmp_output_dir)
        with pytest.raises(KeyError):
            ctx.get("missing")

    def test_has_returns_true_for_existing_key(self, tmp_output_dir: Path) -> None:
        ctx = FlowContext(output_dir=tmp_output_dir)
        ctx.set("present", 42)
        assert ctx.has("present") is True

    def test_has_returns_false_for_missing_key(self, tmp_output_dir: Path) -> None:
        ctx = FlowContext(output_dir=tmp_output_dir)
        assert ctx.has("absent") is False


# ---------------------------------------------------------------------------
# Stubs
# ---------------------------------------------------------------------------


class _RecordingAdapter(RunnerAdapter):
    """Records every event and returns preset input values."""

    def __init__(self, preset_inputs: dict[str, Any] | None = None) -> None:
        self.events: list[Event] = []
        self._preset_inputs = preset_inputs or {}

    def collect_inputs(self, fields: list[InputField]) -> dict[str, Any]:
        return self._preset_inputs

    def on_event(self, event: Event) -> None:
        self.events.append(event)


class _NoopStep(Step):
    name = "noop"
    description = "Does nothing useful"

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        yield StepProgress("working")


class _InputStep(Step):
    name = "input_step"
    description = "Asks for a color"

    def inputs(self, ctx: FlowContext) -> list[InputField]:
        return [InputField(key="color", type="str", name="Favorite color")]

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        yield StepProgress(f"color is {ctx.get('color')}")


class _SkippableStep(Step):
    name = "skippable"
    description = "Skipped when flag is set"

    def skip_if(self, ctx: FlowContext) -> str | None:
        if ctx.has("skip_me"):
            return "skip_me flag is set"
        return None

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        yield StepProgress("should not see this")


class _FailingStep(Step):
    name = "failing"
    description = "Always raises"

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        raise RuntimeError("boom")
        yield  # noqa: unreachable — makes this a generator


class _RecoverableErrorStep(Step):
    name = "recoverable"
    description = "Yields a recoverable error then continues"

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        yield StepError(self.name, "hiccup", recoverable=True)
        yield StepProgress("recovered")


class _FatalErrorStep(Step):
    name = "fatal"
    description = "Yields a fatal error"

    def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
        yield StepError(self.name, "kaboom", recoverable=False)
        yield StepProgress("should not reach this")


# ---------------------------------------------------------------------------
# TestFlowRunner
# ---------------------------------------------------------------------------


class TestFlowRunner:
    def test_runs_steps_in_order(self, tmp_output_dir: Path) -> None:
        adapter = _RecordingAdapter()
        runner = FlowRunner(adapter)
        flow = Flow(name="test", description="test flow", steps=[_NoopStep()])

        runner.run(flow, tmp_output_dir)

        assert len(adapter.events) == 3
        assert isinstance(adapter.events[0], StepStarted)
        assert adapter.events[0].step_name == "noop"
        assert isinstance(adapter.events[1], StepProgress)
        assert adapter.events[1].message == "working"
        assert isinstance(adapter.events[2], StepCompleted)
        assert adapter.events[2].step_name == "noop"

    def test_collects_inputs_before_execute(self, tmp_output_dir: Path) -> None:
        adapter = _RecordingAdapter(preset_inputs={"color": "blue"})
        runner = FlowRunner(adapter)
        flow = Flow(name="test", description="test flow", steps=[_InputStep()])

        ctx = runner.run(flow, tmp_output_dir)

        assert ctx.get("color") == "blue"
        # The progress event should contain the collected value.
        progress_events = [e for e in adapter.events if isinstance(e, StepProgress)]
        assert any("blue" in e.message for e in progress_events)

    def test_skips_step_when_skip_if_returns_reason(self, tmp_output_dir: Path) -> None:
        adapter = _RecordingAdapter()
        runner = FlowRunner(adapter)
        flow = Flow(
            name="test",
            description="test flow",
            steps=[_SkippableStep()],
        )

        # Pre-seed the context by running a helper flow first that sets the flag.
        # Instead, we run a two-step flow: first step sets the flag, then skippable.
        class _SetFlag(Step):
            name = "set_flag"
            description = "Sets skip_me"

            def execute(self, ctx: FlowContext) -> Generator[Event, None, None]:
                ctx.set("skip_me", True)
                yield StepProgress("flag set")

        flow = Flow(
            name="test",
            description="test flow",
            steps=[_SetFlag(), _SkippableStep()],
        )

        runner.run(flow, tmp_output_dir)

        skip_events = [e for e in adapter.events if isinstance(e, StepSkipped)]
        assert len(skip_events) == 1
        assert skip_events[0].step_name == "skippable"
        assert "skip_me" in skip_events[0].reason

    def test_exception_emits_fatal_error_and_stops(self, tmp_output_dir: Path) -> None:
        adapter = _RecordingAdapter()
        runner = FlowRunner(adapter)
        flow = Flow(
            name="test",
            description="test flow",
            steps=[_FailingStep(), _NoopStep()],
        )

        runner.run(flow, tmp_output_dir)

        # Should see Started for failing step, then StepError, but NOT any noop events.
        assert isinstance(adapter.events[0], StepStarted)
        assert adapter.events[0].step_name == "failing"
        assert isinstance(adapter.events[1], StepError)
        assert adapter.events[1].error == "boom"
        assert adapter.events[1].recoverable is False
        # The noop step should never have run.
        noop_events = [e for e in adapter.events if getattr(e, "step_name", None) == "noop"]
        assert len(noop_events) == 0

    def test_recoverable_error_continues(self, tmp_output_dir: Path) -> None:
        adapter = _RecordingAdapter()
        runner = FlowRunner(adapter)
        flow = Flow(
            name="test",
            description="test flow",
            steps=[_RecoverableErrorStep()],
        )

        runner.run(flow, tmp_output_dir)

        # Should see: Started, StepError(recoverable), StepProgress("recovered"), Completed
        assert isinstance(adapter.events[0], StepStarted)
        assert isinstance(adapter.events[1], StepError)
        assert adapter.events[1].recoverable is True
        assert isinstance(adapter.events[2], StepProgress)
        assert adapter.events[2].message == "recovered"
        assert isinstance(adapter.events[3], StepCompleted)

    def test_fatal_error_stops_flow(self, tmp_output_dir: Path) -> None:
        adapter = _RecordingAdapter()
        runner = FlowRunner(adapter)
        flow = Flow(
            name="test",
            description="test flow",
            steps=[_FatalErrorStep(), _NoopStep()],
        )

        runner.run(flow, tmp_output_dir)

        # Should see: Started, StepError(fatal). No Completed, no noop events.
        assert isinstance(adapter.events[0], StepStarted)
        assert isinstance(adapter.events[1], StepError)
        assert adapter.events[1].recoverable is False
        # No Completed event for the fatal step.
        completed_events = [e for e in adapter.events if isinstance(e, StepCompleted)]
        assert len(completed_events) == 0
        # Noop step never ran.
        noop_events = [e for e in adapter.events if getattr(e, "step_name", None) == "noop"]
        assert len(noop_events) == 0
