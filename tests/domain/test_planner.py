import pytest

from herald.domain.planner import SmoothWeightedRoundRobin


def test_proportions_and_smoothness() -> None:
    swrr = SmoothWeightedRoundRobin({"a": 5, "b": 1, "c": 1})
    picks = [swrr.next() for _ in range(7)]
    assert picks.count("a") == 5 and picks.count("b") == 1 and picks.count("c") == 1
    assert picks == ["a", "a", "b", "a", "c", "a", "a"]


def test_rejects_empty_and_non_positive() -> None:
    with pytest.raises(ValueError, match="at least one"):
        SmoothWeightedRoundRobin({})
    with pytest.raises(ValueError, match="positive"):
        SmoothWeightedRoundRobin({"a": 0})
