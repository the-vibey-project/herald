from pathlib import Path

from herald.domain.catalog import BookFormat
from herald.infrastructure.toml_catalog_repository import TomlCatalogRepository

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "config" / "herald.toml"
EXAMPLE = ROOT / "config" / "herald.toml"


def test_fixture_catalog_loads_with_unique_asins() -> None:
    catalog = TomlCatalogRepository(FIXTURE).load()
    assert len(catalog.books) == 6
    assert catalog.asin_count() == 18
    assert len({e.asin for b in catalog.books for e in b.editions}) == 18
    assert len(catalog.courses) == 2
    assert catalog.projects[0].slug == "vibey"


def test_fixture_catalog_details() -> None:
    catalog = TomlCatalogRepository(FIXTURE).load()
    rising = catalog.book("tide-book-one")
    assert rising.series is not None and rising.series.index == 1
    assert rising.edition(BookFormat.KINDLE).price_cents == 499
    assert catalog.book("craft-of-making").course == "craft-of-making"


def test_the_shipped_example_catalog_loads() -> None:
    catalog = TomlCatalogRepository(EXAMPLE).load()
    assert [b.slug for b in catalog.books] == ["example-book"]
    assert catalog.book("example-book").course == "example-course"
    assert catalog.projects[0].slug == "vibey"


def test_minimal_file(tmp_path: Path) -> None:
    path = tmp_path / "c.toml"
    path.write_text(
        '[[book]]\nslug="x"\ntitle="T"\nsubtitle="S"\n'
        '[book.edition]\nkindle = { asin = "B0TESTASIN", price = 1.5 }\n',
        encoding="utf-8",
    )
    catalog = TomlCatalogRepository(path).load()
    assert catalog.book("x").edition(BookFormat.KINDLE).price_cents == 150
    assert catalog.book("x").series is None


def test_project_weight_and_excluded_channels_are_read(tmp_path: Path) -> None:
    path = tmp_path / "h.toml"
    path.write_text(
        '[[project]]\nslug="v"\nname="V"\nrepo_url="r"\nchat_url="c"\ndocs_url="d"\npitch="p"\n'
        'weight=4\nnot_on=["discord"]\n',
        encoding="utf-8",
    )
    project = TomlCatalogRepository(path).load().project("v")
    assert project.weight == 4 and project.not_on == ("discord",)
