import zipfile
from pathlib import Path

import pytest

from herald.domain.catalog import Asin, Book, BookFormat, Edition
from herald.infrastructure.book_reader import BookReader


def book(slug: str, manuscript: str | None) -> Book:
    return Book(
        slug,
        "T",
        "S",
        (Edition(BookFormat.KINDLE, Asin("B0TESTASIN"), 999),),
        manuscript=manuscript,
    )


def test_markdown_manuscript_skips_notes_and_reference(tmp_path: Path) -> None:
    folder = tmp_path / "manuscripts" / "m"
    folder.mkdir(parents=True)
    (folder / "00_phase1_claim.md").write_text("research notes")
    (folder / "11_bibliography.md").write_text("# Bib\nrefs")
    (folder / "10_second.md").write_text("# Two\nSecond body.")
    (folder / "2_first.md").write_text("# One\nFirst body.")
    (folder / "3_empty.md").write_text("# Empty\n")
    (folder / "4_untitled.md").write_text("No heading here.")
    text = BookReader(tmp_path).read(book("m", "m"))
    assert [c.title for c in text.chapters] == ["One", "Two", "4_untitled"] or [
        c.title for c in text.chapters
    ] == ["One", "4_untitled", "Two"]
    assert "research notes" not in text.full_text()


def make_epub(path: Path) -> None:
    def xhtml(title: str, *paragraphs: str) -> str:
        body = "".join(f"<p>{p}</p>" for p in paragraphs)
        return f"<html><body><h1>{title}</h1>{body}<span>ignored</span></body></html>"

    with zipfile.ZipFile(path, "w") as z:
        z.writestr("OEBPS/w-ch10.xhtml", xhtml("Ten", "Tenth chapter text."))
        z.writestr("OEBPS/w-ch2.xhtml", xhtml("Two", "Second  chapter\n text.", "More."))
        z.writestr("OEBPS/w-ch3.xhtml", "<html><body><h2></h2></body></html>")
        z.writestr("OEBPS/w-ch4.xhtml", "<html><body><p>No heading.</p></body></html>")
        z.writestr("OEBPS/w-li1.xhtml", xhtml("Legal", "Copyright page."))


def test_epub_fallback_reads_chapters_in_numeric_order(tmp_path: Path) -> None:
    make_epub(tmp_path / "w.epub")
    text = BookReader(tmp_path).read(book("w", None))
    assert [c.title for c in text.chapters] == ["Two", "OEBPS/w-ch4.xhtml", "Ten"]
    assert "Second chapter text.\n\nMore." in text.full_text()
    assert "Copyright" not in text.full_text()


def test_manuscript_name_without_folder_falls_back_to_epub(tmp_path: Path) -> None:
    make_epub(tmp_path / "w.epub")
    assert BookReader(tmp_path).read(book("w", "missing")).chapters


def test_missing_source_and_private_root(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        BookReader(tmp_path).read(book("nope", None))
    private = tmp_path / "Personal"
    private.mkdir()
    with pytest.raises(ValueError, match="private folder"):
        BookReader(private)


def test_real_sources_config_is_not_private() -> None:
    import tomllib

    from herald.domain.source_policy import SourcePolicy

    root = Path(__file__).resolve().parents[2] / "config" / "sources.toml"
    SourcePolicy().check_root(Path(tomllib.loads(root.read_text())["roots"]["books"]))
