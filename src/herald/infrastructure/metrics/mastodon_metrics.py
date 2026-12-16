"""Mastodon engagement, from the public status endpoint."""

from herald.application.interfaces.metrics_source_interface import MetricsSourceInterface
from herald.domain.engagement import Engagement
from herald.infrastructure.instance_url import instance_base_url
from herald.infrastructure.requester import Requester

NOT_FOUND = 404


class MastodonMetrics(MetricsSourceInterface):
    """Favourites, boosts and replies for a status id."""

    def __init__(self, instance_url: str, requester: Requester) -> None:
        """Take the instance address and the HTTP function."""
        self._instance_url = instance_base_url(instance_url)
        self._requester = requester

    def fetch(self, remote_id: str) -> Engagement | None:
        """Return the counts, or ``None`` if the status was deleted."""
        response = self._requester(
            "GET", f"{self._instance_url}/api/v1/statuses/{remote_id}", timeout=30.0
        )
        if response.status_code == NOT_FOUND:
            return None
        response.raise_for_status()
        status = response.json()
        return Engagement(
            likes=status["favourites_count"],
            reposts=status["reblogs_count"],
            replies=status["replies_count"],
        )
