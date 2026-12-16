import pytest

from herald.application.interfaces.clock_interface import ClockInterface
from herald.domain.post import Post
from herald.infrastructure.channels.bluesky_publisher import BlueskyPublisher
from herald.infrastructure.channels.devto_publisher import DevtoPublisher
from herald.infrastructure.channels.discord_publisher import DiscordPublisher
from herald.infrastructure.channels.hashnode_publisher import HashnodePublisher
from herald.infrastructure.channels.mastodon_publisher import MastodonPublisher
from herald.infrastructure.env_secrets import EnvSecrets
from herald.infrastructure.publisher_factory import REQUIRED, PublisherFactory
from tests.infrastructure.fakes import Recorder


class Clock(ClockInterface):
    def now(self) -> int:
        return 86_400


def post(text: str = "Hello é world https://e.com/x?utm=1") -> Post:
    return Post("c", "b", "a", text, "https://e.com/x", 0)


def test_discord() -> None:
    r = Recorder({"id": "m1"})
    assert DiscordPublisher("https://hook", r).publish(post()) == "m1"
    method, url, kwargs = r.calls[0]
    assert (method, url) == ("POST", "https://hook?wait=true")
    assert kwargs["json"] == {"content": post().text}


def test_mastodon_is_idempotent_and_authenticated() -> None:
    r = Recorder({"id": "s1"})
    assert MastodonPublisher("https://fosstodon.org/", "tok", r).publish(post()) == "s1"
    _, url, kwargs = r.calls[0]
    assert url == "https://fosstodon.org/api/v1/statuses"
    assert kwargs["headers"] == {"Authorization": "Bearer tok", "Idempotency-Key": post().post_id()}
    assert kwargs["json"]["visibility"] == "public"


def test_bluesky_logs_in_once_and_links_by_byte_range() -> None:
    r = Recorder({"did": "did:x", "accessJwt": "jwt"}, {"uri": "at://1"}, {"uri": "at://2"})
    pub = BlueskyPublisher("me.bsky.social", "pw", r, Clock())
    assert pub.publish(post()) == "at://1"
    assert pub.publish(post("plain text")) == "at://2"
    assert [c[1].rsplit("/", 1)[1] for c in r.calls] == [
        "com.atproto.server.createSession",
        "com.atproto.repo.createRecord",
        "com.atproto.repo.createRecord",
    ]
    record = r.calls[1][2]["json"]["record"]
    assert record["createdAt"] == "1970-01-02T00:00:00.000Z"
    facet = record["facets"][0]
    # "Hello é world " is 15 bytes because é takes two.
    assert facet["index"] == {"byteStart": 15, "byteEnd": 15 + len("https://e.com/x?utm=1")}
    assert r.calls[2][2]["json"]["record"]["facets"] == []


def test_devto_title_body_canonical_and_tag_limit() -> None:
    r = Recorder({"id": 7})
    text = "# My Title\nBody line.\nMore."
    assert DevtoPublisher("key", r, ("a", "b", "c", "d", "e")).publish(post(text)) == "7"
    _, url, kwargs = r.calls[0]
    article = kwargs["json"]["article"]
    assert url == "https://dev.to/api/articles" and kwargs["headers"] == {"api-key": "key"}
    assert article["title"] == "My Title" and article["body_markdown"] == "Body line.\nMore."
    assert article["canonical_url"] == "https://e.com/x" and article["tags"] == ["a", "b", "c", "d"]


def test_hashnode_success_and_graphql_error() -> None:
    ok = Recorder({"data": {"publishPost": {"post": {"id": "h1"}}}})
    assert HashnodePublisher("tok", "pub", ok).publish(post("Title\nBody")) == "h1"
    variables = ok.calls[0][2]["json"]["variables"]["input"]
    assert (
        variables["publicationId"] == "pub" and variables["originalArticleURL"] == "https://e.com/x"
    )
    assert ok.calls[0][2]["headers"] == {"Authorization": "tok"}
    bad = Recorder({"errors": [{"message": "nope"}]})
    with pytest.raises(RuntimeError, match="nope"):
        HashnodePublisher("tok", "pub", bad).publish(post("Title\nBody"))


def test_env_secrets_treats_empty_as_unset() -> None:
    secrets = EnvSecrets({"HERALD_A": "x", "HERALD_B": ""})
    assert secrets.get("A") == "x" and secrets.get("B") is None and secrets.get("C") is None


def test_factory_builds_only_configured_channels() -> None:
    env = {
        "HERALD_DISCORD_WEBHOOK": "h",
        "HERALD_DEVTO_API_KEY": "k",
        "HERALD_BLUESKY_HANDLE": "me",
    }
    factory = PublisherFactory(EnvSecrets(env), Recorder(), Clock())
    assert sorted(factory.build()) == ["devto", "discord"]
    assert factory.missing("bluesky") == ["BLUESKY_APP_PASSWORD"]
    assert factory.missing("tiktok") == []  # no adapter, so nothing it could be missing


def test_factory_builds_every_channel_it_has_an_adapter_for() -> None:
    env = {f"HERALD_{name}": "v" for names in REQUIRED.values() for name in names}
    env["HERALD_BREVO_LIST_ID"] = "3"
    assert sorted(PublisherFactory(EnvSecrets(env), Recorder(), Clock()).build()) == sorted(
        REQUIRED
    )


def test_mastodon_accepts_a_bare_hostname_as_the_instance() -> None:
    r = Recorder({"id": "s1"})
    MastodonPublisher("mastodon.social", "tok", r).publish(post())
    assert r.calls[0][1] == "https://mastodon.social/api/v1/statuses"
