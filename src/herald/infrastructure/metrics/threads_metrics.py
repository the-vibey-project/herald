"""Threads engagement, from the media insights endpoint."""

from herald.application.interfaces.metrics_source_interface import MetricsSourceInterface
from herald.domain.engagement import Engagement
from herald.infrastructure.requester import Requester


class ThreadsMetrics(MetricsSourceInterface):
    """Views, likes, replies and reposts for a published Threads media id."""

    def __init__(
        self,
        token: str,
        requester: Requester,
        base_url: str = "https://graph.threads.net/v1.0",
    ) -> None:
        """Take the token and the HTTP function."""
        self._token = token
        self._requester = requester
        self._base = base_url

    def fetch(self, remote_id: str) -> Engagement:
        """Return the counts; Threads reports each metric as a named list of values."""
        response = self._requester(
            "GET",
            f"{self._base}/{remote_id}/insights",
            params={
                "metric": "views,likes,replies,reposts,quotes",
                "access_token": self._token,
            },
            timeout=30.0,
        )
        response.raise_for_status()
        counts = {row["name"]: row["values"][0]["value"] for row in response.json()["data"]}
        return Engagement(
            likes=counts.get("likes", 0),
            reposts=counts.get("reposts", 0) + counts.get("quotes", 0),
            replies=counts.get("replies", 0),
            views=counts.get("views", 0),
        )
