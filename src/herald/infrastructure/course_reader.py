"""Reads a course's lessons from the markdown manuscript the learn site is built from."""

import re
from pathlib import Path

from vibey.infrastructure.bootstrap.services.path_safety import PathSafety

from herald.application.interfaces.course_source_interface import CourseSourceInterface
from herald.domain.book_text import BookText, Chapter
from herald.domain.catalog import Course
from herald.domain.source_policy import SourcePolicy
from herald.infrastructure.markdown_prose import markdown_prose

_FRONT_MATTER = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)
_NATURAL = re.compile(r"(\d+)")


def _natural(name: str) -> list[object]:
    return [int(t) if t.isdigit() else t for t in _NATURAL.split(name)]


class CourseReader(CourseSourceInterface):
    """Reads ``<root>/<course>/manuscript/*.md`` under one root the source policy has approved."""

    def __init__(self, root: Path, policy: SourcePolicy | None = None) -> None:
        """Approve the root, or refuse it if it sits in a private folder."""
        (policy or SourcePolicy()).check_root(root.expanduser())
        self._root = root.expanduser().resolve()

    def read(self, course: Course) -> BookText:
        """Return one chapter per lesson, without front matter, formulas, code or lists."""
        folder = PathSafety.confine_to_root(
            self._root / course.slug / "manuscript", allowed_root=self._root
        )
        chapters: list[Chapter] = []
        for path in sorted(folder.glob("*.md"), key=lambda p: _natural(p.name)):
            prose = markdown_prose(_FRONT_MATTER.sub("", path.read_text(encoding="utf-8")))
            body = "\n\n".join(b for b in prose.split("\n\n") if "$" not in b)
            if body:
                chapters.append(Chapter(path.stem, body))
        if not chapters:
            raise FileNotFoundError(f"no lessons for {course.slug}")
        return BookText(course.slug, tuple(chapters))
