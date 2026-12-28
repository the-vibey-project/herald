from typing import Any

from herald.domain.post import Post
from herald.infrastructure import requester as requester_module
from herald.infrastructure.channels.brevo_publisher import SUBJECT_MAX, BrevoPublisher
from herald.infrastructure.channels.linkedin_publisher import LinkedInPublisher
from herald.infrastructure.env_secrets import EnvSecrets
from herald.infrastructure.publisher_factory import DEFAULT_SENDER_NAME, REQUIRED, PublisherFactory
from tests.infrastructure.fakes import Recorder
from tests.infrastructure.test_channels import Clock

LINK = "https://www.amazon.com/dp/B0TESTLINK?utm_source=linkedin&utm_campaign=example_book"


def post(text: str = "A line about the book.") -> Post:
    return Post("c", "b", "hook_title", f"{text}\n{LINK}", LINK, 0)


def test_linkedin_escapes_every_reserved_character() -> None:
    publisher = LinkedInPublisher("t", "urn:li:person:1", Recorder())
    reserved = "|{}@[]()<>#\\*_~"
    assert publisher.escape(reserved) == "".join(f"\\{c}" for c in reserved)
    assert publisher.escape("plain text, 100%! ok?") == "plain text, 100%! ok?"


def test_linkedin_posts_publicly_with_the_required_headers_and_returns_the_urn() -> None:
    r = Recorder({}, headers={"x-restli-id": "urn:li:share:123"})
    result = LinkedInPublisher("tok", "urn:li:person:9", r, version="202611").publish(post())
    assert result == "urn:li:share:123"
    method, url, kwargs = r.calls[0]
    assert (method, url) == ("POST", "https://api.linkedin.com/rest/posts")
    assert kwargs["headers"] == {
        "Authorization": "Bearer tok",
        "Linkedin-Version": "202611",
        "X-Restli-Protocol-Version": "2.0.0",
    }
    body = kwargs["json"]
    assert body["author"] == "urn:li:person:9" and body["visibility"] == "PUBLIC"
    assert body["lifecycleState"] == "PUBLISHED"
    assert "utm\\_source=linkedin" in body["commentary"] and "example\\_book" in body["commentary"]


def brevo(r: Recorder) -> BrevoPublisher:
    return BrevoPublisher("key", 7, "me@example.com", "Ada", r)


def test_brevo_subject_is_the_first_line_cut_at_a_word() -> None:
    publisher = brevo(Recorder())
    assert publisher.subject(post("Short subject.")) == "Short subject."
    long = "word " * 40
    cut = publisher.subject(post(long))
    assert len(cut) <= SUBJECT_MAX + 1 and cut.endswith("…") and not cut.endswith(" …")


def test_brevo_body_escapes_html_links_the_book_and_has_the_unsubscribe_footer() -> None:
    html_body = brevo(Recorder()).body(post("Tom & Jerry <b>read</b> it."))
    assert "<h2>Tom &amp; Jerry &lt;b&gt;read&lt;/b&gt; it.</h2>" in html_body
    assert html_body.count(LINK.replace("&", "&amp;")) == 1  # the link line is not repeated as text
    assert 'href="' + LINK.replace("&", "&amp;") + '">Read more' in html_body
    assert "{{ unsubscribe }}" in html_body and "{{ mirror }}" in html_body


def test_brevo_creates_a_campaign_for_the_list_then_sends_it() -> None:
    r = Recorder({"id": 42}, {})
    assert brevo(r).publish(post()) == "42"
    (_, create_url, create), (_, send_url, send) = r.calls
    assert create_url == "https://api.brevo.com/v3/emailCampaigns"
    assert create["json"]["recipients"] == {"listIds": [7]}
    assert create["json"]["sender"] == {"name": "Ada", "email": "me@example.com"}
    assert create["headers"]["api-key"] == "key" and "herald" in create["json"]["name"]
    assert send_url == "https://api.brevo.com/v3/emailCampaigns/42/sendNow"
    assert send["headers"]["api-key"] == "key"


def test_the_factory_builds_linkedin_and_the_newsletter_with_a_default_sender_name() -> None:
    env = {
        "HERALD_LINKEDIN_TOKEN": "t",
        "HERALD_LINKEDIN_AUTHOR": "urn:li:person:1",
        "HERALD_BREVO_API_KEY": "k",
        "HERALD_BREVO_LIST_ID": "12",
        "HERALD_BREVO_SENDER_EMAIL": "me@example.com",
    }
    built = PublisherFactory(EnvSecrets(env), Recorder({"id": 1}, {}), Clock()).build()
    assert sorted(built) == ["linkedin", "newsletter"]
    assert DEFAULT_SENDER_NAME == "herald"
    built["newsletter"].publish(post())
    named = PublisherFactory(
        EnvSecrets({**env, "HERALD_BREVO_SENDER_NAME": "Someone"}),
        recorder := Recorder({"id": 1}, {}),
        Clock(),
    ).build()
    named["newsletter"].publish(post())
    assert recorder.calls[0][2]["json"]["sender"]["name"] == "Someone"
    operator = PublisherFactory(
        EnvSecrets({**env, "HERALD_OPERATOR_NAME": "Ada Author"}),
        recorder := Recorder({"id": 1}, {}),
        Clock(),
    ).build()
    operator["newsletter"].publish(post())
    assert recorder.calls[0][2]["json"]["sender"]["name"] == "Ada Author"


def test_required_secrets_cover_both_new_channels() -> None:
    assert REQUIRED["linkedin"] == ("LINKEDIN_TOKEN", "LINKEDIN_AUTHOR")
    assert "BREVO_LIST_ID" in REQUIRED["newsletter"]


def test_publishing_never_retries_a_post_automatically(monkeypatch: Any) -> None:
    seen: dict[str, Any] = {}

    def fake(method: str, url: str, **kwargs: Any) -> str:
        seen.update(method=method, url=url, **kwargs)
        return "response"

    monkeypatch.setattr(requester_module.Http, "request_with_retry", staticmethod(fake))
    monkeypatch.setattr(requester_module, "_STATE", {})
    assert requester_module.publish_request("POST", "https://x.test", timeout=3.0) == "response"
    session = seen["session"]
    assert session.get_adapter("https://x.test").max_retries.total == 0
    requester_module.publish_request("POST", "https://x.test")
    assert seen["session"] is session  # one session for the process
    assert requester_module.DEFAULT_REQUESTER is requester_module.publish_request


def test_a_non_numeric_brevo_list_id_is_a_clear_error() -> None:
    import pytest

    env = {
        "HERALD_BREVO_API_KEY": "k",
        "HERALD_BREVO_LIST_ID": "newsletter",
        "HERALD_BREVO_SENDER_EMAIL": "me@example.com",
    }
    with pytest.raises(ValueError, match="list's number"):
        PublisherFactory(EnvSecrets(env), Recorder(), Clock()).build()


def test_brevo_shows_the_subject_as_a_heading_then_the_letters_paragraphs_in_order() -> None:
    html_body = brevo(Recorder()).body(post("The subject\n\nFirst idea.\n\nSecond idea."))
    assert "<h2>The subject</h2><p>First idea.</p><p>Second idea.</p>" in html_body
    assert html_body.count("The subject") == 1 and SUBJECT_MAX == 78
