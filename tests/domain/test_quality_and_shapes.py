import pytest

from herald.domain.hook_rules import MAX_HOOK_WORDS, HookRules
from herald.domain.quality import QualityScorer
from herald.domain.shapes import BOOK_SHAPES, PostShape

scorer = QualityScorer(reserved={"vibey": "vibey"})
GOOD = (
    "The river never hurries and still gets there. Title shows what sixty years can teach. Read it."
)


def score(body: str, recent: tuple[str, ...] = (), room: int = 300) -> tuple[int, str]:
    result = scorer.score(body, "Title", room, recent)
    return result.points, "; ".join(result.notes)


def test_a_good_post_scores_full_marks() -> None:
    assert score(GOOD) == (100, "")


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("The river never hurries. Read it.", "never names 'Title'"),
        ("Imagine a river. Title is about it. Read it.", "weak opening: opens with 'imagine'"),
        ("A river. Title is about it. Nothing more to say.", "no call to action"),
        ("A river. Title is amazing. Read it.", "hype: amazing"),
        ("A. Title is B. It is C. It is D. It is E. Read it.", "sentences reads as an essay"),
    ],
)
def test_each_weakness_is_named(body: str, expected: str) -> None:
    points, notes = score(body)
    assert points < 100 and expected in notes


def test_long_sentences_and_a_crowded_post_are_marked_down() -> None:
    long = "word " * 26 + "Title. " + "word " * 26 + "read it."
    assert "average over 26 words" in score(long)[1]
    assert "uses almost all the room" in score(GOOD, room=len(GOOD) + 5)[1]


def test_a_near_repeat_of_a_recent_post_is_heavily_penalized_and_a_different_one_is_not() -> None:
    assert "near repeat" in score(GOOD, (GOOD.replace("Read it.", "Read it now."),))[1]
    assert score(GOOD, ("Completely different words about mountains and weather today.",)) == (
        100,
        "",
    )


def test_an_empty_body_scores_zero_without_crashing() -> None:
    assert score("")[0] < QualityScorer.MIN_SCORE


def test_hype_deduction_is_capped_and_points_never_go_negative() -> None:
    body = "Imagine this amazing must-read game-changing masterpiece. Nothing else."
    assert 0 <= score(body)[0] < QualityScorer.MIN_SCORE


def test_hook_rules_flag_weak_openers_and_overlong_first_sentences() -> None:
    rules = HookRules()
    assert rules.weakness("Discover the example book") == "opens with 'discover'"
    assert rules.weakness("“Dive into a story”") == "opens with 'dive into'"
    assert rules.weakness("Did you know a roofer needs a spool?") == "opens with 'did you know'"
    assert "first sentence runs" in (rules.weakness("word " * (MAX_HOOK_WORDS + 1)) or "")
    assert rules.weakness("They had done so every anniversary for twenty years.") is None


def test_every_shape_has_an_instruction_naming_its_subject_and_a_structure_test() -> None:
    for shape in (s for s in PostShape if not s.long):
        assert (
            "Shape:" in shape.instruction("Title")
            and "Three" in shape.instruction("Title")
            or "Two" in shape.instruction("Title")
        )
    assert PostShape.HOOK_TITLE.met("About Title.", "Title")
    assert not PostShape.HOOK_TITLE.met("About nothing.", "Title")
    assert PostShape.QUESTION.met("Why? Title says.", "Title")
    assert not PostShape.QUESTION.met("A statement. Title says why?", "Title")
    assert not PostShape.QUESTION.met("Why? Nobody says.", "Title")
    assert PostShape.FREE_CHAPTER.met("The first chapter is FREE.", "Title")
    assert not PostShape.FREE_CHAPTER.met("The first chapter costs.", "Title")
    assert PostShape.COMMUNITY.met("Vibey on Discord.", "Vibey")
    assert not PostShape.COMMUNITY.met("Vibey on Slack.", "Vibey")
    assert BOOK_SHAPES == (PostShape.HOOK_TITLE, PostShape.QUESTION)


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("Bodies built to respond to the. Title shows why. Read it.", "ends on 'the'"),
        ("Green exercise potential reductions heart disease. Title. Read it.", "pile of nouns"),
        ("Vibey holds the gate. Title shows why. Read it.", "belongs to another product"),
    ],
)
def test_fragments_and_borrowed_names_are_marked_down(body: str, expected: str) -> None:
    points, notes = score(body)
    assert expected in notes and points <= 60


def test_the_vibey_project_may_say_its_own_name() -> None:
    result = scorer.score("Vibey runs your agents. Read vibey docs.", "vibey", 300, ())
    assert not any("belongs" in note for note in result.notes)


