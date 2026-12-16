"""Tracked links: every link says which channel, product and angle sent the reader."""

from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit


class LinkBuilder:
    """Adds UTM parameters to a URL, keeping any it already has."""

    def utm(self, url: str, channel: str, product: str, angle: str) -> str:
        """Return ``url`` tagged with source, medium, campaign and content."""
        parts = urlsplit(url)
        query = parse_qsl(parts.query)
        query += [
            ("utm_source", channel),
            ("utm_medium", "social"),
            ("utm_campaign", product),
            ("utm_content", angle),
        ]
        return urlunsplit(parts._replace(query=urlencode(query)))

    def draft_link(self, channel: str, text: str) -> str | None:
        """Return a link that opens the channel's composer with ``text`` filled in, if it has one.

        Only X has one. Opening it still needs a person to tap Post, so it is not automation
        (ADR 0012), and it costs nothing.
        """
        if channel != "x":
            return None
        return f"https://x.com/intent/post?text={quote(text, safe='')}"
