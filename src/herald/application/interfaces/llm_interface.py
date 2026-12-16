"""The port for the language model."""

from abc import ABC, abstractmethod


class LlmInterface(ABC):
    """Turns a prompt into text."""

    @abstractmethod
    def complete(self, prompt: str) -> str:
        """Return the model's reply; raise on any failure."""
