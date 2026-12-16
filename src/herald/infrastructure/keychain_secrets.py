"""Credentials from the environment first, then the macOS login Keychain (ADR 0017)."""

import subprocess  # nosec B404
from collections.abc import Callable, Sequence

from herald.application.interfaces.secrets_interface import SecretsInterface

#: Runs one command and returns ``(exit code, stdout)``.
Runner = Callable[[Sequence[str]], tuple[int, str]]
SERVICE = "herald"


def run_security(command: Sequence[str]) -> tuple[int, str]:
    """Run the macOS ``security`` tool and return ``(exit code, stdout)``.

    A module-level function because ``Runner`` is injected so tests never touch the Keychain.
    The command is built from our own constants and a credential's name, never user input.
    """
    done = subprocess.run(  # noqa: S603  # nosec B603
        command, check=False, capture_output=True, text=True, timeout=10
    )
    return done.returncode, done.stdout


class KeychainSecrets(SecretsInterface):
    """Asks ``inner`` (the environment) first; falls back to ``security find-generic-password``."""

    def __init__(self, inner: SecretsInterface, run: Runner = run_security) -> None:
        """Take the secrets to try first and (for tests) the function that runs ``security``."""
        self._inner = inner
        self._run = run

    def get(self, name: str) -> str | None:
        """Return the value; a name missing from both places, or an empty value, is ``None``."""
        found = self._inner.get(name)
        if found:
            return found
        code, out = self._run(
            ["security", "find-generic-password", "-s", SERVICE, "-a", name, "-w"]
        )
        return out.strip() or None if code == 0 else None
