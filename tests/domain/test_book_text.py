from herald.domain.book_text import BookText, Chapter

LONG = "Water remembers every place it has been and carries that memory far downstream. " * 2


def book(*texts: str) -> BookText:
    return BookText("b", tuple(Chapter(f"c{i}", t) for i, t in enumerate(texts)))


def test_full_text_and_total() -> None:
    b = book("one", "two")
    assert b.full_text() == "one\n\ntwo" and b.total_chars() == 8


def test_opening_text_is_a_tenth() -> None:
    assert book("x" * 1000).opening_text() == "x" * 100


def test_opening_passages_filters_by_length_start_and_position() -> None:
    filler = "z" * 3000
    text = f"{LONG.strip()}\n\nshort\n\n# Heading style line that is long enough " + "q" * 100
    b = book(text, filler)
    assert b.opening_passages() == (LONG.strip(),)


def test_passage_beyond_the_tenth_is_excluded_and_quote_start_allowed() -> None:
    quoted = "“" + LONG.strip()
    b = book(quoted, "z" * 5000)
    assert b.opening_passages() == (quoted,)
    assert book("z" * 5000, LONG).opening_passages() == ()


def test_all_passages_are_not_limited_to_the_opening() -> None:
    b = book("z" * 5000, LONG.strip())
    assert b.opening_passages() == () and b.all_passages() == (LONG.strip(),)


def test_passages_by_chapter_keeps_each_chapter_apart_and_drops_the_empty_ones() -> None:
    other = "Fire teaches patience to anyone who sits beside it long enough to listen. " * 2
    b = book(f"{LONG.strip()}\n\n{other.strip()}", "too short to be a passage", other.strip())
    assert b.passages_by_chapter() == ((LONG.strip(), other.strip()), (other.strip(),))
