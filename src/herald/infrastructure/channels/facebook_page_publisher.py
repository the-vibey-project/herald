"""A Facebook Page, through the Graph API (the API cannot post to a personal profile)."""

from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.domain.post import Post
from herald.infrastructure.requester import Requester


class FacebookPagePublisher(ChannelPublisherInterface):
    """Posts the text with its link, which Facebook turns into a preview card."""

    def __init__(
        self,
        token: str,
        page_id: str,
        requester: Requester,
        base_url: str = "https://graph.facebook.com/v24.0",
    ) -> None:
        """Take a Page access token, the Page id and the Graph API base URL (with version)."""
        self._token = token
        self._page_id = page_id
        self._requester = requester
        self._base = base_url

    def publish(self, post: Post) -> str:
        """Create the Page post and return its id (``<page>_<post>``)."""
        response = self._requester(
            "POST",
            f"{self._base}/{self._page_id}/feed",
            data={"message": post.text, "link": post.link, "access_token": self._token},
            timeout=30.0,
        )
        response.raise_for_status()
        return str(response.json()["id"])
