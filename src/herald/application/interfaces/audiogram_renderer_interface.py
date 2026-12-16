"""The port that turns a cover and an audio clip into a short vertical video."""

from abc import ABC, abstractmethod
from pathlib import Path


class AudiogramRendererInterface(ABC):
    """Renders audiograms."""

    @abstractmethod
    def render(self, audio: Path, cover: Path, out: Path) -> None:
        """Write an MP4 of ``cover`` with a waveform of ``audio`` to ``out``."""
