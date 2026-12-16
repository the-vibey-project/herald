"""The port for reading a course's lessons."""

from abc import ABC, abstractmethod

from herald.domain.book_text import BookText
from herald.domain.catalog import Course


class CourseSourceInterface(ABC):
    """Reads the lesson text of a course that has no book behind it."""

    @abstractmethod
    def read(self, course: Course) -> BookText:
        """Return one chapter per lesson; raise ``FileNotFoundError`` if the course has none."""
