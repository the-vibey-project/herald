"""A post waiting in the queue."""

import hashlib
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Post:
    """One piece of text for one channel, due at one instant (seconds since the epoch)."""

    channel: str
    product_slug: str
    angle: str
    text: str
    link: str
    due_at: int
    media_url: str | None = None

    def post_id(self) -> str:
        """Return a stable id from what makes the post unique, so a duplicate is detectable."""
        digest = hashlib.sha256(f"{self.channel}\n{self.text}\n{self.link}".encode())
        return digest.hexdigest()[:16]
