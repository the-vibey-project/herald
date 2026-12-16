"""The port for the current time, so the domain never reads a clock."""

from abc import ABC, abstractmethod


class ClockInterface(ABC):
    """Tells the time."""

    @abstractmethod
    def now(self) -> int:
        """Return seconds since the epoch."""
