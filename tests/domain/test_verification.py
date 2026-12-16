import pytest

from herald.domain.verification import SupportVerifier

v = SupportVerifier()


def test_prompt_contains_passage_and_draft() -> None:
    text = v.prompt("THE PASSAGE", "THE DRAFT")
    assert "strict fact-checker" in text and "THE PASSAGE" in text and "THE DRAFT" in text


@pytest.mark.parametrize("reply", ["OK", " ok. ", "Ok!\n"])
def test_bare_ok_is_supported(reply: str) -> None:
    assert v.verdict(reply) == (True, "")


def test_unsupported_reports_the_claim() -> None:
    assert v.verdict("UNSUPPORTED: she hears a call") == (False, "she hears a call")


@pytest.mark.parametrize("reply", ["", "OK but one claim is shaky", "Looks good"])
def test_anything_else_fails_closed(reply: str) -> None:
    assert v.verdict(reply) == (False, "the checker's reply was not a clear OK")


def test_the_allowance_is_part_of_the_prompt_and_differs_for_a_community_post() -> None:
    book = v.prompt("P", "D")
    community = v.prompt("P", "D", v.community_allowance("A free orchestrator."))
    assert v.BOOK_ALLOWANCE in book and "Discord" not in book
    assert "own description is allowed: A free orchestrator." in community
    assert "Discord community is allowed" in community and "invitations to read" not in community


def test_a_course_post_may_say_the_courses_own_tagline_and_the_checker_calls_it_a_course() -> None:
    allowance = SupportVerifier().course_allowance("84 short lessons.")
    assert "84 short lessons." in allowance and "invitations to read" in allowance
    prompt = SupportVerifier().prompt("passage", "draft", allowance, "course")
    assert "PASSAGE from a course" in prompt and "happens in the course" in prompt
