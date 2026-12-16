import pytest

from herald.infrastructure.instance_url import instance_base_url


@pytest.mark.parametrize(
    "typed",
    [
        "mastodon.social",
        " mastodon.social/ ",
        "https://mastodon.social",
        "https://mastodon.social/",
    ],
)
def test_every_way_of_typing_an_instance_becomes_the_same_https_base(typed: str) -> None:
    assert instance_base_url(typed) == "https://mastodon.social"


def test_an_explicit_scheme_is_kept() -> None:
    assert instance_base_url("http://localhost:3000") == "http://localhost:3000"
