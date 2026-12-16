"""Discord, through a channel webhook: free, and built for bots."""

from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.domain.post import Post
from herald.infrastructure.requester import Requester


class DiscordPublisher(ChannelPublisherInterface):
    """Posts to one Discord channel."""

    def __init__(self, webhook_url: str, requester: Requester) -> None:
        """Take the webhook address and the HTTP function."""
        self._webhook_url = webhook_url
        self._requester = requester

    def publish(self, post: Post) -> str:
        """Send the post; ``wait=true`` makes Discord return the message id."""
        response = self._requester(
            "POST", f"{self._webhook_url}?wait=true", json={"content": post.text}, timeout=30.0
        )
        response.raise_for_status()
        return str(response.json()["id"])
