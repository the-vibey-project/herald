"""Credentials from environment variables (a Mac shell, or GitHub Actions secrets)."""

from collections.abc import Mapping

from herald.application.interfaces.secrets_interface import SecretsInterface


class EnvSecrets(SecretsInterface):
    """Reads ``HERALD_<NAME>`` from a mapping, normally ``os.environ``."""

    def __init__(self, environ: Mapping[str, str]) -> None:
        """Take the mapping to read from."""
        self._environ = environ

    def get(self, name: str) -> str | None:
        """Return the value, treating an empty string as unset."""
        return self._environ.get(f"HERALD_{name}") or None
