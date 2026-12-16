from collections.abc import Sequence

import pytest

from herald.infrastructure.claude_code_llm import (
    SYSTEM_PROMPT,
    ClaudeCodeLlm,
    model_from,
    run_claude,
)


class Runner:
    def __init__(self, code: int = 0, out: str = "  a reply\n", err: str = "") -> None:
        self.result = (code, out, err)
        self.calls: list[tuple[list[str], str, float]] = []

    def __call__(self, command: Sequence[str], stdin: str, timeout: float) -> tuple[int, str, str]:
        self.calls.append((list(command), stdin, timeout))
        return self.result


def test_the_prompt_goes_on_stdin_and_the_reply_comes_back_trimmed() -> None:
    runner = Runner()
    assert ClaudeCodeLlm("/bin/claude", "opus", runner, 9.0).complete("write it") == "a reply"
    command, stdin, timeout = runner.calls[0]
    assert stdin == "write it" and timeout == 9.0 and "write it" not in command


def test_the_model_runs_with_no_tools_plugins_or_saved_session() -> None:
    runner = Runner()
    ClaudeCodeLlm("/bin/claude", "opus", runner).complete("p")
    command = runner.calls[0][0]
    assert command[:2] == ["/bin/claude", "-p"]
    assert command[command.index("--model") + 1] == "opus"
    assert command[command.index("--tools") + 1] == ""
    assert command[command.index("--setting-sources") + 1] == ""
    assert command[command.index("--system-prompt") + 1] == SYSTEM_PROMPT
    for flag in ("--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"):
        assert flag in command
    assert "--bare" not in command  # --bare would ignore the subscription login


def test_a_failing_cli_raises_with_what_it_said() -> None:
    with pytest.raises(RuntimeError, match="claude exited 1: usage limit reached"):
        ClaudeCodeLlm("c", run=Runner(1, "", "usage limit reached")).complete("p")


def test_an_empty_reply_is_an_error_not_an_empty_post() -> None:
    with pytest.raises(RuntimeError, match="no output"):
        ClaudeCodeLlm("c", run=Runner(0, "  \n", "")).complete("p")


def test_run_claude_pipes_stdin_and_never_passes_billed_keys(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert run_claude(["cat"], "hello", 10) == (0, "hello", "")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-secret")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "tok")
    code, out, _ = run_claude(
        ["sh", "-c", 'echo "${ANTHROPIC_API_KEY:-no}${ANTHROPIC_AUTH_TOKEN:-no}"'], "", 10
    )
    assert (code, out.strip()) == (0, "nono")


def test_the_model_alias_comes_from_the_environment_or_defaults_to_sonnet() -> None:
    assert model_from({}) == "sonnet" and model_from({"HERALD_CLAUDE_MODEL": ""}) == "sonnet"
    assert model_from({"HERALD_CLAUDE_MODEL": "opus"}) == "opus"
