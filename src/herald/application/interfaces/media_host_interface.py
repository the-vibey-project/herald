"""The port that puts an image or video at a public URL (Instagram fetches media by URL)."""

from abc import ABC, abstractmethod


class MediaHostInterface(ABC):
    """Stores media where the public internet can read it."""

    @abstractmethod
    def upload(self, key: str, data: bytes, content_type: str) -> str:
        """Store ``data`` under ``key`` (overwriting any earlier upload) and return its URL."""

    @abstractmethod
    def remove(self, key: str) -> None:
        """Delete ``key``; deleting what is not there is not an error."""
