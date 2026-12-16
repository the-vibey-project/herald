"""Reads the manual to-do list from ``config/manual_tasks.toml``."""

import tomllib
from pathlib import Path

from herald.application.interfaces.manual_task_repository_interface import (
    ManualTaskRepositoryInterface,
)
from herald.domain.digest import ManualTask


class TomlManualTaskRepository(ManualTaskRepositoryInterface):
    """The tasks, kept in config so adding one is not a code change."""

    def __init__(self, path: Path) -> None:
        """Remember where the file is."""
        self._path = path

    def load(self) -> list[ManualTask]:
        """Parse the file."""
        data = tomllib.loads(self._path.read_text(encoding="utf-8"))
        return [ManualTask(**task) for task in data.get("task", [])]