def test_slogans_and_empty_sentences_are_not_fragments() -> None:
    from herald.domain.fluency import FluencyRules

    assert FluencyRules().problem("Read it now.") is None
    assert FluencyRules().problem("") is None


SENTENCE = "Slow work still gets done because the water never stops moving past the door. "
ARTICLE = (
    "What patience teaches a busy person\n\n"
    + SENTENCE * 8
    + "\n\n## Why slow work wins\n\n"
    + SENTENCE * 20
    + "\n\n## What to do on Monday\n\n"
    + SENTENCE * 20
    + "\n\nTitle explores this at length, and you can read it today."
)


def test_an_article_needs_its_name_length_and_sections() -> None:
    assert PostShape.ARTICLE.met(ARTICLE, "Title")
    assert not PostShape.ARTICLE.met(ARTICLE, "Nobody")
    assert not PostShape.ARTICLE.met("Title\n\n## One\n\n## Two\n\nShort.", "Title")
    assert not PostShape.ARTICLE.met(ARTICLE.replace("## ", ""), "Title")
    assert "At least 300 words" in PostShape.ARTICLE.instruction("Title")


def test_a_good_article_scores_full_marks() -> None:
    assert scorer.score_article(ARTICLE, "Title", ()).points == 100


@pytest.mark.parametrize(
    ("body", "recent", "expected"),
    [
        (ARTICLE.replace("Title", "It"), (), "never names"),
        (ARTICLE.replace("What patience", "Imagine patience"), (), "weak title"),
        (ARTICLE.replace(SENTENCE, "Bodies built to respond to the. ", 1), (), "fragment"),
        (ARTICLE.replace("patience", "amazing patience", 1), (), "hype"),
        (ARTICLE + " Vibey too.", (), "belongs to another product"),
        (ARTICLE, (ARTICLE,), "near repeat"),
    ],
)
def test_each_article_weakness_is_named(body: str, recent: tuple[str, ...], expected: str) -> None:
    result = scorer.score_article(body, "Title", recent)
    assert result.points < 100 and expected in "; ".join(result.notes)


LETTER = (
    "What patience teaches a busy person\n\n"
    + SENTENCE * 5
    + "\n\n"
    + SENTENCE * 5
    + "\n\nTitle explores this at length, and you can read it today."
)


def test_a_letter_needs_its_name_a_short_subject_a_fitting_length_and_no_headings() -> None:
    assert PostShape.LETTER.met(LETTER, "Title")
    assert not PostShape.LETTER.met(LETTER, "Nobody")
    assert not PostShape.LETTER.met("Subject\n\nTitle is a note.", "Title")
    assert not PostShape.LETTER.met(LETTER + (" " + SENTENCE) * 30, "Title")
    assert not PostShape.LETTER.met("word " * 79 + "\n" + LETTER.split("\n", 1)[1], "Title")
    assert not PostShape.LETTER.met(LETTER.replace("\n\nSlow", "\n\n## Slow", 1), "Title")
    assert "Between 120 and 400 words" in PostShape.LETTER.instruction("Title")


def test_a_letter_is_scored_as_long_prose_with_a_subject() -> None:
    assert scorer.score_article(LETTER, "Title", ()).points == 100
    weak = scorer.score_article(LETTER.replace("What patience", "Imagine patience"), "Title", ())
    assert "weak title" in weak.notes[0]


def test_only_articles_and_letters_are_long_and_each_says_how_many_passages_it_uses() -> None:
    assert [s for s in PostShape if s.long] == [PostShape.ARTICLE, PostShape.LETTER]
    assert (PostShape.ARTICLE.passages, PostShape.LETTER.passages) == (3, 2)
    assert all(s.passages == 1 for s in PostShape if not s.long)


def test_a_subject_may_use_a_reserved_name_its_own_description_contains() -> None:
    body = "Why do agents need a conductor? Vibey records every step in the course. Read it today."
    scorer = QualityScorer(reserved={"vibey": "vibey"})
    assert any("belongs to another" in n for n in scorer.score(body, "Course", 300, []).notes)
    allowed = scorer.score(body, "Course", 300, [], "A build-along with vibey.")
    assert not any("belongs to another" in n for n in allowed.notes)
    article = "A title about Course\n\nVibey records every step in this course for you."
    assert any("belongs to another" in n for n in scorer.score_article(article, "Course", []).notes)
    assert not any(
        "belongs to another" in n
        for n in scorer.score_article(article, "Course", [], "with vibey").notes
    )
