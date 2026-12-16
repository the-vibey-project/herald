from herald.domain.rotation import BookRotation

SLUGS = ["a", "b", "c", "d"]


def test_the_least_served_for_its_weight_comes_first() -> None:
    assert BookRotation().order(SLUGS, {"a": 2, "b": 1, "c": 3, "d": 1}, {"c": 6})[0] == "c"


def test_a_fresh_channel_does_not_start_at_the_first_book_every_time() -> None:
    rotation = BookRotation()
    firsts = {rotation.order(SLUGS, {}, None, {"a": n})[0] for n in range(4)}
    assert firsts == set(SLUGS)


def test_ties_go_to_the_subject_used_least_on_other_channels() -> None:
    assert BookRotation().order(SLUGS, {}, None, {"a": 1, "b": 1, "c": 0, "d": 1})[0] == "c"


def test_nothing_to_order_is_an_empty_list() -> None:
    assert BookRotation().order([], {}) == []
