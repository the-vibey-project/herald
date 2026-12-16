"""The queue as one JSON file per post under ``queue/<date>/`` (git is the queue, ADR 0004)."""

import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from herald.application.interfaces.queue_interface import QueueInterface
from herald.domain.post import Post


class FileQueue(QueueInterface):
    """Posts as files, so a pull request shows exactly what will go out."""

    def __init__(self, root: Path) -> None:
        """Remember the queue folder."""
        self._root = root

    def enqueue(self, post: Post) -> None:
        """Write the post's file; the same post always lands in the same file."""
        day = datetime.fromtimestamp(post.due_at, UTC).strftime("%Y-%m-%d")
        path = self._root / day / f"{post.post_id()}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(post), indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def all(self) -> list[Post]:
        """Return every post in the queue."""
        if not self._root.exists():
            return []
        paths = self._root.rglob("*.json")
        return [Post(**json.loads(p.read_text(encoding="utf-8"))) for p in paths]

    def due(self, now: int) -> list[Post]:
        """Return the posts due by ``now``, oldest first."""
        return sorted(
            (p for p in self.all() if p.due_at <= now), key=lambda p: (p.due_at, p.post_id())
        )
