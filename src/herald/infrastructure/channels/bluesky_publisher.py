"""Bluesky: free; bots may post on a schedule but must not like or reply unprompted."""

import re
from datetime import UTC, datetime
from typing import Any

from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.application.interfaces.clock_interface import ClockInterface
from herald.domain.post import Post
from herald.infrastructure.requester import Requester

_URL = re.compile(r"https?://\S+")
_HOST = "https://bsky.social/xrpc"


class BlueskyPublisher(ChannelPublisherInterface):
    """Posts with an app password, never the account's real password."""

    def __init__(
        self, handle: str, app_password: str, requester: Requester, clock: ClockInterface
    ) -> None:
        """Take the handle, an app password, the HTTP function and the clock."""
        self._handle = handle
        self._app_password = app_password
        self._requester = requester
        self._clock = clock
        self._session: dict[str, Any] | None = None

    def publish(self, post: Post) -> str:
        """Create the post record and return its at:// URI."""
        session = self._login()
        record = {
            "$type": "app.bsky.feed.post",
            "text": post.text,
            "createdAt": datetime.fromtimestamp(self._clock.now(), UTC).strftime(
                "%Y-%m-%dT%H:%M:%S.000Z"
            ),
            "facets": self._facets(post.text),
        }
        response = self._requester(
            "POST",
            f"{_HOST}/com.atproto.repo.createRecord",
            json={"repo": session["did"], "collection": "app.bsky.feed.post", "record": record},
            headers={"Authorization": f"Bearer {session['accessJwt']}"},
            timeout=30.0,
        )
        response.raise_for_status()
        return str(response.json()["uri"])

    def _login(self) -> dict[str, Any]:
        if self._session is None:
            response = self._requester(
                "POST",
                f"{_HOST}/com.atproto.server.createSession",
                json={"identifier": self._handle, "password": self._app_password},
                timeout=30.0,
            )
            response.raise_for_status()
            self._session = dict(response.json())
        return self._session

    @staticmethod
    def _facets(text: str) -> list[dict[str, Any]]:
        """Make links clickable: Bluesky needs byte ranges, not character positions."""
        facets: list[dict[str, Any]] = []
        for match in _URL.finditer(text):
            start = len(text[: match.start()].encode())
            facets.append(
                {
                    "index": {"byteStart": start, "byteEnd": start + len(match.group().encode())},
                    "features": [{"$type": "app.bsky.richtext.facet#link", "uri": match.group()}],
                }
            )
        return facets
