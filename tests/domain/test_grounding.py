from herald.domain.grounding import GroundingChecker

SRC = "He said, “The river does not hurry, yet everything gets done” and walked on."
g = GroundingChecker()


def test_finds_curly_and_straight_quotes_and_ignores_short_spans() -> None:
    text = 'Hello “short” and "a quotation that is long enough to count" and “also quite long enough here”'
    assert g.quotes(text) == [
        "a quotation that is long enough to count",
        "also quite long enough here",
    ]


def test_ellipsis_splits_segments() -> None:
    text = "“first segment that is long enough to count … second segment long enough to count too”"
    assert len(g.quotes(text)) == 2


def test_quote_chars() -> None:
    assert g.quote_chars("“The river does not hurry, yet everything gets done”") == len(
        "The river does not hurry, yet everything gets done"
    )


def test_grounded_quote_survives_case_space_and_quote_style() -> None:
    gen = '"the river  does not hurry, yet everything gets done"'
    assert g.ungrounded(gen, SRC) == []


def test_invented_quote_is_reported() -> None:
    gen = "“The river always hurries, and nothing is ever finished”"
    assert g.ungrounded(gen, SRC) == ["The river always hurries, and nothing is ever finished"]


BOOK = "Kate wore her green coat. She had her hands in the pockets and her chin on the collar, and the late light turned the river the color of a new penny."


def test_copy_without_quote_marks_is_found() -> None:
    draft = "Her hands in the pockets and her chin on the collar, and the late light was lovely."
    assert g.unquoted_copies(draft, BOOK) == [
        "her hands in the pockets and her chin on the collar and the late light"
    ]


def test_copy_inside_quote_marks_is_not_flagged_here() -> None:
    draft = "“She had her hands in the pockets and her chin on the collar” it says."
    assert g.unquoted_copies(draft, BOOK) == []


def test_short_overlap_and_paraphrase_are_fine() -> None:
    draft = "Kate wore her green coat while the river glowed like a new penny."
    assert g.unquoted_copies(draft, BOOK) == []


def test_two_separate_copied_runs_are_both_reported() -> None:
    draft = (
        "Kate wore her green coat. She had her hands in the pockets. Then something new. "
        "Her chin on the collar, and the late light turned the river the color."
    )
    assert len(g.unquoted_copies(draft, BOOK)) == 2
