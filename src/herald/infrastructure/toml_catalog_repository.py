"""Reads the catalog from ``config/herald.toml``."""

import tomllib
from pathlib import Path
from typing import Any

from herald.application.interfaces.catalog_repository_interface import (
    CatalogRepositoryInterface,
)
from herald.domain.catalog import (
    Asin,
    Book,
    BookFormat,
    Catalog,
    Course,
    Edition,
    OssProject,
    Series,
)


class TomlCatalogRepository(CatalogRepositoryInterface):
    """A catalog kept in one TOML file, so adding a book is a config change."""

    def __init__(self, path: Path) -> None:
        """Remember where the file is."""
        self._path = path

    def load(self) -> Catalog:
        """Parse the file into domain objects."""
        data = tomllib.loads(self._path.read_text(encoding="utf-8"))
        return Catalog(
            books=tuple(self._book(b) for b in data.get("book", [])),
            courses=tuple(Course(**c) for c in data.get("course", [])),
            projects=tuple(self._project(p) for p in data.get("project", [])),
        )

    @staticmethod
    def _project(raw: dict[str, Any]) -> OssProject:
        return OssProject(**{**raw, "not_on": tuple(raw.get("not_on", ()))})

    def _book(self, raw: dict[str, Any]) -> Book:
        editions = tuple(
            Edition(BookFormat(fmt), Asin(spec["asin"]), round(spec["price"] * 100))
            for fmt, spec in raw["edition"].items()
        )
        series = raw.get("series")
        return Book(
            slug=raw["slug"],
            title=raw["title"],
            subtitle=raw["subtitle"],
            editions=editions,
            audience=tuple(raw.get("audience", [])),
            series=Series(series["name"], series["index"]) if series else None,
            course=raw.get("course"),
            manuscript=raw.get("manuscript"),
            in_kdp_select=raw.get("in_kdp_select", True),
        )
