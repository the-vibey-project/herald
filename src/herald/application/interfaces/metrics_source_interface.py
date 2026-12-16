"""The port that reads engagement back from a platform."""

from abc import ABC, abstractmethod

from herald.domain.engagement import Engagement


class MetricsSourceInterface(ABC):
    """Reads what one published post has earned."""

    @abstractmethod
    def fetch(self, remote_id: str) -> Engagement | None:
        """Return the post's counts, or ``None`` if the platform no longer shows it."""
