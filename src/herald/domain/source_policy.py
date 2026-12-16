"""Which folders herald may read: never the operator's private ones (ADR 0005, AGENTS.md)."""

from collections.abc import Iterable
from pathlib import PurePath

#: Refused whatever the configuration says; ``private_folders`` in ``sources.toml`` adds to it.
DEFAULT_FORBIDDEN = frozenset({"personal"})


class SourcePolicy:
    """Refuses any source root that sits inside a private folder."""

    def __init__(self, extra: Iterable[str] = ()) -> None:
        """Forbid the defaults plus the operator's own ``extra`` folder names."""
        self._forbidden = DEFAULT_FORBIDDEN | {name.casefold() for name in extra}

    def check_root(self, root: PurePath) -> None:
        """Raise ``ValueError`` if any part of ``root`` names a forbidden folder."""
        for part in root.parts:
            if part.casefold() in self._forbidden:
                raise ValueError(f"source root {root} is inside the private folder {part!r}")
