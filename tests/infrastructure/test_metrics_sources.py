from herald.domain.engagement import Engagement
from herald.infrastructure.env_secrets import EnvSecrets
from herald.infrastructure.metrics.bluesky_metrics import BlueskyMetrics
from herald.infrastructure.metrics.mastodon_metrics import MastodonMetrics
from herald.infrastructure.metrics.threads_metrics import ThreadsMetrics
from herald.infrastructure.metrics_source_factory import MetricsSourceFactory
from tests.infrastructure.fakes import FakeResponse, Recorder


def test_bluesky_reads_counts_from_the_public_appview() -> None:
    r = Recorder({"posts": [{"likeCount": 4, "repostCount": 2, "quoteCount": 1, "replyCount": 3}]})
    assert BlueskyMetrics(r).fetch("at://did:plc:x/app.bsky.feed.post/1") == Engagement(
        likes=4, reposts=3, replies=3
    )
    method, url, kwargs = r.calls[0]
    assert (method, kwargs["params"]) == ("GET", {"uris": "at://did:plc:x/app.bsky.feed.post/1"})
    assert url.startswith("https://public.api.bsky.app/")
    assert "headers" not in kwargs  # reading a public post needs no login


def test_bluesky_treats_a_missing_post_as_gone_and_missing_counts_as_zero() -> None:
    assert BlueskyMetrics(Recorder({"posts": []})).fetch("at://x") is None
    assert BlueskyMetrics(Recorder({"posts": [{}]})).fetch("at://x") == Engagement()


def test_mastodon_reads_counts_and_treats_a_404_as_gone() -> None:
    status = {"favourites_count": 5, "reblogs_count": 2, "replies_count": 1}
    r = Recorder(status)
    assert MastodonMetrics("https://fosstodon.org/", r).fetch("77") == Engagement(5, 2, 1)
    assert r.calls[0][1] == "https://fosstodon.org/api/v1/statuses/77"

    class NotFound(Recorder):
        def __call__(self, method: str, url: str, **kwargs: object) -> FakeResponse:
            response = super().__call__(method, url, **kwargs)
            response.status_code = 404
            return response

    assert MastodonMetrics("https://m.example", NotFound({})).fetch("1") is None


def test_threads_reads_named_insight_values() -> None:
    def row(name: str, value: int) -> dict[str, object]:
        return {"name": name, "values": [{"value": value}]}

    r = Recorder(
        {
            "data": [
                row("views", 90),
                row("likes", 6),
                row("replies", 2),
                row("reposts", 1),
                row("quotes", 1),
            ]
        }
    )
    assert ThreadsMetrics("tok", r).fetch("m1") == Engagement(
        likes=6, reposts=2, replies=2, views=90
    )
    assert r.calls[0][1].endswith("/m1/insights")
    assert r.calls[0][2]["params"]["access_token"] == "tok"  # noqa: S105 - a fake token
    assert ThreadsMetrics("t", Recorder({"data": []})).fetch("m") == Engagement()


def test_the_factory_builds_only_the_sources_it_has_what_it_needs_for() -> None:
    bare = MetricsSourceFactory(EnvSecrets({}), Recorder()).build()
    assert sorted(bare) == ["bluesky"]
    full = MetricsSourceFactory(
        EnvSecrets({"HERALD_MASTODON_INSTANCE": "https://m", "HERALD_THREADS_TOKEN": "t"}),
        Recorder(),
    ).build()
    assert sorted(full) == ["bluesky", "mastodon", "threads"]


def test_mastodon_metrics_accept_a_bare_hostname_as_the_instance() -> None:
    r = Recorder({"favourites_count": 1, "reblogs_count": 0, "replies_count": 0})
    MastodonMetrics("mastodon.social", r).fetch("5")
    assert r.calls[0][1] == "https://mastodon.social/api/v1/statuses/5"
