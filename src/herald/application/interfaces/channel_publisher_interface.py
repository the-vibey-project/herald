"""The port a channel adapter implements."""

from abc import ABC, abstractmethod

from herald.domain.post import Post


class ChannelPublisherInterface(ABC):
    """Publishes a post to one channel."""

    @abstractmethod
    def publish(self, post: Post) -> str:
        """Publish and return the platform's id for it; raise on any failure."""
