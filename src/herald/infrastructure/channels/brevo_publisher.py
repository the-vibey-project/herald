"""The newsletter, as a Brevo email campaign sent to one opted-in list."""

import html

from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.domain.post import Post
from herald.domain.shapes import MAX_SUBJECT_CHARS
from herald.infrastructure.requester import Requester

_API = "https://api.brevo.com/v3/emailCampaigns"
#: Brevo refuses a campaign with no unsubscribe link, and the law requires one.
_FOOTER = (
    '<hr><p style="font-size:12px">You are receiving this because you subscribed. '
    '<a href="{{ unsubscribe }}">Unsubscribe</a> | <a href="{{ mirror }}">View in browser</a></p>'
)
SUBJECT_MAX = MAX_SUBJECT_CHARS


class BrevoPublisher(ChannelPublisherInterface):
    """Creates a campaign for the post, then sends it to the list."""

    def __init__(
        self,
        api_key: str,
        list_id: int,
        sender_email: str,
        sender_name: str,
        requester: Requester,
    ) -> None:
        """Take the API key, the list to send to, a verified sender and the HTTP function."""
        self._api_key = api_key
        self._list_id = list_id
        self._sender = {"name": sender_name, "email": sender_email}
        self._requester = requester

    def subject(self, post: Post) -> str:
        """Use the post's first line as the subject, cut at a word boundary."""
        first = post.text.strip().split("\n")[0].strip()
        if len(first) <= SUBJECT_MAX:
            return first
        return first[:SUBJECT_MAX].rsplit(" ", 1)[0].rstrip(",;:") + "…"

    def body(self, post: Post) -> str:
        """Render the post as simple HTML: the subject as a heading, then paragraphs.

        A read-more link and the unsubscribe footer close it.
        """
        lines = [ln.strip() for ln in post.text.splitlines() if ln.strip()]
        subject, *paragraphs = [ln for ln in lines if ln != post.link]
        parts = [f"<h2>{html.escape(subject)}</h2>"]
        parts += [f"<p>{html.escape(p)}</p>" for p in paragraphs]
        parts.append(f'<p><a href="{html.escape(post.link, quote=True)}">Read more</a></p>')
        return "<html><body>" + "".join(parts) + _FOOTER + "</body></html>"

    def publish(self, post: Post) -> str:
        """Create the campaign and send it now; return the campaign id."""
        headers = {"api-key": self._api_key, "accept": "application/json"}
        created = self._requester(
            "POST",
            _API,
            json={
                "name": f"herald {post.post_id()}",
                "subject": self.subject(post),
                "sender": self._sender,
                "htmlContent": self.body(post),
                "recipients": {"listIds": [self._list_id]},
            },
            headers=headers,
            timeout=30.0,
        )
        created.raise_for_status()
        campaign_id = str(created.json()["id"])
        sent = self._requester(
            "POST", f"{_API}/{campaign_id}/sendNow", headers=headers, timeout=30.0
        )
        sent.raise_for_status()
        return campaign_id
