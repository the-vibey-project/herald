"""Smooth weighted round robin (vibey ADR-0005): a fair, deterministic rotation."""

from collections.abc import Mapping


class SmoothWeightedRoundRobin:
    """Picks keys in proportion to their weights, spread out rather than in bursts."""

    def __init__(self, weights: Mapping[str, int]) -> None:
        """Take the weights; every weight must be positive and there must be at least one."""
        if not weights:
            raise ValueError("at least one weight is required")
        if any(w <= 0 for w in weights.values()):
            raise ValueError("weights must be positive")
        self._weights = dict(weights)
        self._total = sum(self._weights.values())
        self._current = dict.fromkeys(self._weights, 0)

    def next(self) -> str:
        """Return the next key in the rotation."""
        for key, weight in self._weights.items():
            self._current[key] += weight
        chosen = max(self._current, key=lambda k: self._current[k])
        self._current[chosen] -= self._total
        return chosen
