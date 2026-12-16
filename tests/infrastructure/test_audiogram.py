from collections.abc import Sequence
from pathlib import Path

import pytest

from herald.application.interfaces.audiogram_renderer_interface import (
    AudiogramRendererInterface,
)
from herald.application.interfaces.media_attacher_interface import MediaError
from herald.application.interfaces.media_host_interface import MediaHostInterface
from herald.domain.post import Post
from herald.infrastructure.audio_assets import AudioAssets
from herald.infrastructure.audiogram_attacher import MAX_BYTES, AudiogramAttacher
from herald.infrastructure.audiogram_renderer import (
    CLIP_SECONDS,
    AudiogramRenderer,
    run_ffmpeg,
)
from herald.infrastructure.env_secrets import EnvSecrets
from herald.infrastructure.publisher_factory import R2_SECRETS, PublisherFactory
from tests.infrastructure.fakes import Recorder
from tests.infrastructure.test_channels import Clock


def books(tmp_path: Path, slug: str = "wire", sample: bool = True, cover: bool = True) -> Path:
    folder = tmp_path / "audiobook" / slug
    folder.mkdir(parents=True)
    if sample:
        (folder / f"{slug}-retail-sample.mp3").write_bytes(b"mp3")
    if cover:
        (folder / f"{slug}-acx-cover-2400.jpg").write_bytes(b"jpg")
    return tmp_path


def test_assets_need_both_the_sample_and_the_cover(tmp_path: Path) -> None:
    assets = AudioAssets(books(tmp_path))
    assert assets.has("wire") and assets.find("wire")[0].name == "wire-retail-sample.mp3"
    assert not assets.has("nothing-here")
    only_cover = AudioAssets(books(tmp_path / "b", "x", sample=False))
    only_sample = AudioAssets(books(tmp_path / "c", "y", cover=False))
    assert not only_cover.has("x") and not only_sample.has("y")
    for missing, slug in ((only_cover, "x"), (only_sample, "y")):
        with pytest.raises(FileNotFoundError, match="no audiobook asset"):
            missing.find(slug)


def test_the_renderer_builds_one_vertical_video_command(tmp_path: Path) -> None:
    seen: list[Sequence[str]] = []

    def run(command: Sequence[str]) -> tuple[int, str]:
        seen.append(command)
        return 0, ""

    AudiogramRenderer("/bin/ffmpeg", run).render(Path("a.mp3"), Path("c.jpg"), Path("o.mp4"))
    command = list(seen[0])
    assert command[0] == "/bin/ffmpeg" and command[-1] == "o.mp4"
    assert command[command.index("-t") + 1] == str(CLIP_SECONDS)
    assert "1080x1920" in command[command.index("-filter_complex") + 1]
    assert command[command.index("-i") + 1] == "c.jpg"  # the cover loops as the picture
    assert "+faststart" in command


def test_a_failing_ffmpeg_raises_a_media_error_with_its_message() -> None:
    renderer = AudiogramRenderer("ffmpeg", lambda command: (1, "Invalid data found\n"))
    with pytest.raises(MediaError, match="ffmpeg exited 1: Invalid data found"):
        renderer.render(Path("a"), Path("c"), Path("o"))


def test_run_ffmpeg_returns_the_exit_code_and_stderr() -> None:
    code, errors = run_ffmpeg(["/bin/sh", "-c", "echo oops >&2; exit 3"])
    assert (code, errors.strip()) == (3, "oops")


class FakeRenderer(AudiogramRendererInterface):
    def __init__(self, size: int = 5) -> None:
        self.size = size

    def render(self, audio: Path, cover: Path, out: Path) -> None:
        out.write_bytes(b"v" * self.size)


class FakeHost(MediaHostInterface):
    def __init__(self) -> None:
        self.uploads: list[tuple[str, bytes, str]] = []
        self.removed: list[str] = []

    def upload(self, key: str, data: bytes, content_type: str) -> str:
        self.uploads.append((key, data, content_type))
        return f"https://cdn.example/{key}"

    def remove(self, key: str) -> None:
        self.removed.append(key)


def test_the_attacher_renders_hosts_and_links_the_video(tmp_path: Path) -> None:
    host = FakeHost()
    attacher = AudiogramAttacher(AudioAssets(books(tmp_path)), FakeRenderer(), host)
    post = Post("tiktok", "wire", "hook_title", "A caption.", "https://e.com", 0)
    assert attacher.has_media("wire") and not attacher.has_media("other")
    result = attacher.attach(post)
    assert result.media_url == f"https://cdn.example/audiograms/{post.post_id()}.mp4"
    assert host.uploads == [(f"audiograms/{post.post_id()}.mp4", b"vvvvv", "video/mp4")]
    assert result.text == post.text and result.post_id() == post.post_id()


def test_the_attacher_refuses_a_video_too_big_for_tiktok(tmp_path: Path) -> None:
    attacher = AudiogramAttacher(
        AudioAssets(books(tmp_path)), FakeRenderer(MAX_BYTES + 1), FakeHost()
    )
    with pytest.raises(MediaError, match="over the"):
        attacher.attach(Post("tiktok", "wire", "a", "t", "https://e.com", 0))


def test_the_factory_builds_a_media_host_only_with_every_r2_secret() -> None:
    env = {f"HERALD_{n}": "v" for n in R2_SECRETS}
    assert PublisherFactory(EnvSecrets(env), Recorder(), Clock()).media_host() is not None
    partial = {k: v for k, v in env.items() if k != "HERALD_R2_BUCKET"}
    assert PublisherFactory(EnvSecrets(partial), Recorder(), Clock()).media_host() is None
