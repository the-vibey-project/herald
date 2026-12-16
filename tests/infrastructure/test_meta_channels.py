import io

import pytest
from PIL import Image

from herald.application.interfaces.card_renderer_interface import CardRendererInterface
from herald.application.interfaces.media_host_interface import MediaHostInterface
from herald.domain.card_text import CardText
from herald.domain.post import Post
from herald.infrastructure.channels.facebook_page_publisher import FacebookPagePublisher
from herald.infrastructure.channels.instagram_publisher import (
    FOOTER,
    POLL_SECONDS,
    InstagramPublisher,
)
from herald.infrastructure.channels.threads_publisher import PROCESSING_SECONDS, ThreadsPublisher
from herald.infrastructure.env_secrets import EnvSecrets
from herald.infrastructure.publisher_factory import REQUIRED, PublisherFactory
from herald.infrastructure.quote_card_renderer import SIZE, QuoteCardRenderer
from herald.infrastructure.r2_media_host import R2MediaHost
from herald.infrastructure.sigv4 import sign
from tests.infrastructure.fakes import Recorder
from tests.infrastructure.test_channels import Clock

LINK = "https://www.amazon.com/dp/B0TESTLINK?utm_source=threads"


def post(text: str = "Why do we trust a signal we cannot see? Read on.") -> Post:
    return Post("c", "b", "question", f"{text}\n{LINK}", LINK, 0)


class Sleeps:
    def __init__(self) -> None:
        self.waited: list[float] = []

    def __call__(self, seconds: float) -> None:
        self.waited.append(seconds)


def test_threads_creates_a_text_container_waits_then_publishes() -> None:
    r, sleeps = Recorder({"id": "container1"}, {"id": "media9"}), Sleeps()
    assert ThreadsPublisher("tok", "42", r, sleeps).publish(post()) == "media9"
    (_, create_url, create), (_, publish_url, publish) = r.calls
    assert create_url == "https://graph.threads.net/v1.0/42/threads"
    assert create["data"]["media_type"] == "TEXT" and create["data"]["text"].endswith(LINK)
    assert publish_url == "https://graph.threads.net/v1.0/42/threads_publish"
    assert publish["data"]["creation_id"] == "container1"
    assert sleeps.waited == [PROCESSING_SECONDS]
    assert "tok" not in create_url  # the token travels in the body, never the URL


def test_facebook_page_posts_the_text_with_its_link() -> None:
    r = Recorder({"id": "1_2"})
    assert FacebookPagePublisher("tok", "77", r).publish(post()) == "1_2"
    method, url, kwargs = r.calls[0]
    assert (method, url) == ("POST", "https://graph.facebook.com/v24.0/77/feed")
    assert kwargs["data"]["link"] == LINK
    assert kwargs["data"]["access_token"] == "tok"  # noqa: S105 - a fake token


def test_card_text_is_the_first_sentence_without_links() -> None:
    picker = CardText()
    assert picker.pick(f"Short one. More text {LINK}") == "Short one."
    assert picker.pick(f"No full stop here {LINK}") == "No full stop here"
    cut = picker.pick("word " * 60, limit=40)
    assert len(cut) <= 41 and cut.endswith("…") and " …" not in cut


def test_quote_card_is_a_square_jpeg_that_wraps_long_lines() -> None:
    data = QuoteCardRenderer().render("A fairly long line of text " * 6, "Footer")
    image = Image.open(io.BytesIO(data))
    assert image.format == "JPEG" and image.size == (SIZE, SIZE)


class FakeCards(CardRendererInterface):
    def __init__(self) -> None:
        self.seen: list[tuple[str, str]] = []

    def render(self, text: str, footer: str) -> bytes:
        self.seen.append((text, footer))
        return b"jpeg"


class FakeHost(MediaHostInterface):
    def __init__(self) -> None:
        self.uploads: list[tuple[str, bytes, str]] = []
        self.removed: list[str] = []

    def upload(self, key: str, data: bytes, content_type: str) -> str:
        self.uploads.append((key, data, content_type))
        return f"https://img.example/{key}"

    def remove(self, key: str) -> None:
        self.removed.append(key)


def instagram(r: Recorder) -> tuple[InstagramPublisher, FakeCards, FakeHost, Sleeps]:
    cards, host, sleeps = FakeCards(), FakeHost(), Sleeps()
    return InstagramPublisher("tok", "9", r, cards, host, sleeps), cards, host, sleeps


def test_instagram_renders_hosts_creates_polls_and_publishes() -> None:
    r = Recorder(
        {"id": "c1"}, {"status_code": "IN_PROGRESS"}, {"status_code": "FINISHED"}, {"id": "m5"}
    )
    publisher, cards, host, sleeps = instagram(r)
    p = post()
    assert publisher.publish(p) == "m5"
    assert cards.seen == [("Why do we trust a signal we cannot see?", FOOTER)]
    assert host.uploads == [(f"cards/{p.post_id()}.jpg", b"jpeg", "image/jpeg")]
    create, poll1, _poll2, publish = r.calls[0], r.calls[1], r.calls[2], r.calls[3]
    assert create[2]["data"]["image_url"] == f"https://img.example/cards/{p.post_id()}.jpg"
    assert create[2]["data"]["caption"] == p.text
    assert poll1[0] == "GET" and poll1[1].endswith("/c1")
    # A system-user token only works on the Facebook host, not graph.instagram.com.
    assert create[1] == "https://graph.facebook.com/v24.0/9/media"
    assert publish[1].endswith("/9/media_publish") and publish[2]["data"]["creation_id"] == "c1"
    assert sleeps.waited == [POLL_SECONDS]


