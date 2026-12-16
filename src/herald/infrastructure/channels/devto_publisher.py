"""dev.to: free articles; ``canonical_url`` tells search engines our own site came first."""

from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.domain.post import Post
from herald.infrastructure.requester import Requester


class DevtoPublisher(ChannelPublisherInterface):
    """Publishes a long-form post: the first line is the title, the rest is the body."""

    def __init__(self, api_key: str, requester: Requester, tags: tuple[str, ...] = ()) -> None:
        """Take the API key, the HTTP function and the tags every article gets (max four)."""
        self._api_key = api_key
        self._requester = requester
        self._tags = tags[:4]

    def publish(self, post: Post) -> str:
        """Publish the article and return its id."""
        title, _, body = post.text.partition("\n")
        response = self._requester(
            "POST",
            "https://dev.to/api/articles",
            json={
                "article": {
                    "title": title.lstrip("# ").strip(),
                    "body_markdown": body.strip(),
                    "published": True,
                    "canonical_url": post.link,
                    "tags": list(self._tags),
                }
            },
            headers={"api-key": self._api_key},
            timeout=30.0,
        )
        response.raise_for_status()
        return str(response.json()["id"])
