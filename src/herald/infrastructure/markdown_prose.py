"""Turns markdown into the plain paragraphs a post may draw on."""

import re

_FENCE = re.compile(r"```.*?```", re.DOTALL)
_HTML = re.compile(r"<[^>]+>")
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_EMPHASIS = re.compile(r"(\*\*|__|`)")


def markdown_prose(markdown: str) -> str:
    """Return the paragraphs of ``markdown`` with markup, code, tables, lists and quotes removed.

    A module-level function because the project reader and the course reader both need exactly
    this and neither owns it.
    """
    text = _EMPHASIS.sub(
        "", _LINK.sub(r"\1", _IMAGE.sub("", _HTML.sub("", _FENCE.sub("", markdown))))
    )
    blocks = []
    for block in text.split("\n\n"):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if lines and not any(ln.startswith(("#", "|", "- ", "* ", ">")) for ln in lines):
            blocks.append(" ".join(lines))
    return "\n\n".join(blocks)
