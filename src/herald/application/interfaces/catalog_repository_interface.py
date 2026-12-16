"""The port through which the application reads the catalog."""

from abc import ABC, abstractmethod

from herald.domain.catalog import Catalog


class CatalogRepositoryInterface(ABC):
    """Loads the catalog from wherever it is kept."""

    @abstractmethod
    def load(self) -> Catalog:
        """Return the catalog; raise ``ValueError`` when the source is malformed."""
