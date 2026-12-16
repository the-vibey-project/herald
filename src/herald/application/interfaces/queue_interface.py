"""The port for the queue of posts waiting to go out."""

from abc import ABC, abstractmethod

from herald.domain.post import Post


class QueueInterface(ABC):
    """Holds posts until their slot."""

    @abstractmethod
    def enqueue(self, post: Post) -> None:
        """Add a post; adding the same post twice changes nothing."""

    @abstractmethod
    def due(self, now: int) -> list[Post]:
        """Return the posts whose time has come, oldest first."""

    @abstractmethod
    def all(self) -> list[Post]:
        """Return every post, due or not."""
