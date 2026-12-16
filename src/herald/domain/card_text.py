"""Picks the line that goes on a quote card."""

import re

_URL = re.compile(r"https?://\S+")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


class CardText:
    """Turns a post into the one short line a picture can carry."""

    def pick(self, text: str, limit: int = 140) -> str:
        """Return the first sentence without links, cut at a word boundary if too long."""
        flat = " ".join(_URL.sub("", text).split())
        first = _SENTENCE_END.split(flat, maxsplit=1)[0]
        if len(first) <= limit:
            return first
        return first[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"
