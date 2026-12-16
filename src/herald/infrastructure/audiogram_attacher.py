"""Gives a post an audiogram: render it from the book's sample, host it, attach the link."""

import dataclasses
import tempfile
from pathlib import Path

from herald.application.interfaces.audiogram_renderer_interface import (
    AudiogramRendererInterface,
)
from herald.application.interfaces.media_attacher_interface import (
    MediaAttacherInterface,
    MediaError,
)
from herald.application.interfaces.media_host_interface import MediaHostInterface
from herald.domain.post import Post
from herald.infrastructure.audio_assets import AudioAssets

#: TikTok takes a whole file in one request up to 64 MiB; stay well under so it stays simple.
MAX_BYTES = 60 * 1024 * 1024


class AudiogramAttacher(MediaAttacherInterface):
    """Runs on the Mac, where the audiobook files are; Actions only ever sees the hosted link."""

    def __init__(
        self,
        assets: AudioAssets,
        renderer: AudiogramRendererInterface,
        host: MediaHostInterface,
    ) -> None:
        """Take the file finder, the renderer and the host."""
        self._assets = assets
        self._renderer = renderer
        self._host = host

    def has_media(self, slug: str) -> bool:
        """Return whether the book has an audio sample and cover."""
        return self._assets.has(slug)

    def attach(self, post: Post) -> Post:
        """Render, upload under ``audiograms/<post id>.mp4`` and return the post with its link."""
        sample, cover = self._assets.find(post.product_slug)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "audiogram.mp4"
            self._renderer.render(sample, cover, out)
            data = out.read_bytes()
        if len(data) > MAX_BYTES:
            raise MediaError(f"audiogram is {len(data)} bytes, over the {MAX_BYTES} limit")
        url = self._host.upload(f"audiograms/{post.post_id()}.mp4", data, "video/mp4")
        return dataclasses.replace(post, media_url=url)
