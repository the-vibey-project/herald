"""The things herald markets: books, courses and the open-source project."""

import re
from dataclasses import dataclass
from enum import StrEnum

_ASIN = re.compile(r"[A-Z0-9]{10}")


class BookFormat(StrEnum):
    """A format a book is sold in on Amazon."""

    KINDLE = "kindle"
    PAPERBACK = "paperback"
    HARDCOVER = "hardcover"


@dataclass(frozen=True, slots=True)
class Asin:
    """An Amazon Standard Identification Number: ten uppercase letters or digits."""

    value: str

    def __post_init__(self) -> None:
        """Reject anything that is not a well-formed ASIN."""
        if not _ASIN.fullmatch(self.value):
            raise ValueError(f"not an ASIN: {self.value!r}")

    def url(self) -> str:
        """Return the product page address."""
        return f"https://www.amazon.com/dp/{self.value}"


@dataclass(frozen=True, slots=True)
class Edition:
    """One sellable format of a book."""

    format: BookFormat
    asin: Asin
    price_cents: int

    def __post_init__(self) -> None:
        """Reject a price that is not positive."""
        if self.price_cents <= 0:
            raise ValueError("price must be positive")


@dataclass(frozen=True, slots=True)
class Series:
    """A book's place in a series."""

    name: str
    index: int


@dataclass(frozen=True, slots=True)
class Book:
    """A published book. ``manuscript`` names its folder under the books root, if one exists."""

    slug: str
    title: str
    subtitle: str
    editions: tuple[Edition, ...]
    audience: tuple[str, ...] = ()
    series: Series | None = None
    course: str | None = None
    manuscript: str | None = None
    in_kdp_select: bool = True

    def __post_init__(self) -> None:
        """Require a Kindle edition (it is the one every post links to) and unique formats."""
        formats = [e.format for e in self.editions]
        if BookFormat.KINDLE not in formats:
            raise ValueError(f"{self.slug}: a Kindle edition is required")
        if len(set(formats)) != len(formats):
            raise ValueError(f"{self.slug}: duplicate format")

    def edition(self, book_format: BookFormat) -> Edition:
        """Return the edition in ``book_format``; raise if the book has none."""
        for candidate in self.editions:
            if candidate.format is book_format:
                return candidate
        raise KeyError(f"{self.slug} has no {book_format.value} edition")

    def kindle_url(self) -> str:
        """Return the Kindle product page, the default link in a post."""
        return self.edition(BookFormat.KINDLE).asin.url()


@dataclass(frozen=True, slots=True)
class Course:
    """A course."""

    slug: str
    title: str
    url: str
    free_chapter_url: str
    tagline: str


@dataclass(frozen=True, slots=True)
class OssProject:
    """The open-source project whose contributors herald is recruiting."""

    slug: str
    name: str
    repo_url: str
    chat_url: str
    docs_url: str
    pitch: str
    #: How many books' worth of airtime this project gets in the rotation.
    weight: int = 1
    #: Channels where promoting it makes no sense (the Discord invite on Discord itself).
    not_on: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Catalog:
    """Everything herald markets, with lookups that fail loudly on a typo."""

    books: tuple[Book, ...]
    courses: tuple[Course, ...]
    projects: tuple[OssProject, ...]

    def __post_init__(self) -> None:
        """Reject duplicate slugs and courses that books point at but do not exist."""
        slugs = [b.slug for b in self.books]
        if len(set(slugs)) != len(slugs):
            raise ValueError("duplicate book slug")
        course_slugs = {c.slug for c in self.courses}
        for book in self.books:
            if book.course is not None and book.course not in course_slugs:
                raise ValueError(f"{book.slug}: unknown course {book.course!r}")

    def standalone_courses(self) -> tuple[Course, ...]:
        """Courses with no book behind them: they are subjects in their own right (ADR 0018)."""
        linked = {b.course for b in self.books} | {b.slug for b in self.books}
        return tuple(c for c in self.courses if c.slug not in linked)

    def project(self, slug: str) -> OssProject:
        """Return the project called ``slug``."""
        for candidate in self.projects:
            if candidate.slug == slug:
                return candidate
        raise KeyError(slug)

    def book(self, slug: str) -> Book:
        """Return the book called ``slug``."""
        for candidate in self.books:
            if candidate.slug == slug:
                return candidate
        raise KeyError(slug)

    def course(self, slug: str) -> Course:
        """Return the course called ``slug``."""
        for candidate in self.courses:
            if candidate.slug == slug:
                return candidate
        raise KeyError(slug)

    def asin_count(self) -> int:
        """Return how many sellable editions the catalog holds."""
        return sum(len(b.editions) for b in self.books)
