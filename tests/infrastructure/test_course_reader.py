from pathlib import Path

import pytest

from herald.domain.catalog import Course
from herald.infrastructure.course_reader import CourseReader

COURSE = Course("c", "C", "https://c", "https://f", "tagline")


def lesson(root: Path, name: str, text: str) -> None:
    folder = root / "c" / "manuscript"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text)


def test_each_lesson_is_a_chapter_in_natural_order_without_front_matter(tmp_path: Path) -> None:
    lesson(tmp_path, "10_last.md", "---\ntitle: T\n---\n\nThe last lesson says goodbye.\n")
    lesson(tmp_path, "2_second.md", "## Heading\n\nThe second lesson teaches the middle.\n")
    lesson(
        tmp_path, "1_first.md", "---\ntitle: First\ntags: [a]\n---\n\nThe first lesson begins.\n"
    )
    text = CourseReader(tmp_path).read(COURSE)
    assert [c.title for c in text.chapters] == ["1_first", "2_second", "10_last"]
    assert text.chapters[0].text == "The first lesson begins."
    assert "title:" not in text.full_text() and "Heading" not in text.full_text()


def test_formulas_code_and_lists_are_not_prose(tmp_path: Path) -> None:
    lesson(
        tmp_path,
        "1.md",
        "State is a pure function of the ledger, $f(x) = y$.\n\nA real sentence stays.\n\n"
        "```py\nx = 1\n```\n\n- an item\n",
    )
    assert CourseReader(tmp_path).read(COURSE).full_text() == "A real sentence stays."


def test_a_course_with_no_prose_is_a_missing_source(tmp_path: Path) -> None:
    lesson(tmp_path, "1.md", "# Only a heading\n")
    with pytest.raises(FileNotFoundError, match="no lessons for c"):
        CourseReader(tmp_path).read(COURSE)
    with pytest.raises(FileNotFoundError, match="no lessons for c"):
        CourseReader(tmp_path / "nowhere").read(COURSE)


def test_the_course_reader_refuses_private_roots(tmp_path: Path) -> None:
    private = tmp_path / "Personal"
    private.mkdir()
    with pytest.raises(ValueError, match="private folder"):
        CourseReader(private)
