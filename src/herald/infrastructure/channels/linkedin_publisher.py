"""LinkedIn, to your own profile through the Posts API (the free ``w_member_social`` scope)."""

import re

from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.domain.post import Post
from herald.infrastructure.requester import Requester

#: LinkedIn's "little" text format treats these as markup unless escaped with a backslash.
_RESERVED = re.compile(r"([|{}@\[\]()<>#\\*_~])")
_ENDPOINT = "https://api.linkedin.com/rest/posts"


class LinkedInPublisher(ChannelPublisherInterface):
    """Posts public text to one member's feed."""

    def __init__(
        self, token: str, author: str, requester: Requester, version: str = "202611"
    ) -> None:
        """Take a member token, the author URN (``urn:li:person:<id>``) and the API version."""
        self._token = token
        self._author = author
        self._requester = requester
        self._version = version

    def escape(self, text: str) -> str:
        """Escape every character LinkedIn would read as markup, so the text stays literal."""
        return _RESERVED.sub(r"\\\1", text)

    def publish(self, post: Post) -> str:
        """Create the post and return its URN, which LinkedIn sends in ``x-restli-id``."""
        response = self._requester(
            "POST",
            _ENDPOINT,
            json={
                "author": self._author,
                "commentary": self.escape(post.text),
                "visibility": "PUBLIC",
                "distribution": {
                    "feedDistribution": "MAIN_FEED",
                    "targetEntities": [],
                    "thirdPartyDistributionChannels": [],
                },
                "lifecycleState": "PUBLISHED",
                "isReshareDisabledByAuthor": False,
            },
            headers={
                "Authorization": f"Bearer {self._token}",
                "Linkedin-Version": self._version,
                "X-Restli-Protocol-Version": "2.0.0",
            },
            timeout=30.0,
        )
        response.raise_for_status()
        return str(response.headers["x-restli-id"])
