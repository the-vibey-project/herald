from pathlib import PurePath

import pytest

from herald.domain.links import LinkBuilder
from herald.domain.prompt import PostPromptBuilder
from herald.domain.source_policy import SourcePolicy


def test_utm_adds_four_parameters_and_keeps_existing() -> None:
    url = LinkBuilder().utm(
        "https://www.amazon.com/dp/B0TESTASIN?x=1", "threads", "book", "passage"
    )
    assert url.startswith("https://www.amazon.com/dp/B0TESTASIN?x=1&utm_source=threads")
    assert "utm_content=passage" in url and "utm_campaign=book" in url


def test_prompt_contains_rules_and_passage() -> None:
    prompt = PostPromptBuilder().build("T", "S", "THE PASSAGE", 200, "x")
    assert "THE PASSAGE" in prompt and "at most 200 characters" in prompt and "'T: S'" in prompt


def test_source_policy() -> None:
    SourcePolicy().check_root(PurePath("/Users/a/Drive/Books"))
    with pytest.raises(ValueError, match="private folder"):
        SourcePolicy().check_root(PurePath("/Users/a/Drive/Personal/Books"))
    with pytest.raises(ValueError, match="private folder"):
        SourcePolicy().check_root(PurePath("/Users/a/Drive/Personal/Books"))
    # Folders the operator names in sources.toml are refused too, whatever their case.
    with pytest.raises(ValueError, match="private folder"):
        SourcePolicy(["Taxes"]).check_root(PurePath("/Users/a/Drive/taxes/Books"))
    SourcePolicy(["Taxes"]).check_root(PurePath("/Users/a/Drive/Books"))


def test_community_prompt_invites_people_and_forbids_inventing_the_server() -> None:
    prompt = PostPromptBuilder().build_community(
        "vibey", "an orchestrator", "THE PASSAGE", 250, "bluesky"
    )
    assert "Discord community of the open-source project vibey (an orchestrator)" in prompt
    assert "THE PASSAGE" in prompt and "at most 250 characters" in prompt
    assert "nothing about what is inside the Discord" in prompt


def test_only_x_has_a_draft_link() -> None:
    from herald.domain.links import LinkBuilder

    assert LinkBuilder().draft_link("tiktok", "hi") is None
    assert LinkBuilder().draft_link("x", "a b") == "https://x.com/intent/post?text=a%20b"


def test_the_article_prompt_hands_over_the_passages_and_asks_for_markdown() -> None:
    from herald.domain.shapes import PostShape

    prompt = PostPromptBuilder().build_article(
        "Title", "Sub", "P1\n\nP2", "devto", PostShape.ARTICLE
    )
    assert "PASSAGES:\nP1\n\nP2" in prompt and "in markdown" in prompt and "devto" in prompt


def test_the_reword_prompt_lists_every_copied_run_and_the_article() -> None:
    prompt = PostPromptBuilder().build_reword("T\n\nBody", ["run one", "run two"])
    assert "- run one\n- run two" in prompt and "ARTICLE:\nT\n\nBody" in prompt


def test_the_letter_prompt_asks_for_a_subject_line_and_draws_on_the_passages() -> None:
    from herald.domain.shapes import PostShape

    prompt = PostPromptBuilder().build_letter(
        "Title", "Sub", "P1\n\nP2", "newsletter", PostShape.LETTER
    )
    assert "PASSAGES:\nP1\n\nP2" in prompt and "email subject" in prompt
    assert "newsletter" in prompt and "markdown" not in prompt


def test_every_prompt_and_shape_names_what_it_is_about_a_course_is_not_a_book() -> None:
    from herald.domain.prompt import PostPromptBuilder
    from herald.domain.shapes import PostShape

    builder = PostPromptBuilder()
    for text in (
        builder.build("T", "S", "p", 200, "x", PostShape.QUESTION, "course"),
        builder.build_article("T", "S", "p", "x", PostShape.ARTICLE, "course"),
        builder.build_letter("T", "S", "p", "x", PostShape.LETTER, "course"),
        builder.build_reword("d", ["run"], "course"),
    ):
        assert "course" in text and "the book" not in text and "read the book" not in text
    assert "the book" in PostPromptBuilder().build("T", "S", "p", 200, "x")
