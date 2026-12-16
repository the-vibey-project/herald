"""The port for reading an open-source project's own words."""

from abc import ABC, abstractmethod

from herald.domain.book_text import BookText
from herald.domain.catalog import OssProject


class ProjectSourceInterface(ABC):
    """Reads the README and contributor docs of a project."""

    @abstractmethod
    def read(self, project: OssProject) -> BookText:
        """Return the project's text; raise ``FileNotFoundError`` if it has none."""
