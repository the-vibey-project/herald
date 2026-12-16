"""Bluesky engagement, from the public AppView (no login needed to read a public post)."""

from herald.application.interfaces.metrics_source_interface import MetricsSourceInterface
from herald.domain.engagement import Engagement
from herald.infrastructure.requester import Requester

_ENDPOINT = "https://public.api.bsky.app/xrpc/app.bsky.feed.getPosts"


class BlueskyMetrics(MetricsSourceInterface):
    """Likes, reposts and replies for a post given by its ``at://`` URI."""

    def __init__(self, requester: Requester) -> None:
        """Take the HTTP function."""
        self._requester = requester

    def fetch(self, remote_id: str) -> Engagement | None:
        """Return the counts, or ``None`` if the post is gone."""
        response = self._requester("GET", _ENDPOINT, params={"uris": remote_id}, timeout=30.0)
        response.raise_for_status()
        posts = response.json()["posts"]
        if not posts:
            return None
        post = posts[0]
        return Engagement(
            likes=post.get("likeCount", 0),
            reposts=post.get("repostCount", 0) + post.get("quoteCount", 0),
            replies=post.get("replyCount", 0),
        )
