"""The port that turns a line of text into a picture."""

from abc import ABC, abstractmethod


class CardRendererInterface(ABC):
    """Draws quote cards."""

    @abstractmethod
    def render(self, text: str, footer: str) -> bytes:
        """Return a JPEG of ``text`` with ``footer`` underneath."""
