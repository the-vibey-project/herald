"""The port for the list of things only a person can do."""

from abc import ABC, abstractmethod

from herald.domain.digest import ManualTask


class ManualTaskRepositoryInterface(ABC):
    """Loads the manual to-do list."""

    @abstractmethod
    def load(self) -> list[ManualTask]:
        """Return the tasks in the order they should appear."""
