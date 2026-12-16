"""The port that makes the picture or video a post needs, and attaches it."""

from abc import ABC, abstractmethod

from herald.domain.post import Post


class MediaError(Exception):
    """Making the media failed in a way worth reporting (for example ffmpeg exited non-zero)."""


class MediaAttacherInterface(ABC):
    """Turns a text post into a post with media."""

    @abstractmethod
    def has_media(self, slug: str) -> bool:
        """Return whether media can be made for ``slug`` (checked before spending model time)."""

    @abstractmethod
    def attach(self, post: Post) -> Post:
        """Return ``post`` with ``media_url`` set; raise ``MediaError`` if it cannot be made."""
