"""The port for reading a book's text."""

from abc import ABC, abstractmethod

from herald.domain.book_text import BookText
from herald.domain.catalog import Book


class BookSourceInterface(ABC):
    """Reads the text of a book from wherever it is kept."""

    @abstractmethod
    def read(self, book: Book) -> BookText:
        """Return the book's text; raise ``FileNotFoundError`` if no source exists."""
