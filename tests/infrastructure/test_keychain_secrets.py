from collections.abc import Sequence

from herald.infrastructure.env_secrets import EnvSecrets
from herald.infrastructure.keychain_secrets import KeychainSecrets, run_security


class Runner:
    def __init__(self, code: int = 0, out: str = "from-keychain\n") -> None:
        self.result = (code, out)
        self.calls: list[list[str]] = []

    def __call__(self, command: Sequence[str]) -> tuple[int, str]:
        self.calls.append(list(command))
        return self.result


def test_the_environment_wins_and_the_keychain_is_not_asked() -> None:
    runner = Runner()
    secrets = KeychainSecrets(EnvSecrets({"HERALD_BLUESKY_HANDLE": "env-handle"}), runner)
    assert secrets.get("BLUESKY_HANDLE") == "env-handle" and runner.calls == []


def test_a_missing_variable_falls_back_to_the_herald_service_in_the_keychain() -> None:
    runner = Runner()
    assert KeychainSecrets(EnvSecrets({}), runner).get("R2_BUCKET") == "from-keychain"
    assert runner.calls == [
        ["security", "find-generic-password", "-s", "herald", "-a", "R2_BUCKET", "-w"]
    ]


def test_a_name_the_keychain_does_not_have_is_none() -> None:
    assert KeychainSecrets(EnvSecrets({}), Runner(44, "")).get("X") is None
    assert KeychainSecrets(EnvSecrets({}), Runner(0, "\n")).get("X") is None


def test_run_security_returns_the_exit_code_and_output() -> None:
    assert run_security(["true"]) == (0, "")
    assert run_security(["false"])[0] == 1
