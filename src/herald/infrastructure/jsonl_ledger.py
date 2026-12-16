"""The ledger as a JSON Lines file, one hash-chained event per line."""

import json
from pathlib import Path

from herald.application.interfaces.ledger_interface import LedgerInterface
from herald.domain.ledger import EventKind, LedgerChain, LedgerEvent


class JsonlLedger(LedgerInterface):
    """Appends to ``ledger/events.jsonl``; it never rewrites a line."""

    def __init__(self, path: Path) -> None:
        """Remember the file; it is created on the first append."""
        self._path = path
        self._chain = LedgerChain()

    def append(
        self,
        kind: EventKind,
        post_id: str,
        channel: str,
        at: int,
        remote_id: str | None = None,
        detail: str = "",
    ) -> LedgerEvent:
        """Record one event, linking it to the one before."""
        entries = self._entries()
        previous = entries[-1][1] if entries else self._chain.GENESIS
        event = LedgerEvent(len(entries) + 1, kind, post_id, channel, at, remote_id, detail)
        link = self._chain.link(previous, event)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"event": json.loads(event.canonical()), "link": link}) + "\n")
        return event

    def events(self) -> list[LedgerEvent]:
        """Return every event in order."""
        return [event for event, _ in self._entries()]

    def verify(self) -> list[str]:
        """Check the whole chain."""
        return self._chain.verify(self._entries())

    def _entries(self) -> list[tuple[LedgerEvent, str]]:
        if not self._path.exists():
            return []
        entries: list[tuple[LedgerEvent, str]] = []
        for line in self._path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            raw = row["event"]
            raw["kind"] = EventKind(raw["kind"])
            entries.append((LedgerEvent(**raw), row["link"]))
        return entries
