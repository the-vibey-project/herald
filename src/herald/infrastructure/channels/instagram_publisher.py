"""Instagram, through the Graph API (graph.facebook.com) with a business system-user token."""

import contextlib
from collections.abc import Callable

from herald.application.interfaces.card_renderer_interface import CardRendererInterface
from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.application.interfaces.media_host_interface import MediaHostInterface
from herald.domain.card_text import CardText
from herald.domain.post import Post
from herald.infrastructure.requester import Requester

POLLS = 5
POLL_SECONDS = 3.0
FOOTER = "herald"


class InstagramPublisher(ChannelPublisherInterface):
    """Instagram posts need a picture: render a card, host it, make a container, publish."""

    def __init__(
        self,
        token: str,
        user_id: str,
        requester: Requester,
        cards: CardRendererInterface,
        host: MediaHostInterface,
        sleep: Callable[[float], None],
        base_url: str = "https://graph.facebook.com/v24.0",
        footer: str = FOOTER,
    ) -> None:
        """Take the token, the account id and the collaborators that make and host the picture."""
        self._token = token
        self._user_id = user_id
        self._requester = requester
        self._cards = cards
        self._host = host
        self._sleep = sleep
        self._base = base_url
        self._footer = footer

    def publish(self, post: Post) -> str:
        """Publish the post as a card with the text as its caption; return the media id."""
        card = self._cards.render(CardText().pick(post.text), self._footer)
        key = f"cards/{post.post_id()}.jpg"
        image_url = self._host.upload(key, card, "image/jpeg")
        try:
            return self._publish_hosted(post, image_url)
        finally:
            # Meta has its own copy once the container is ready, and a failed post is never
            # retried (ADR 0007), so the picture is no longer needed either way. A failed
            # delete must not turn a published post into a failed one (a rerun would post it
            # twice); the bucket's expiry rule is the backstop for what is left behind.
            with contextlib.suppress(Exception):
                self._host.remove(key)

    def _publish_hosted(self, post: Post, image_url: str) -> str:
        created = self._requester(
            "POST",
            f"{self._base}/{self._user_id}/media",
            data={"image_url": image_url, "caption": post.text, "access_token": self._token},
            timeout=30.0,
        )
        created.raise_for_status()
        container = str(created.json()["id"])
        self._wait_until_ready(container)
        published = self._requester(
            "POST",
            f"{self._base}/{self._user_id}/media_publish",
            data={"creation_id": container, "access_token": self._token},
            timeout=30.0,
        )
        published.raise_for_status()
        return str(published.json()["id"])

    def _wait_until_ready(self, container: str) -> None:
        for _ in range(POLLS):
            status = self._requester(
                "GET",
                f"{self._base}/{container}",
                params={"fields": "status_code", "access_token": self._token},
                timeout=30.0,
            )
            status.raise_for_status()
            code = status.json()["status_code"]
            if code == "FINISHED":
                return
            if code in {"ERROR", "EXPIRED"}:
                raise RuntimeError(f"Instagram container {container} is {code}")
            self._sleep(POLL_SECONDS)
        raise RuntimeError(f"Instagram container {container} was not ready in time")
