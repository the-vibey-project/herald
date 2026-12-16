from herald.domain.post import Post


def post(text: str = "hi", channel: str = "x") -> Post:
    return Post(channel, "b", "quote", text, "https://e.com", 0)


def test_id_is_stable_and_depends_on_content_and_channel() -> None:
    assert post().post_id() == post().post_id()
    assert post().post_id() != post("other").post_id()
    assert post().post_id() != post(channel="y").post_id()
    assert len(post().post_id()) == 16
