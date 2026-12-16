"""Which subject next: the one a channel has heard from least for its weight (derived)."""

from collections.abc import Mapping, Sequence
from fractions import Fraction


class BookRotation:
    """Orders subjects so none starves; heavier ones come round more often.

    Ties are what a fresh channel or a fresh run is made of, so they are broken twice: by how
    often a subject has been used on every channel, then by a starting point that moves one
    place for each post already made. Without that, every new channel began at the first book.
    """

    def order(
        self,
        slugs: Sequence[str],
        served: Mapping[str, int],
        weights: Mapping[str, int] | None = None,
        overall: Mapping[str, int] | None = None,
    ) -> list[str]:
        """Return ``slugs`` most under-served first, using posts so far divided by weight."""
        weight = weights or {}
        everywhere = overall or {}
        start = sum(everywhere.values()) % len(slugs) if slugs else 0
        turned = [*slugs[start:], *slugs[:start]]
        return sorted(
            turned,
            key=lambda slug: (
                Fraction(served.get(slug, 0), weight.get(slug, 1)),
                Fraction(everywhere.get(slug, 0), weight.get(slug, 1)),
            ),
        )
