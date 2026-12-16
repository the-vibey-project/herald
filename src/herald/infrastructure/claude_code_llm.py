"""The model, through the Claude Code CLI on the operator's own login (ADR 0016)."""

import os
import subprocess  # nosec B404
from collections.abc import Callable, Mapping, Sequence

from herald.application.interfaces.llm_interface import LlmInterface

#: Runs one command with ``stdin`` and returns ``(exit code, stdout, stderr)``.
Runner = Callable[[Sequence[str], str, float], tuple[int, str, str]]

SYSTEM_PROMPT = "You are a careful copywriter. Reply with only what the user asks for."
#: A per-token key would bill the operator; the CLI must fall back to the subscription login.
BILLED_KEYS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")


def run_claude(command: Sequence[str], stdin: str, timeout: float) -> tuple[int, str, str]:
    """Run the Claude Code CLI and return ``(exit code, stdout, stderr)``.

    A module-level function because ``Runner`` is injected so tests never start the CLI. The
    command is built from our own constants, the prompt travels on stdin and never in argv, and
    the child's environment has the per-token API keys removed so it cannot bill them.
    """
    clean = {k: v for k, v in os.environ.items() if k not in BILLED_KEYS}
    done = subprocess.run(  # noqa: S603  # nosec B603
        command,
        input=stdin,
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
        env=clean,
    )
    return done.returncode, done.stdout, done.stderr


class ClaudeCodeLlm(LlmInterface):
    """Calls ``claude -p`` once per prompt, with no tools, no plugins and no saved session."""

    def __init__(
        self,
        executable: str,
        model: str = "sonnet",
        run: Runner = run_claude,
        timeout: float = 300.0,
    ) -> None:
        """Take the path to ``claude``, the model alias and (for tests) the function that runs it."""
        self._command = [
            executable, "-p",
            "--model", model,
            "--tools", "",
            "--strict-mcp-config",
            "--disable-slash-commands",
            "--setting-sources", "",
            "--no-session-persistence",
            "--system-prompt", SYSTEM_PROMPT,
        ]  # fmt: skip
        self._run = run
        self._timeout = timeout

    def complete(self, prompt: str) -> str:
        """Return the model's reply; raise when the CLI fails or says nothing."""
        code, out, err = self._run(self._command, prompt, self._timeout)
        reply = out.strip()
        if code != 0 or not reply:
            raise RuntimeError(f"claude exited {code}: {(err or out).strip()[:300] or 'no output'}")
        return reply


def model_from(environ: Mapping[str, str]) -> str:
    """Return the model alias the operator chose in ``HERALD_CLAUDE_MODEL``, else ``sonnet``."""
    return environ.get("HERALD_CLAUDE_MODEL") or "sonnet"
