"""A folder on this machine as a media host, for a draft you upload by hand."""

from pathlib import Path

from vibey.infrastructure.bootstrap.services.path_safety import PathSafety

from herald.application.interfaces.media_host_interface import MediaHostInterface


class LocalMediaHost(MediaHostInterface):
    """Writes under one folder; the "URL" is the file's path, which is all a human needs.

    Not for Instagram: Meta's servers fetch media from the public internet, so a path on this
    laptop is no use to them. TikTok is draft-only and you upload its video yourself.
    """

    def __init__(self, root: Path) -> None:
        """Take the folder, which is created on first use."""
        self._root = root.expanduser().resolve()

    def upload(self, key: str, data: bytes, content_type: str) -> str:
        """Write ``data`` to ``<root>/<key>`` (the same key overwrites) and return its path."""
        path = PathSafety.confine_to_root(self._root / key, allowed_root=self._root)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return str(path)

    def remove(self, key: str) -> None:
        """Delete ``<root>/<key>`` if it is there."""
        PathSafety.confine_to_root(self._root / key, allowed_root=self._root).unlink(
            missing_ok=True
        )
