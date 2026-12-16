"""Quotations in generated text must be found verbatim in the source (ADR 0005)."""

import re

_QUOTE = re.compile(r"“([^”]+)”|\"([^\"]+)\"")
_ELLIPSIS = re.compile(r"…|\.\.\.")
_SPACE = re.compile(r"\s+")
_WORD = re.compile(r"[a-z0-9']+")
_TRANSLATE = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "—": "-", "–": "-"})


class GroundingChecker:
    """Finds quotations and checks that the source really says them."""

    #: Shorter spans are scare quotes or titles, not quotations.
    MIN_QUOTE_CHARS = 25

    #: A run this long matching the book is a copy, whether or not it is in quotation marks.
    COPY_WORDS = 8

    def quotes(self, text: str) -> list[str]:
        """Return the quotation segments in ``text``, split at ellipses."""
        found: list[str] = []
        for match in _QUOTE.finditer(text):
            for segment in _ELLIPSIS.split(match.group(1) or match.group(2)):
                segment = segment.strip()
                if len(segment) >= self.MIN_QUOTE_CHARS:
                    found.append(segment)
        return found

    def quote_chars(self, text: str) -> int:
        """Return how many characters of source ``text`` quotes."""
        return sum(len(q) for q in self.quotes(text))

    def ungrounded(self, generated: str, source: str) -> list[str]:
        """Return the quotations in ``generated`` that ``source`` does not contain."""
        haystack = self._normalize(source)
        return [q for q in self.quotes(generated) if self._normalize(q) not in haystack]

    def unquoted_copies(self, generated: str, source: str) -> list[str]:
        """Return runs of ``COPY_WORDS``+ words lifted from ``source`` outside quotation marks.

        A model that copies without quote marks slips past the quote check and the excerpt
        budget, so overlap is measured on words, not on punctuation.
        """
        unquoted = self._words(_QUOTE.sub(" ", generated))
        source_words = self._words(source)
        n = self.COPY_WORDS
        seen = {tuple(source_words[i : i + n]) for i in range(len(source_words) - n + 1)}
        covered = [False] * len(unquoted)
        for i in range(len(unquoted) - n + 1):
            if tuple(unquoted[i : i + n]) in seen:
                covered[i : i + n] = [True] * n
        runs: list[str] = []
        current: list[str] = []
        for word, hit in zip(unquoted, covered, strict=True):
            if hit:
                current.append(word)
            elif current:
                runs.append(" ".join(current))
                current = []
        if current:
            runs.append(" ".join(current))
        return runs

    def _words(self, text: str) -> list[str]:
        return _WORD.findall(self._normalize(text))

    @staticmethod
    def _normalize(text: str) -> str:
        return _SPACE.sub(" ", text.translate(_TRANSLATE)).strip().casefold()
