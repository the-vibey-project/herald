"""The port for credentials: they come from the environment or Actions secrets, never the repo."""

from abc import ABC, abstractmethod


class SecretsInterface(ABC):
    """Looks up a credential by name."""

    @abstractmethod
    def get(self, name: str) -> str | None:
        """Return the secret, or ``None`` when it is not set."""
