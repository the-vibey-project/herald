"""Finds a book's public audio sample and its square cover in the audiobook folder."""

from pathlib import Path

from vibey.infrastructure.bootstrap.services.path_safety import PathSafety


class AudioAssets:
    """The retail sample is already cut for public use, so audiograms only ever quote that."""

    def __init__(self, books_root: Path) -> None:
        """Remember the Books folder."""
        self._root = books_root

    def has(self, slug: str) -> bool:
        """Return whether both files exist for ``slug``."""
        return all(path.is_file() for path in self._paths(slug))

    def find(self, slug: str) -> tuple[Path, Path]:
        """Return ``(sample, cover)``; raise ``FileNotFoundError`` if either is missing."""
        sample, cover = self._paths(slug)
        for path in (sample, cover):
            if not path.is_file():
                raise FileNotFoundError(f"no audiobook asset {path.name} for {slug}")
        return sample, cover

    def _paths(self, slug: str) -> tuple[Path, Path]:
        folder = self._root / "audiobook" / slug
        return (
            PathSafety.confine_to_root(
                folder / f"{slug}-retail-sample.mp3", allowed_root=self._root
            ),
            PathSafety.confine_to_root(
                folder / f"{slug}-acx-cover-2400.jpg", allowed_root=self._root
            ),
        )
