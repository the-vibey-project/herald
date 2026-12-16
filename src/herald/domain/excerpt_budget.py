"""The KDP Select excerpt budget: at most a tenth of a book appears outside Amazon (ADR 0003)."""

from dataclasses import dataclass

#: KDP help topic GD9PMU58BV24QFZ7 allows up to 10% of an ebook elsewhere as a sample.
MAX_FRACTION_PERCENT = 10


@dataclass(frozen=True, slots=True)
class ExcerptBudget:
    """How much of one book may still be quoted, counted in characters."""

    book_chars: int
    used_chars: int

    def limit_chars(self) -> int:
        """Return the most characters that may ever be quoted from this book."""
        return self.book_chars * MAX_FRACTION_PERCENT // 100

    def remaining_chars(self) -> int:
        """Return the characters still available (never negative)."""
        return max(0, self.limit_chars() - self.used_chars)

    def can_spend(self, chars: int) -> bool:
        """Return whether quoting ``chars`` more stays inside the budget."""
        return 0 <= chars <= self.remaining_chars()

    def spend(self, chars: int) -> "ExcerptBudget":
        """Return the budget after quoting ``chars``; raise if that would exceed it."""
        if not self.can_spend(chars):
            raise ValueError(
                f"excerpt of {chars} chars exceeds the {self.remaining_chars()} remaining"
            )
        return ExcerptBudget(self.book_chars, self.used_chars + chars)
