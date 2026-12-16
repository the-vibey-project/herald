from pathlib import Path

import pytest

from herald.infrastructure.local_media_host import LocalMediaHost


def test_it_writes_under_the_folder_overwrites_and_returns_the_path(tmp_path: Path) -> None:
    host = LocalMediaHost(tmp_path / "media-cache")
    path = host.upload("audiograms/abc.mp4", b"one", "video/mp4")
    assert Path(path) == (tmp_path / "media-cache" / "audiograms" / "abc.mp4").resolve()
    host.upload("audiograms/abc.mp4", b"two", "video/mp4")
    assert Path(path).read_bytes() == b"two"


def test_a_key_cannot_climb_out_of_the_folder(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        LocalMediaHost(tmp_path / "media-cache").upload("../escape.mp4", b"x", "video/mp4")


def test_remove_deletes_the_file_and_is_fine_when_it_is_already_gone(tmp_path: Path) -> None:
    host = LocalMediaHost(tmp_path / "media-cache")
    path = Path(host.upload("a/b.mp4", b"x", "video/mp4"))
    host.remove("a/b.mp4")
    assert not path.exists()
    host.remove("a/b.mp4")
