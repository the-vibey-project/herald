import pytest

from herald.domain.excerpt_budget import ExcerptBudget


def test_limit_is_a_tenth_of_the_book() -> None:
    assert ExcerptBudget(100_000, 0).limit_chars() == 10_000


def test_remaining_shrinks_with_use() -> None:
    assert ExcerptBudget(100_000, 4_000).remaining_chars() == 6_000


def test_remaining_never_negative() -> None:
    assert ExcerptBudget(100, 50).remaining_chars() == 0


def test_can_spend_exact_remainder_but_not_more() -> None:
    budget = ExcerptBudget(1_000, 0)
    assert budget.can_spend(100)
    assert not budget.can_spend(101)


def test_negative_spend_is_refused() -> None:
    assert not ExcerptBudget(1_000, 0).can_spend(-1)


def test_spend_returns_new_budget() -> None:
    assert ExcerptBudget(1_000, 10).spend(40) == ExcerptBudget(1_000, 50)


def test_overspend_raises() -> None:
    with pytest.raises(ValueError, match="exceeds"):
        ExcerptBudget(1_000, 0).spend(101)
