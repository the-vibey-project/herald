"""Mastodon: free, and the account should be marked as a bot in its settings."""

from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.domain.post import Post
from herald.infrastructure.instance_url import instance_base_url
from herald.infrastructure.requester import Requester


class MastodonPublisher(ChannelPublisherInterface):
    """Posts public statuses to one instance."""

    def __init__(self, instance_url: str, token: str, requester: Requester) -> None:
        """Take the instance address, an access token and the HTTP function."""
        self._instance_url = instance_base_url(instance_url)
        self._token = token
        self._requester = requester

    def publish(self, post: Post) -> str:
        """Send the post; the idempotency key makes a retry safe."""
        response = self._requester(
            "POST",
            f"{self._instance_url}/api/v1/statuses",
            json={"status": post.text, "visibility": "public"},
            headers={
                "Authorization": f"Bearer {self._token}",
                "Idempotency-Key": post.post_id(),
            },
            timeout=30.0,
        )
        response.raise_for_status()
        return str(response.json()["id"])
