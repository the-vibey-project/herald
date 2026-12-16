import pytest

from herald.domain.catalog import (
    Asin,
    Book,
    BookFormat,
    Catalog,
    Course,
    Edition,
)


def edition(fmt: BookFormat = BookFormat.KINDLE, asin: str = "B0TESTASIN") -> Edition:
    return Edition(fmt, Asin(asin), 999)


def book(slug: str = "b", course: str | None = None, *editions: Edition) -> Book:
    return Book(slug, "T", "S", editions or (edition(),), course=course)


def test_asin_url() -> None:
    assert Asin("B0TESTASIN").url() == "https://www.amazon.com/dp/B0TESTASIN"


@pytest.mark.parametrize("bad", ["", "b0testasin", "B0TESTASI", "B0TESTASIN1", "B0TESTASI!"])
def test_bad_asin_rejected(bad: str) -> None:
    with pytest.raises(ValueError, match="not an ASIN"):
        Asin(bad)


def test_non_positive_price_rejected() -> None:
    with pytest.raises(ValueError, match="positive"):
        Edition(BookFormat.KINDLE, Asin("B0TESTASIN"), 0)


def test_book_requires_kindle() -> None:
    with pytest.raises(ValueError, match="Kindle"):
        book("b", None, edition(BookFormat.PAPERBACK))


def test_book_rejects_duplicate_format() -> None:
    with pytest.raises(ValueError, match="duplicate"):
        book("b", None, edition(), edition())


def test_edition_lookup_and_kindle_url() -> None:
    b = book("b", None, edition(), edition(BookFormat.HARDCOVER, "B0TESTHARD"))
    assert b.edition(BookFormat.HARDCOVER).asin.value == "B0TESTHARD"
    assert b.kindle_url().endswith("B0TESTASIN")


def test_missing_edition_raises() -> None:
    with pytest.raises(KeyError, match="paperback"):
        book().edition(BookFormat.PAPERBACK)


def test_catalog_lookups_and_count() -> None:
    course = Course("c", "C", "u", "f", "t")
    catalog = Catalog((book("a", "c"), book("b")), (course,), ())
    assert catalog.book("b").slug == "b"
    assert catalog.course("c") is course
    assert catalog.asin_count() == 2


def test_catalog_unknown_lookups_raise() -> None:
    catalog = Catalog((book("a"),), (), ())
    with pytest.raises(KeyError):
        catalog.book("zzz")
    with pytest.raises(KeyError):
        catalog.course("zzz")


def test_catalog_rejects_duplicate_slug() -> None:
    with pytest.raises(ValueError, match="duplicate book"):
        Catalog((book("a"), book("a")), (), ())


def test_catalog_rejects_unknown_course() -> None:
    with pytest.raises(ValueError, match="unknown course"):
        Catalog((book("a", "nope"),), (), ())


def test_course_lookup_skips_non_matching_courses() -> None:
    first, second = Course("c1", "C", "u", "f", "t"), Course("c2", "C", "u", "f", "t")
    assert Catalog((), (first, second), ()).course("c2") is second


def test_project_lookup_and_defaults() -> None:
    from herald.domain.catalog import Catalog, OssProject

    project = OssProject("v", "V", "https://r", "https://discord.gg/x", "https://d", "pitch")
    catalog = Catalog((), (), (project,))
    assert catalog.project("v") is project
    assert project.weight == 1 and project.not_on == ()
    with pytest.raises(KeyError):
        catalog.project("missing")


def test_a_course_with_no_book_behind_it_is_a_standalone_subject() -> None:
    def course(slug: str) -> Course:
        return Course(slug, slug, "https://c", "https://f", "t")

    catalog = Catalog(
        (book("a", "linked"), book("same-slug")),
        (course("linked"), course("same-slug"), course("alone")),
        (),
    )
    assert [c.slug for c in catalog.standalone_courses()] == ["alone"]
