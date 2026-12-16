"""What a post earned after it went out."""

import json
from dataclasses import asdict, dataclass


@dataclass(frozen=True, slots=True)
class Engagement:
    """Counts read back from a platform. A platform that does not report a count leaves it 0."""

    likes: int = 0
    reposts: int = 0
    replies: int = 0
    clicks: int = 0
    views: int = 0

    def to_detail(self) -> str:
        """Serialise for a ledger event's ``detail`` (stable key order, so equal means equal)."""
        return json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))

    @classmethod
    def from_detail(cls, detail: str) -> "Engagement":
        """Read back what ``to_detail`` wrote."""
        return cls(**json.loads(detail))
