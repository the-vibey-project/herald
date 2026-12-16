"""Hashnode: free articles through its GraphQL API, with a link back to the original."""

from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.domain.post import Post
from herald.infrastructure.requester import Requester

_MUTATION = (
    "mutation Publish($input: PublishPostInput!) { publishPost(input: $input) { post { id } } }"
)


class HashnodePublisher(ChannelPublisherInterface):
    """Publishes a long-form post: the first line is the title, the rest is the body."""

    def __init__(self, token: str, publication_id: str, requester: Requester) -> None:
        """Take a personal access token, the publication id and the HTTP function."""
        self._token = token
        self._publication_id = publication_id
        self._requester = requester

    def publish(self, post: Post) -> str:
        """Publish the article and return its id; GraphQL errors arrive with HTTP 200."""
        title, _, body = post.text.partition("\n")
        response = self._requester(
            "POST",
            "https://gql.hashnode.com",
            json={
                "query": _MUTATION,
                "variables": {
                    "input": {
                        "title": title.lstrip("# ").strip(),
                        "contentMarkdown": body.strip(),
                        "publicationId": self._publication_id,
                        "originalArticleURL": post.link,
                        "tags": [],
                    }
                },
            },
            headers={"Authorization": self._token},
            timeout=30.0,
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("errors"):
            raise RuntimeError(f"Hashnode refused the post: {payload['errors'][0]['message']}")
        return str(payload["data"]["publishPost"]["post"]["id"])