@pytest.mark.parametrize("code", ["ERROR", "EXPIRED"])
def test_instagram_gives_up_when_the_container_failed(code: str) -> None:
    publisher, *_ = instagram(Recorder({"id": "c1"}, {"status_code": code}))
    with pytest.raises(RuntimeError, match=code):
        publisher.publish(post())


def test_instagram_gives_up_when_the_container_never_finishes() -> None:
    pending = [{"status_code": "IN_PROGRESS"}] * 5
    publisher, _, _, sleeps = instagram(Recorder({"id": "c1"}, *pending))
    with pytest.raises(RuntimeError, match="not ready"):
        publisher.publish(post())
    assert len(sleeps.waited) == 5


def test_sigv4_matches_the_published_aws_example() -> None:
    # The GET Object example from AWS's Signature Version 4 documentation.
    authorization = sign(
        method="GET",
        path="/test.txt",
        headers={
            "host": "examplebucket.s3.amazonaws.com",
            "range": "bytes=0-9",
            "x-amz-content-sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "x-amz-date": "20130524T000000Z",
        },
        payload_sha256="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        amz_date="20130524T000000Z",
        region="us-east-1",
        service="s3",
        access_key="AKIAIOSFODNN7EXAMPLE",
        secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",  # noqa: S106 - AWS's published example
    )
    assert authorization.endswith(
        "Signature=f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41"
    )
    assert "SignedHeaders=host;range;x-amz-content-sha256;x-amz-date" in authorization


def test_r2_uploads_a_signed_put_and_returns_the_public_url() -> None:
    r = Recorder({})
    host = R2MediaHost("acct", "cards", "AK", "SK", "https://pub.example/", r, Clock())
    assert host.upload("cards/x.jpg", b"data", "image/jpeg") == "https://pub.example/cards/x.jpg"
    method, url, kwargs = r.calls[0]
    assert (method, url) == ("PUT", "https://acct.r2.cloudflarestorage.com/cards/cards/x.jpg")
    assert kwargs["data"] == b"data"
    headers = kwargs["headers"]
    assert headers["Authorization"].startswith("AWS4-HMAC-SHA256 Credential=AK/")
    assert "/auto/s3/aws4_request" in headers["Authorization"]
    assert headers["Content-Type"] == "image/jpeg" and "x-amz-date" in headers


def test_factory_builds_the_meta_channels_when_their_secrets_exist() -> None:
    env = {
        f"HERALD_{n}": "v" for k in ("threads", "facebook_page", "instagram") for n in REQUIRED[k]
    }
    sleeps = Sleeps()
    built = PublisherFactory(EnvSecrets(env), Recorder(), Clock(), sleeps).build()
    assert sorted(built) == ["facebook_page", "instagram", "threads"]
    assert PublisherFactory(EnvSecrets({}), Recorder(), Clock()).missing("instagram") == list(
        REQUIRED["instagram"]
    )


def test_instagram_removes_the_hosted_picture_once_it_has_published() -> None:
    r = Recorder({"id": "c1"}, {"status_code": "FINISHED"}, {"id": "m5"})
    publisher, _cards, host, _sleeps = instagram(r)
    p = post()
    publisher.publish(p)
    assert host.removed == [f"cards/{p.post_id()}.jpg"]


def test_instagram_removes_the_picture_even_when_publishing_fails() -> None:
    r = Recorder({"id": "c1"}, {"status_code": "ERROR"})
    publisher, _cards, host, _sleeps = instagram(r)
    with pytest.raises(RuntimeError, match="ERROR"):
        publisher.publish(post())
    assert len(host.removed) == 1


def test_a_failed_cleanup_never_turns_a_published_post_into_a_failure() -> None:
    class BrokenCleanup(FakeHost):
        def remove(self, key: str) -> None:
            raise OSError("R2 is down")

    r = Recorder({"id": "c1"}, {"status_code": "FINISHED"}, {"id": "m5"})
    publisher = InstagramPublisher("tok", "9", r, FakeCards(), BrokenCleanup(), Sleeps())
    assert publisher.publish(post()) == "m5"


def test_r2_removes_with_a_signed_delete() -> None:
    r = Recorder({})
    R2MediaHost("acct", "cards", "AK", "SK", "https://pub.example/", r, Clock()).remove(
        "cards/x.jpg"
    )
    method, url, kwargs = r.calls[0]
    assert (method, url) == ("DELETE", "https://acct.r2.cloudflarestorage.com/cards/cards/x.jpg")
    assert kwargs["data"] == b"" and "Content-Type" not in kwargs["headers"]
    assert kwargs["headers"]["Authorization"].startswith("AWS4-HMAC-SHA256 Credential=AK/")
