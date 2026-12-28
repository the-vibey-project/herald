"""Reads an open-source project's own README and contributor guide as plain prose."""

from pathlib import Path

from vibey.infrastructure.bootstrap.services.path_safety import PathSafety

from herald.application.interfaces.project_source_interface import ProjectSourceInterface
from herald.domain.book_text import BookText, Chapter
from herald.domain.catalog import OssProject
from herald.domain.source_policy import SourcePolicy
from herald.infrastructure.markdown_prose import markdown_prose

#: The documents whose words herald may rephrase for a project.
DOCUMENTS = ("README.md", "CONTRIBUTING.md")


class ProjectReader(ProjectSourceInterface):
    """Reads under one project root that the source policy has approved."""

    def __init__(self, root: Path, policy: SourcePolicy | None = None) -> None:
        """Approve the root, or refuse it if it sits in a private folder."""
        (policy or SourcePolicy()).check_root(root.expanduser())
        self._root = root.expanduser().resolve()

    def read(self, project: OssProject) -> BookText:
        """Return the README and contributor guide with markup, code and tables removed."""
        chapters: list[Chapter] = []
        for name in DOCUMENTS:
            path = PathSafety.confine_to_root(self._root / name, allowed_root=self._root)
            if path.is_file():
                body = markdown_prose(path.read_text(encoding="utf-8"))
                if body:
                    chapters.append(Chapter(name, body))
        if not chapters:
            raise FileNotFoundError(f"no README or CONTRIBUTING for {project.slug}")
        return BookText(project.slug, tuple(chapters))
