"""Renders audiograms with ffmpeg: the cover, a gold waveform and the audio, 1080x1920."""

import subprocess  # nosec B404
from collections.abc import Callable, Sequence
from pathlib import Path

from herald.application.interfaces.audiogram_renderer_interface import (
    AudiogramRendererInterface,
)
from herald.application.interfaces.media_attacher_interface import MediaError

Runner = Callable[[Sequence[str]], tuple[int, str]]

CLIP_SECONDS = 40
#: cover over a navy background, a waveform keyed out of black, both on a vertical canvas.
FILTER = (
    "color=c=0x121A2C:s=1080x1920:r=25[bg];"
    "[0:v]scale=920:920[c];"
    "[1:a]showwaves=s=920x300:mode=cline:rate=25:colors=0xD6A848,colorkey=0x000000:0.1:0.0[w];"
    "[bg][c]overlay=80:300[t];"
    "[t][w]overlay=80:1330:shortest=1,format=yuv420p[v]"
)


def run_ffmpeg(command: Sequence[str]) -> tuple[int, str]:
    """Run ffmpeg and return ``(exit code, its error output)``.

    A module-level function because ``Runner`` is injected so tests never start ffmpeg. The
    command is assembled from our own constants and file paths, never from user input.
    """
    done = subprocess.run(  # noqa: S603  # nosec B603
        command, check=False, capture_output=True, text=True, timeout=300
    )
    return done.returncode, done.stderr


class AudiogramRenderer(AudiogramRendererInterface):
    """One fixed look: it is a brand asset, so it is code, not configuration."""

    def __init__(self, ffmpeg: str, run: Runner = run_ffmpeg) -> None:
        """Take the path to ffmpeg and the function that runs it."""
        self._ffmpeg = ffmpeg
        self._run = run

    def render(self, audio: Path, cover: Path, out: Path) -> None:
        """Make the video from the first ``CLIP_SECONDS`` of the sample."""
        code, errors = self._run(
            [
                self._ffmpeg, "-y", "-loglevel", "error",
                "-loop", "1", "-framerate", "25", "-i", str(cover),
                "-i", str(audio),
                "-t", str(CLIP_SECONDS),
                "-filter_complex", FILTER,
                "-map", "[v]", "-map", "1:a",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
                "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart",
                str(out),
            ]
        )  # fmt: skip
        if code != 0:
            raise MediaError(f"ffmpeg exited {code}: {errors.strip()[-300:]}")
