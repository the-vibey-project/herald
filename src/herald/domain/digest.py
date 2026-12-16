"""The daily digest: what went out, what needs hands, and what only a person can do."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from herald.domain.ledger import EventKind, LedgerEvent, LedgerView


@dataclass(frozen=True, slots=True)
class ManualTask:
    """Something no bot may do (ADR 0006): a person has to."""

    title: str
    url: str
    how: str


class DigestBuilder:
    """Renders the digest as markdown from the ledger's events."""

    def render(
        self,
        label: str,
        events: Sequence[LedgerEvent],
        tasks: Sequence[ManualTask],
        since: int,
    ) -> str:
        """Render the digest for events recorded at or after ``since``."""
        recent = [e for e in events if e.at >= since]
        view = LedgerView(events)
        published = Counter(e.channel for e in recent if e.kind is EventKind.PUBLISHED)
        lines = [f"# herald digest, {label}", "", "## Published", ""]
        lines += [f"- {c}: {n}" for c, n in sorted(published.items())] or ["- nothing"]
        lines += ["", "## Drafts to post by hand", ""]
        drafts = [e for e in recent if e.kind is EventKind.DRAFTED]
        for draft in drafts:
            lines += [f"### {draft.channel}", "", draft.detail, ""]
        if not drafts:
            lines.append("- none")
        lines += ["", "## Needs attention", ""]
        attention = self._attention(recent, view)
        lines += attention or ["- nothing"]
        lines += ["", "## To do by hand (no automation allowed)", ""]
        lines += [f"- [{t.title}]({t.url}): {t.how}" for t in tasks] or ["- none"]
        return "\n".join(lines) + "\n"

    @staticmethod
    def _attention(recent: Sequence[LedgerEvent], view: LedgerView) -> list[str]:
        seen: set[str] = set()
        items: list[str] = []
        for event in recent:
            if event.post_id in seen:
                continue
            if view.is_dead(event.post_id):
                items.append(f"- {event.channel} {event.post_id}: failed too often, giving up")
            elif view.is_dangling(event.post_id):
                items.append(
                    f"- {event.channel} {event.post_id}: attempt has no result, check the channel"
                )
            else:
                continue
            seen.add(event.post_id)
        return items
