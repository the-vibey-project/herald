"""The append-only ledger of every attempt and result, as a hash chain (ADR 0004).

The chain lives here, not in ``vibey_bootstrap.audit``, for the reason vibey's own ledger
gives: ``domain/`` may not import ``vibey_bootstrap`` (a capability gap, per ADR 0002), and
this chain must be recomputable from rows that already exist.
"""

import hashlib
import json
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

SECONDS_PER_DAY = 86_400
#: A post that has failed this many times stops being retried and goes to the digest.
MAX_FAILURES = 3


class EventKind(StrEnum):
    """What a ledger event records."""

    ATTEMPT = "attempt"
    PUBLISHED = "published"
    FAILED = "failed"
    DRAFTED = "drafted"
    APPROVED = "approved"  # no longer written (ADR 0017); old ones stay in the chain
    METRICS = "metrics"


#: Events that say something about a post without being the outcome of an attempt.
NOT_A_RESULT = frozenset({EventKind.APPROVED, EventKind.METRICS})


@dataclass(frozen=True, slots=True)
class LedgerEvent:
    """One recorded fact."""

    seq: int
    kind: EventKind
    post_id: str
    channel: str
    at: int
    remote_id: str | None
    detail: str

    def canonical(self) -> str:
        """Return the exact text that is hashed into the chain."""
        return json.dumps(
            {
                "seq": self.seq,
                "kind": self.kind.value,
                "post_id": self.post_id,
                "channel": self.channel,
                "at": self.at,
                "remote_id": self.remote_id,
                "detail": self.detail,
            },
            sort_keys=True,
            separators=(",", ":"),
        )


class LedgerChain:
    """Links events so that changing, removing or reordering any of them is visible."""

    GENESIS = hashlib.sha256(b"herald-ledger-v1").hexdigest()

    def link(self, previous: str, event: LedgerEvent) -> str:
        """Return the link for ``event`` following ``previous``."""
        return hashlib.sha256((previous + event.canonical()).encode()).hexdigest()

    def verify(self, entries: Sequence[tuple[LedgerEvent, str]]) -> list[str]:
        """Return every problem found in ``(event, recorded_link)`` pairs; empty means intact."""
        problems: list[str] = []
        previous = self.GENESIS
        for index, (event, recorded) in enumerate(entries, start=1):
            if event.seq != index:
                problems.append(f"event {index}: expected seq {index}, found {event.seq}")
            if self.link(previous, event) != recorded:
                problems.append(f"event {index}: link does not match its content")
            previous = recorded
        return problems


class LedgerView:
    """Answers questions about the ledger's events (what is done, dangling, dead, posted today)."""

    def __init__(self, events: Sequence[LedgerEvent]) -> None:
        """Index the events once."""
        self._finished = {
            e.post_id for e in events if e.kind in (EventKind.PUBLISHED, EventKind.DRAFTED)
        }
        self._last_posted: dict[str, int] = {}
        for event in events:
            if event.kind in (EventKind.PUBLISHED, EventKind.DRAFTED):
                self._last_posted[event.channel] = max(
                    event.at, self._last_posted.get(event.channel, 0)
                )
        self._failures = Counter(e.post_id for e in events if e.kind is EventKind.FAILED)
        self._published_per_day = Counter(
            (e.at // SECONDS_PER_DAY, e.channel) for e in events if e.kind is EventKind.PUBLISHED
        )
        self._dangling: set[str] = set()
        for event in events:
            if event.kind is EventKind.ATTEMPT:
                self._dangling.add(event.post_id)
            elif event.kind not in NOT_A_RESULT:  # only a result closes an attempt
                self._dangling.discard(event.post_id)

    def is_finished(self, post_id: str) -> bool:
        """Return whether the post was published or drafted."""
        return post_id in self._finished

    def last_posted(self, channel: str) -> int | None:
        """Return when ``channel`` last published or drafted a post, or ``None`` if never."""
        return self._last_posted.get(channel)

    def is_dangling(self, post_id: str) -> bool:
        """Return whether an attempt has no recorded result (needs reconciling)."""
        return post_id in self._dangling

    def is_dead(self, post_id: str) -> bool:
        """Return whether the post has failed too often to retry."""
        return self._failures[post_id] >= MAX_FAILURES

    def published_on(self, at: int, channel: str) -> int:
        """Return how many posts went out on ``channel`` on the UTC day containing ``at``."""
        return self._published_per_day[(at // SECONDS_PER_DAY, channel)]
