"""Threads, through its two-step container API (free: 250 posts per 24 hours)."""

from collections.abc import Callable

from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.domain.post import Post
from herald.infrastructure.requester import Requester

#: Meta asks callers to wait about 30 seconds between creating and publishing a container.
PROCESSING_SECONDS = 30.0


class ThreadsPublisher(ChannelPublisherInterface):
    """Creates a text container, waits, then publishes it."""

    def __init__(
        self,
        token: str,
        user_id: str,
        requester: Requester,
        sleep: Callable[[float], None],
        base_url: str = "https://graph.threads.net/v1.0",
    ) -> None:
        """Take a long-lived token, the Threads user id and the function that waits."""
        self._token = token
        self._user_id = user_id
        self._requester = requester
        self._sleep = sleep
        self._base = base_url

    def publish(self, post: Post) -> str:
        """Post the text and return the published media id (not the container id)."""
        container = self._requester(
            "POST",
            f"{self._base}/{self._user_id}/threads",
            data={"media_type": "TEXT", "text": post.text, "access_token": self._token},
            timeout=30.0,
        )
        container.raise_for_status()
        self._sleep(PROCESSING_SECONDS)
        published = self._requester(
            "POST",
            f"{self._base}/{self._user_id}/threads_publish",
            data={"creation_id": str(container.json()["id"]), "access_token": self._token},
            timeout=30.0,
        )
        published.raise_for_status()
        return str(published.json()["id"])
