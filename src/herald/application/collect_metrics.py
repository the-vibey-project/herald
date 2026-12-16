"""Read engagement for recently published posts and record it in the ledger."""

from collections.abc import Mapping
from dataclasses import dataclass

from herald.application.interfaces.clock_interface import ClockInterface
from herald.application.interfaces.ledger_interface import LedgerInterface
from herald.application.interfaces.metrics_source_interface import MetricsSourceInterface
from herald.domain.ledger import SECONDS_PER_DAY, EventKind

#: Engagement stops moving after about this long, so older posts are not asked again.
WINDOW_DAYS = 14


@dataclass(frozen=True, slots=True)
class CollectReport:
    """What a collection run did."""

    recorded: int
    unchanged: int
    errors: tuple[str, ...]


class CollectMetrics:
    """Appends a ``metrics`` event for each post whose counts have changed."""

    def __init__(
        self,
        ledger: LedgerInterface,
        sources: Mapping[str, MetricsSourceInterface],
        clock: ClockInterface,
    ) -> None:
        """Take the ledger, one source per channel that can report, and the clock."""
        self._ledger = ledger
        self._sources = sources
        self._clock = clock

    def run(self) -> CollectReport:
        """Ask each source about each post published inside the window."""
        now = self._clock.now()
        events = self._ledger.events()
        last = {e.post_id: e.detail for e in events if e.kind is EventKind.METRICS}
        recorded, unchanged, errors = 0, 0, []
        for event in events:
            fresh = now - event.at <= WINDOW_DAYS * SECONDS_PER_DAY
            source = self._sources.get(event.channel)
            if event.kind is not EventKind.PUBLISHED or not fresh or source is None:
                continue
            if event.remote_id is None:
                continue
            try:
                engagement = source.fetch(event.remote_id)
            except Exception as error:  # noqa: BLE001 - one broken source must not stop the rest
                errors.append(f"{event.channel} {event.remote_id}: {error}")
                continue
            if engagement is None or engagement.to_detail() == last.get(event.post_id):
                unchanged += 1
                continue
            self._ledger.append(
                EventKind.METRICS,
                event.post_id,
                event.channel,
                now,
                event.remote_id,
                engagement.to_detail(),
            )
            last[event.post_id] = engagement.to_detail()
            recorded += 1
        return CollectReport(recorded, unchanged, tuple(errors))
