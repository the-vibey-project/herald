"""A book's text, and the tenth of it herald may quote from (ADR 0003)."""

from dataclasses import dataclass

OPENING_PERCENT = 10
_PARAGRAPH_BREAK = "\n\n"
_PROSE_STARTS = "“\"‘'"


@dataclass(frozen=True, slots=True)
class Chapter:
    """One chapter of a book."""

    title: str
    text: str


@dataclass(frozen=True, slots=True)
class BookText:
    """The whole text of a book in reading order."""

    slug: str
    chapters: tuple[Chapter, ...]

    def full_text(self) -> str:
        """Return every chapter joined by blank lines."""
        return _PARAGRAPH_BREAK.join(c.text for c in self.chapters)

    def total_chars(self) -> int:
        """Return the book's length in characters."""
        return len(self.full_text())

    def opening_text(self) -> str:
        """Return the first tenth of the book: the only part herald quotes from."""
        full = self.full_text()
        return full[: len(full) * OPENING_PERCENT // 100]

    def opening_passages(self, min_chars: int = 120, max_chars: int = 700) -> tuple[str, ...]:
        """Return the prose paragraphs that lie wholly inside the opening tenth."""
        return self._passages(len(self.full_text()) * OPENING_PERCENT // 100, min_chars, max_chars)

    def all_passages(self, min_chars: int = 120, max_chars: int = 700) -> tuple[str, ...]:
        """Return every prose paragraph: for free-to-quote text such as an MIT project's README."""
        return self._passages(len(self.full_text()), min_chars, max_chars)

    def passages_by_chapter(
        self, min_chars: int = 120, max_chars: int = 700
    ) -> tuple[tuple[str, ...], ...]:
        """Return each chapter's prose paragraphs, in reading order; chapters with none are left out."""
        groups = (
            BookText(self.slug, (chapter,)).all_passages(min_chars, max_chars)
            for chapter in self.chapters
        )
        return tuple(group for group in groups if group)

    def _passages(self, limit: int, min_chars: int, max_chars: int) -> tuple[str, ...]:
        passages: list[str] = []
        position = 0
        for paragraph in self.full_text().split(_PARAGRAPH_BREAK):
            end = position + len(paragraph)
            position = end + len(_PARAGRAPH_BREAK)
            if (
                end <= limit
                and min_chars <= len(paragraph) <= max_chars
                and (paragraph[0].isalpha() or paragraph[0] in _PROSE_STARTS)
            ):
                passages.append(paragraph)
        return tuple(passages)
