"""The port for the append-only ledger."""

from abc import ABC, abstractmethod

from herald.domain.ledger import EventKind, LedgerEvent


class LedgerInterface(ABC):
    """Records facts and never rewrites them."""

    @abstractmethod
    def append(
        self,
        kind: EventKind,
        post_id: str,
        channel: str,
        at: int,
        remote_id: str | None = None,
        detail: str = "",
    ) -> LedgerEvent:
        """Record one event and return it."""

    @abstractmethod
    def events(self) -> list[LedgerEvent]:
        """Return every event in order."""

    @abstractmethod
    def verify(self) -> list[str]:
        """Return the problems found in the chain; empty means intact."""
