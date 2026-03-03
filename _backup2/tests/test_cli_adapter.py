"""Tests for the questionary CLI adapter."""

from unittest.mock import patch

from flow.core import (
    InputField,
    RunnerAdapter,
    StepCompleted,
    StepError,
    StepProgress,
    StepSkipped,
    StepStarted,
)
from ui.cli import CliAdapter


class TestCliAdapterInterface:
    def test_implements_runner_adapter(self):
        adapter = CliAdapter()
        assert isinstance(adapter, RunnerAdapter)


class TestOnEvent:
    def test_step_started(self, capsys):
        adapter = CliAdapter()
        adapter.on_event(StepStarted("my_step"))
        assert "--- my_step ---" in capsys.readouterr().out

    def test_step_progress(self, capsys):
        adapter = CliAdapter()
        adapter.on_event(StepProgress("Doing stuff"))
        assert "Doing stuff" in capsys.readouterr().out

    def test_step_progress_with_detail(self, capsys):
        adapter = CliAdapter()
        adapter.on_event(StepProgress("Doing stuff", detail="extra info"))
        out = capsys.readouterr().out
        assert "Doing stuff" in out
        assert "extra info" in out

    def test_step_completed(self, capsys):
        adapter = CliAdapter()
        adapter.on_event(StepCompleted("my_step"))
        assert "Done: my_step" in capsys.readouterr().out

    def test_step_skipped(self, capsys):
        adapter = CliAdapter()
        adapter.on_event(StepSkipped("my_step", reason="not needed"))
        out = capsys.readouterr().out
        assert "Skipped: my_step" in out
        assert "not needed" in out

    def test_step_skipped_no_reason(self, capsys):
        adapter = CliAdapter()
        adapter.on_event(StepSkipped("my_step"))
        out = capsys.readouterr().out
        assert "Skipped: my_step" in out
        assert "()" not in out

    def test_step_error_recoverable(self, capsys):
        adapter = CliAdapter()
        adapter.on_event(StepError("my_step", "something broke", recoverable=True))
        out = capsys.readouterr().out
        assert "WARNING" in out
        assert "something broke" in out

    def test_step_error_fatal(self, capsys):
        adapter = CliAdapter()
        adapter.on_event(StepError("my_step", "fatal error", recoverable=False))
        out = capsys.readouterr().out
        assert "ERROR" in out
        assert "fatal error" in out


class TestCollectInputs:
    @patch("ui.cli.questionary")
    def test_str_field(self, mock_q):
        mock_q.text.return_value.ask.return_value = "hello"
        adapter = CliAdapter()
        fields = [InputField(key="name", type="str", name="Your name", default="")]
        result = adapter.collect_inputs(fields)
        assert result == {"name": "hello"}
        mock_q.text.assert_called_once_with("Your name", default="")

    @patch("ui.cli.questionary")
    def test_password_field(self, mock_q):
        mock_q.password.return_value.ask.return_value = "secret"
        adapter = CliAdapter()
        fields = [InputField(key="pw", type="password", name="Password")]
        result = adapter.collect_inputs(fields)
        assert result == {"pw": "secret"}
        mock_q.password.assert_called_once_with("Password")

    @patch("ui.cli.questionary")
    def test_int_field(self, mock_q):
        mock_q.text.return_value.ask.return_value = "42"
        adapter = CliAdapter()
        fields = [InputField(key="port", type="int", name="Port", default=8080)]
        result = adapter.collect_inputs(fields)
        assert result == {"port": 42}

    @patch("ui.cli.questionary")
    def test_int_field_invalid(self, mock_q):
        mock_q.text.return_value.ask.return_value = "not_a_number"
        adapter = CliAdapter()
        fields = [InputField(key="port", type="int", name="Port", default=8080)]
        result = adapter.collect_inputs(fields)
        assert result == {"port": 0}

    @patch("ui.cli.questionary")
    def test_bool_field(self, mock_q):
        mock_q.confirm.return_value.ask.return_value = True
        adapter = CliAdapter()
        fields = [InputField(key="ok", type="bool", name="Continue?", default=False)]
        result = adapter.collect_inputs(fields)
        assert result == {"ok": True}
        mock_q.confirm.assert_called_once_with("Continue?", default=False)

    @patch("ui.cli.questionary")
    def test_list_field(self, mock_q):
        mock_q.text.return_value.ask.return_value = "a, b, c"
        adapter = CliAdapter()
        fields = [
            InputField(
                key="tags", type="list", name="Tags", default=["x", "y"]
            )
        ]
        result = adapter.collect_inputs(fields)
        assert result == {"tags": ["a", "b", "c"]}

    @patch("ui.cli.questionary")
    def test_list_field_empty(self, mock_q):
        mock_q.text.return_value.ask.return_value = ""
        adapter = CliAdapter()
        fields = [InputField(key="tags", type="list", name="Tags")]
        result = adapter.collect_inputs(fields)
        assert result == {"tags": []}

    @patch("ui.cli.questionary")
    def test_choice_field(self, mock_q):
        mock_q.select.return_value.ask.return_value = "opt_b"
        adapter = CliAdapter()
        fields = [
            InputField(
                key="tz",
                type="choice",
                name="Timezone",
                choices=["opt_a", "opt_b", "opt_c"],
                default="opt_a",
            )
        ]
        result = adapter.collect_inputs(fields)
        assert result == {"tz": "opt_b"}

    @patch("ui.cli.questionary")
    def test_multi_choice_field(self, mock_q):
        mock_q.checkbox.return_value.ask.return_value = ["sonarr", "radarr"]
        adapter = CliAdapter()
        fields = [
            InputField(
                key="services",
                type="multi_choice",
                name="Services",
                choices=[
                    {"name": "sonarr", "display_name": "Sonarr", "description": "TV"},
                    {"name": "radarr", "display_name": "Radarr", "description": "Movies"},
                    {
                        "name": "prowlarr",
                        "display_name": "Prowlarr",
                        "description": "Indexer",
                        "required": True,
                    },
                ],
                default={"sonarr"},
            )
        ]
        result = adapter.collect_inputs(fields)
        # prowlarr is required, so always included
        assert result == {"services": {"sonarr", "radarr", "prowlarr"}}

    @patch("ui.cli.questionary")
    def test_multi_choice_none_response(self, mock_q):
        """When user cancels (Ctrl+C), questionary returns None."""
        mock_q.checkbox.return_value.ask.return_value = None
        adapter = CliAdapter()
        fields = [
            InputField(
                key="svcs",
                type="multi_choice",
                name="Services",
                choices=["a", "b"],
            )
        ]
        result = adapter.collect_inputs(fields)
        assert result == {"svcs": set()}

