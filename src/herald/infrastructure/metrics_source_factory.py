"""Builds a metrics source for every channel that can report engagement."""

from herald.application.interfaces.metrics_source_interface import MetricsSourceInterface
from herald.application.interfaces.secrets_interface import SecretsInterface
from herald.infrastructure.metrics.bluesky_metrics import BlueskyMetrics
from herald.infrastructure.metrics.mastodon_metrics import MastodonMetrics
from herald.infrastructure.metrics.threads_metrics import ThreadsMetrics
from herald.infrastructure.requester import Requester


class MetricsSourceFactory:
    """Bluesky is public, Mastodon needs only the instance, Threads needs its token."""

    def __init__(self, secrets: SecretsInterface, requester: Requester) -> None:
        """Take the secrets and the HTTP function."""
        self._secrets = secrets
        self._requester = requester

    def build(self) -> dict[str, MetricsSourceInterface]:
        """Return the sources that can run with what is configured."""
        sources: dict[str, MetricsSourceInterface] = {"bluesky": BlueskyMetrics(self._requester)}
        instance = self._secrets.get("MASTODON_INSTANCE")
        if instance:
            sources["mastodon"] = MastodonMetrics(instance, self._requester)
        token = self._secrets.get("THREADS_TOKEN")
        if token:
            sources["threads"] = ThreadsMetrics(token, self._requester)
        return sources
