"""Reads a book's text from its markdown manuscript, or from its EPUB when there is none."""

import re
import zipfile
from html.parser import HTMLParser
from pathlib import Path

from vibey.infrastructure.bootstrap.services.path_safety import PathSafety

from herald.application.interfaces.book_source_interface import BookSourceInterface
from herald.domain.book_text import BookText, Chapter
from herald.domain.catalog import Book
from herald.domain.source_policy import SourcePolicy

#: Research notes and reference matter that are not the book's prose.
_SKIP = re.compile(r"^00_phase|bibliograph|source_|_register|_matrix|^9\d_", re.IGNORECASE)
_CHAPTER = re.compile(r"ch(\d+)\.xhtml$")
_NATURAL = re.compile(r"(\d+)")


def _natural(path: str) -> list[object]:
    return [int(t) if t.isdigit() else t for t in _NATURAL.split(path)]


class _TextExtractor(HTMLParser):
    """Collects paragraph and heading text from an XHTML chapter."""

    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.paragraphs: list[str] = []
        self._buffer: list[str] = []
        self._tag = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("p", "h1", "h2", "h3"):
            self._tag = tag
            self._buffer = []

    def handle_data(self, data: str) -> None:
        if self._tag:
            self._buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == self._tag:
            text = " ".join("".join(self._buffer).split())
            if text and tag == "p":
                self.paragraphs.append(text)
            elif text and not self.title:
                self.title = text
            self._tag = ""


class BookReader(BookSourceInterface):
    """Reads under one books root that the source policy has approved."""

    def __init__(self, root: Path, policy: SourcePolicy | None = None) -> None:
        """Approve the root, or refuse it if it sits in a private folder."""
        (policy or SourcePolicy()).check_root(root.expanduser())
        self._root = root.expanduser().resolve()

    def read(self, book: Book) -> BookText:
        """Read the manuscript folder if there is one, else ``<slug>.epub``."""
        if book.manuscript:
            folder = PathSafety.confine_to_root(
                self._root / "manuscripts" / book.manuscript, allowed_root=self._root
            )
            if folder.is_dir():
                return self._markdown(book.slug, folder)
        epub = PathSafety.confine_to_root(self._root / f"{book.slug}.epub", allowed_root=self._root)
        if not epub.is_file():
            raise FileNotFoundError(f"no manuscript or EPUB for {book.slug}")
        return self._epub(book.slug, epub)

    @staticmethod
    def _markdown(slug: str, folder: Path) -> BookText:
        chapters: list[Chapter] = []
        for path in sorted(folder.glob("*.md"), key=lambda p: _natural(p.name)):
            if _SKIP.search(path.stem):
                continue
            lines = path.read_text(encoding="utf-8").splitlines()
            title = next((ln.lstrip("# ").strip() for ln in lines if ln.startswith("#")), path.stem)
            body = "\n".join(ln for ln in lines if not ln.startswith("#")).strip()
            if body:
                chapters.append(Chapter(title, body))
        return BookText(slug, tuple(chapters))

    @staticmethod
    def _epub(slug: str, path: Path) -> BookText:
        chapters: list[Chapter] = []
        with zipfile.ZipFile(path) as archive:
            names = sorted(
                (n for n in archive.namelist() if _CHAPTER.search(n)), key=lambda n: _natural(n)
            )
            for name in names:
                extractor = _TextExtractor()
                extractor.feed(archive.read(name).decode("utf-8"))
                if extractor.paragraphs:
                    chapters.append(
                        Chapter(extractor.title or name, "\n\n".join(extractor.paragraphs))
                    )
        return BookText(slug, tuple(chapters))
