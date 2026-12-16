import pytest

from herald.application.generate_post import GeneratePost
from herald.application.interfaces.book_source_interface import BookSourceInterface
from herald.application.interfaces.course_source_interface import CourseSourceInterface
from herald.application.interfaces.llm_interface import LlmInterface
from herald.application.interfaces.project_source_interface import ProjectSourceInterface
from herald.application.interfaces.queue_interface import QueueInterface
from herald.domain.book_text import BookText, Chapter
from herald.domain.catalog import Asin, Book, BookFormat, Catalog, Course, Edition, OssProject
from herald.domain.channel_policy import ChannelMode, ChannelPolicy
from herald.domain.post import Post

PASSAGE = (
    "The river does not hurry, yet everything gets done, and the old man knew it well "
    "after sixty years of watching the water move past his door each morning."
)
BOOK = Book("b", "Title", "Sub", (Edition(BookFormat.KINDLE, Asin("B0TESTASIN"), 999),))
POLICY = ChannelPolicy("threads", ChannelMode.AUTO, 1, 250, 5, 500, 0)


class FakeSource(BookSourceInterface):
    def __init__(self, text: str = PASSAGE) -> None:
        self.text = BookText("b", (Chapter("c", text), Chapter("d", "z" * 3000)))

    def read(self, book: Book) -> BookText:
        return self.text


class FakeLlm(LlmInterface):
    """Writes ``reply`` as the draft and ``verdict`` when asked to fact-check it."""

    def __init__(self, reply: str, verdict: str = "OK") -> None:
        self.reply = reply
        self.verdict = verdict

    def complete(self, prompt: str) -> str:
        return self.verdict if "strict fact-checker" in prompt else self.reply


class FakeQueue(QueueInterface):
    def __init__(self, posts: list[Post] | None = None) -> None:
        self.posts = posts or []

    def enqueue(self, post: Post) -> None:
        self.posts.append(post)

    def due(self, now: int) -> list[Post]:
        return self.posts

    def all(self) -> list[Post]:
        return self.posts


GOOD = "The river never hurries and still gets there. Title shows what sixty years of mornings can teach. Read it today."


def run(reply: str, queue: FakeQueue | None = None, text: str = PASSAGE, verdict: str = "OK"):
    llm = FakeLlm(reply, verdict)
    use_case = GeneratePost(Catalog((BOOK,), (), ()), FakeSource(text), llm, queue or FakeQueue())
    return use_case.run("b", POLICY, 0, 99)


def test_good_post_gets_link_appended() -> None:
    result = run(GOOD)
    assert result.post is not None
    assert result.post.text.endswith(result.post.link)
    assert "utm_source=threads" in result.post.link and result.post.due_at == 99


def test_grounded_quote_is_allowed() -> None:
    assert (
        run(
            "“The river does not hurry, yet everything gets done” Title is full of it. Read it."
        ).post
        is not None
    )


def test_invented_quote_is_dropped() -> None:
    assert "quotation" in run("“The river rushes and nothing at all gets finished ever”").reason


def test_empty_and_overlong_drafts_dropped() -> None:
    assert "empty or longer" in run("   ").reason
    assert "empty or longer" in run("x" * 600).reason


def test_no_usable_passage() -> None:
    assert "no usable passage" in run("hi", text="too short").reason


def test_budget_spent_and_duplicate() -> None:
    quote = "“The river does not hurry, yet everything gets done” Title is full of it. Read it."
    spent = Post(
        "threads",
        "b",
        "passage",
        "“The river does not hurry, yet everything gets done”" * 100,
        "l",
        0,
    )
    assert "budget" in run(quote, FakeQueue([spent])).reason
    first = run(GOOD)
    assert first.post is not None
    assert "duplicate" in run(GOOD, FakeQueue([first.post])).reason


def test_unsupported_claim_is_dropped() -> None:
    result = run("A plain paraphrase.", verdict="UNSUPPORTED: she hears a quiet call")
    assert result.post is None and result.reason == "unsupported claim: she hears a quiet call"


def test_unclear_checker_reply_is_dropped() -> None:
    assert "not a clear OK" in run("A plain paraphrase.", verdict="Looks fine to me").reason


class ScriptedLlm(LlmInterface):
    """Answers drafts from a list, and always approves the fact-check."""

    def __init__(self, *drafts: str) -> None:
        self.drafts = list(drafts)
        self.prompts: list[str] = []

    def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return "OK" if "strict fact-checker" in prompt else self.drafts.pop(0)


def test_a_dropped_draft_is_retried_with_the_next_passage() -> None:
    second = "Why does patience matter? Title explains it. Read it."
    llm = ScriptedLlm("   ", second)
    use_case = GeneratePost(Catalog((BOOK,), (), ()), FakeSource(), llm, FakeQueue())
    result = use_case.run("b", POLICY, 0, 99, attempts=3)
    assert result.post is not None and second in result.post.text
    assert len(llm.drafts) == 0 and result.score >= 60


def test_every_attempt_failing_returns_the_last_reason() -> None:
    llm = ScriptedLlm("", "")
    use_case = GeneratePost(Catalog((BOOK,), (), ()), FakeSource(), llm, FakeQueue())
    result = use_case.run("b", POLICY, 0, 99, attempts=2)
    assert result.post is None and "empty or longer" in result.reason


def test_zero_attempts_makes_nothing() -> None:
    use_case = GeneratePost(Catalog((BOOK,), (), ()), FakeSource(), ScriptedLlm(), FakeQueue())
    assert use_case.run("b", POLICY, 0, 99, attempts=0).reason == "no attempts made"


def test_copying_without_quote_marks_is_dropped() -> None:
    copied = "He thought the river does not hurry, yet everything gets done, and the old man knew it well."
    assert run(copied).reason == "copies the source without quotation marks"


class FakeProjects(ProjectSourceInterface):
    def __init__(self, text: str = PASSAGE) -> None:
        self.text = BookText("v", (Chapter("README.md", text),))

    def read(self, project: OssProject) -> BookText:
        return self.text


VIBEY_GOOD = "Vibey keeps every agent step in an append-only ledger. Join the Vibey Discord."
PROJECT = OssProject(
    "v", "Vibey", "https://r", "https://discord.gg/example", "https://d", "an orchestrator"
)
DISCORD_BOT = ChannelPolicy("bluesky", ChannelMode.AUTO, 2, 300, 1, 400, 0)


def project_run(
    reply: str,
    queue: FakeQueue | None = None,
    projects: FakeProjects | None = None,
    verdict: str = "OK",
):
    use_case = GeneratePost(
        Catalog((BOOK,), (), (PROJECT,)),
        FakeSource(),
        FakeLlm(reply, verdict),
        queue or FakeQueue(),
        projects if projects is not None else FakeProjects(),
    )
    return use_case.run("v", DISCORD_BOT, 0, 99)


def test_project_post_links_to_the_discord_invite_with_tracking() -> None:
    result = project_run(VIBEY_GOOD)
    assert result.post is not None
    assert result.post.product_slug == "v" and result.post.angle == "community"
    assert result.score == 100
    assert result.post.link.startswith("https://discord.gg/example?")
    assert "utm_campaign=v" in result.post.link and "utm_content=community" in result.post.link


def test_project_text_may_be_quoted_from_anywhere_and_has_no_excerpt_budget() -> None:
    quote = (
        "“The river does not hurry, yet everything gets done” Vibey agrees. Join the Vibey Discord."
    )
    spent = Post("elsewhere", "v", "community", quote * 100, "l", 0)
    assert project_run(quote, FakeQueue([spent])).post is not None


def test_project_drafts_face_every_check() -> None:
    assert (
        "not in the source"
        in project_run("“The river rushes and nothing at all gets finished”").reason
    )
    assert "UNSUPPORTED" not in project_run("A plain note.", verdict="UNSUPPORTED: x").reason
    assert "unsupported claim" in project_run("A plain note.", verdict="UNSUPPORTED: x").reason


def test_a_project_without_a_source_is_a_missing_source() -> None:
    use_case = GeneratePost(
        Catalog((BOOK,), (), (PROJECT,)), FakeSource(), FakeLlm("x"), FakeQueue()
    )
    with pytest.raises(FileNotFoundError, match="no project source"):
        use_case.run("v", DISCORD_BOT, 0, 99)


def test_each_subject_tells_the_fact_checker_what_it_may_say_beyond_its_passage() -> None:
    seen: list[str] = []

    class Spy(FakeLlm):
        def complete(self, prompt: str) -> str:
            if "strict fact-checker" in prompt:
                seen.append(prompt)
            return super().complete(prompt)

    catalog = Catalog((BOOK,), (), (PROJECT,))
    use_case = GeneratePost(
        catalog, FakeSource(), Spy("A plain note."), FakeQueue(), FakeProjects()
    )
    use_case.run("v", DISCORD_BOT, 0, 99)
    use_case.run("b", POLICY, 0, 99)
    assert "join the project's Discord community" in seen[0] and "an orchestrator" in seen[0]
    assert "invitations to read are allowed" in seen[1]


def test_a_safe_but_dull_draft_is_dropped_for_quality_with_the_reasons() -> None:
    result = run("Imagine an amazing river. Title is a river.")
    assert result.post is None and result.score == 50
    assert "weak opening" in result.reason and "hype: amazing" in result.reason
    assert "no call to action" in result.reason


def test_a_draft_without_its_shape_is_dropped_not_mislabelled() -> None:
    use_case = GeneratePost(Catalog((BOOK,), (), ()), FakeSource(), FakeLlm(GOOD), FakeQueue())
    first = use_case.run("b", POLICY, 0, 99)
    second = use_case.run("b", POLICY, 1, 99)
    assert first.post is not None and first.post.angle == "hook_title"
    assert "utm_content=hook_title" in first.post.link
    assert second.post is None and second.reason == "not a question post"


def test_the_question_shape_is_posted_as_a_question_with_its_own_tracking() -> None:
    use_case = GeneratePost(Catalog((BOOK,), (), ()), FakeSource(), FakeLlm(QUESTION), FakeQueue())
    result = use_case.run("b", POLICY, 1, 99)
    assert result.post is not None and result.post.angle == "question"
    assert "utm_content=question" in result.post.link


QUESTION = "What does patience teach? Title answers it with sixty years of mornings. Read it."


def test_best_of_n_keeps_the_highest_scoring_candidate() -> None:
    dull = "The river never hurries and still gets there. Title shows what mornings teach."
    llm = ScriptedLlm(dull, QUESTION)
    use_case = GeneratePost(Catalog((BOOK,), (), ()), FakeSource(), llm, FakeQueue())
    best = use_case.run("b", POLICY, 0, 99, attempts=4, candidates=2)
    assert best.post is not None and QUESTION in best.post.text and best.score == 100


def test_it_stops_once_it_has_enough_candidates() -> None:
    llm = ScriptedLlm(GOOD, QUESTION)
    use_case = GeneratePost(Catalog((BOOK,), (), ()), FakeSource(), llm, FakeQueue())
    first = use_case.run("b", POLICY, 0, 99, attempts=5, candidates=1)
    assert first.post is not None and len(llm.drafts) == 1


def test_a_near_repeat_of_a_recent_post_on_the_channel_is_dropped() -> None:
    recent = Post("threads", "b", "hook_title", f"{GOOD}\nhttps://l", "https://l", 5)
    result = run(GOOD.replace("today", "now"), FakeQueue([recent]))
    assert result.post is None and "near repeat" in result.reason


def test_a_book_with_a_course_can_offer_its_free_chapter() -> None:
    course = Course("c", "Course", "https://u", "https://learn.example/free-chapter", "tag")
    with_course = Book("b", "Title", "Sub", BOOK.editions, course="c")
    catalog = Catalog((with_course,), (course,), ())
    free = "The river never hurries. The first chapter of the course on Title is free online. Start it today."
    use_case = GeneratePost(catalog, FakeSource(), FakeLlm(free), FakeQueue())
    result = use_case.run("b", POLICY, 2, 99)
    assert result.post is not None and result.post.angle == "free_chapter"
    assert result.post.link.startswith("https://learn.example/free-chapter?")
    assert "utm_content=free_chapter" in result.post.link


def test_trailing_spaces_from_markdown_line_breaks_are_removed() -> None:
    messy = "The river never hurries and still gets there.  \nTitle shows what mornings teach.   \nRead it today.  "
    result = run(messy)
    assert result.post is not None
    assert "  \n" not in result.post.text and not any(
        line != line.rstrip() for line in result.post.text.splitlines()
    )


LONG_FORM = ChannelPolicy("devto", ChannelMode.AUTO, 1, 10, 10, 100_000, 0, long_form=True)
_SENTENCE = "Slow work still gets done because the water never stops moving past the door. "
ARTICLE_DRAFT = (
    "What patience teaches a busy person\n\n"
    + _SENTENCE * 8
    + "\n\n## Why slow work wins\n\n"
    + _SENTENCE * 20
    + "\n\n## What to do on Monday\n\n"
    + _SENTENCE * 20
    + "\n\nTitle explores this at length, and you can read it today."
)


def article_run(reply: str, verdict: str = "OK", slug: str = "b"):
    use_case = GeneratePost(
        Catalog((BOOK,), (), (PROJECT,)),
        FakeSource(),
        FakeLlm(reply, verdict),
        FakeQueue(),
        FakeProjects(),
    )
    return use_case.run(slug, LONG_FORM, 0, 99)


def test_a_long_form_channel_gets_an_article_whose_first_line_is_its_title() -> None:
    result = article_run(ARTICLE_DRAFT)
    assert result.post is not None and result.post.angle == "article"
    assert result.post.text.startswith("What patience teaches a busy person\n")
    assert result.post.text.endswith(result.post.link) and "utm_source=devto" in result.post.link


def test_an_article_is_made_from_several_passages_and_asks_for_markdown() -> None:
    prompts: list[str] = []

    class Spy(FakeLlm):
        def complete(self, prompt: str) -> str:
            prompts.append(prompt)
            return super().complete(prompt)

    use_case = GeneratePost(Catalog((BOOK,), (), ()), FakeSource(), Spy(ARTICLE_DRAFT), FakeQueue())
    assert use_case.run("b", LONG_FORM, 0, 99).post is not None
    assert prompts[0].count(PASSAGE) == 3 and "in markdown" in prompts[0]


def test_a_blurb_is_not_an_article() -> None:
    assert article_run(GOOD).reason == "not a article post"


def test_an_article_faces_the_fact_check_and_the_quality_score() -> None:
    assert "unsupported claim" in article_run(ARTICLE_DRAFT, verdict="UNSUPPORTED: x").reason
    weak = ARTICLE_DRAFT.replace("What patience", "Imagine amazing must-read patience")
    weak = weak.replace(_SENTENCE, "Bodies built to respond to the. ", 1)
    assert "quality" in article_run(weak).reason


def test_a_project_has_no_article_shape_yet() -> None:
    assert article_run(ARTICLE_DRAFT, slug="v").reason == "no article shape for projects yet"


COPIED = ARTICLE_DRAFT.replace(
    _SENTENCE,
    "The river does not hurry, yet everything gets done, and the old man knew it well. ",
    1,
)


def article_with(*drafts: str) -> tuple[GeneratePost, ScriptedLlm]:
    llm = ScriptedLlm(*drafts)
    return GeneratePost(Catalog((BOOK,), (), ()), FakeSource(), llm, FakeQueue()), llm


def test_an_article_that_copies_is_sent_back_once_and_judged_again() -> None:
    use_case, llm = article_with(COPIED, ARTICLE_DRAFT)
    result = use_case.run("b", LONG_FORM, 0, 99)
    assert result.post is not None and "does not hurry" not in result.post.text
    assert "must be restated" in llm.prompts[1] and "does not hurry" in llm.prompts[1]


def test_an_article_that_keeps_copying_is_dropped_after_the_rewords() -> None:
    use_case, llm = article_with(COPIED, COPIED, COPIED)
    result = use_case.run("b", LONG_FORM, 0, 99)
    assert result.reason == "copies the source without quotation marks" and not llm.drafts


def test_a_reword_that_invents_a_quotation_is_dropped() -> None:
    invented = ARTICLE_DRAFT.replace(
        _SENTENCE, 'He said, "an invented sentence nobody wrote here." ', 1
    )
    use_case, _ = article_with(COPIED, invented)
    assert use_case.run("b", LONG_FORM, 0, 99).reason == "a quotation is not in the source text"


def test_a_blurb_that_copies_is_dropped_not_reworded() -> None:
    use_case, llm = article_with(f"{PASSAGE} Title. Read it.")
    assert use_case.run("b", POLICY, 0, 99).reason == "copies the source without quotation marks"
    assert len(llm.prompts) == 1


def test_a_bold_markdown_title_is_cleaned_before_it_is_published() -> None:
    use_case, _ = article_with(
        "## **What patience teaches a busy person**" + ARTICLE_DRAFT.split("\n", 1)[1]
    )
    result = use_case.run("b", LONG_FORM, 0, 99)
    assert result.post is not None
    assert result.post.text.startswith("What patience teaches a busy person\n")


LETTER_POLICY = ChannelPolicy(
    "newsletter", ChannelMode.AUTO, 1, 300, 5, 5000, 0, letter=True, min_gap_days=7
)
LETTER_DRAFT = (
    "What patience teaches a busy person\n\n"
    + _SENTENCE * 5
    + "\n\n"
    + _SENTENCE * 5
    + "\n\nTitle explores this at length, and you can read it today."
)


def letter_run(*drafts: str, verdict: str = "OK", slug: str = "b"):
    llm = ScriptedLlm(*drafts)
    if verdict != "OK":
        llm = FakeLlm(drafts[0], verdict)  # type: ignore[assignment]
    use_case = GeneratePost(
        Catalog((BOOK,), (), (PROJECT,)), FakeSource(), llm, FakeQueue(), FakeProjects()
    )
    return use_case.run(slug, LETTER_POLICY, 0, 99), llm


def test_a_newsletter_gets_a_letter_whose_first_line_is_its_subject() -> None:
    result, _ = letter_run(LETTER_DRAFT)
    assert result.post is not None and result.post.angle == "letter"
    assert result.post.text.startswith("What patience teaches a busy person\n")
    assert (
        result.post.text.endswith(result.post.link) and "utm_source=newsletter" in result.post.link
    )


def test_a_letter_is_made_from_two_passages_and_is_not_markdown() -> None:
    _, llm = letter_run(LETTER_DRAFT)
    assert isinstance(llm, ScriptedLlm)
    assert llm.prompts[0].count(PASSAGE) == 2 and "email newsletter letter" in llm.prompts[0]


def test_a_bold_subject_is_cleaned_and_a_blurb_is_not_a_letter() -> None:
    result, _ = letter_run(
        LETTER_DRAFT.replace("What patience", "**What patience", 1).replace(
            "busy person", "busy person**", 1
        )
    )
    assert result.post is not None and result.post.text.startswith("What patience teaches")
    assert letter_run(GOOD)[0].reason == "not a letter post"


def test_a_letter_faces_the_fact_check_and_the_quality_score() -> None:
    assert "unsupported claim" in letter_run(LETTER_DRAFT, verdict="UNSUPPORTED: x")[0].reason
    weak = LETTER_DRAFT.replace("What patience", "Imagine amazing must-read patience")
    assert "quality" in letter_run(weak)[0].reason


def test_a_project_has_no_letter_shape_yet() -> None:
    assert letter_run(LETTER_DRAFT, slug="v")[0].reason == "no letter shape for projects yet"


def test_a_letter_that_copies_is_sent_back_and_judged_again() -> None:
    copied = LETTER_DRAFT.replace(
        _SENTENCE,
        "The river does not hurry, yet everything gets done, and the old man knew it well. ",
        1,
    )
    result, llm = letter_run(copied, LETTER_DRAFT)
    assert result.post is not None and "does not hurry" not in result.post.text
    assert isinstance(llm, ScriptedLlm) and "must be restated" in llm.prompts[1]


COURSE = Course("cc", "Faith and Software", "https://learn/cc", "https://learn/cc/free", "Essays.")


def lesson_passage(lesson: int, number: int) -> str:
    return (
        f"Lesson {lesson} paragraph {number} explains how careful systems stay honest when "
        "nobody is watching them, and why that matters to people who build them for a living."
    )


class FakeCourses(CourseSourceInterface):
    """Three lessons of four passages each."""

    def read(self, course: Course) -> BookText:
        chapters = tuple(
            Chapter(f"l{n}", "\n\n".join(lesson_passage(n, k) for k in range(4))) for n in range(3)
        )
        return BookText(course.slug, chapters)


class PromptSpy(FakeLlm):
    def __init__(self, reply: str = "x") -> None:
        super().__init__(reply)
        self.prompts: list[str] = []

    def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return super().complete(prompt)


def course_run(llm: FakeLlm, policy: ChannelPolicy = POLICY, count: int = 0):
    use_case = GeneratePost(
        Catalog((BOOK,), (COURSE,), ()), FakeSource(), llm, FakeQueue(), None, FakeCourses()
    )
    return use_case.run("cc", policy, count, 99)


def test_a_course_post_links_to_the_course_and_calls_it_a_course() -> None:
    spy = PromptSpy("Why do careful systems stay honest? Faith and Software explains. Read it.")
    result = course_run(spy)
    assert result.post is not None and result.post.product_slug == "cc"
    assert (
        result.post.link.startswith("https://learn/cc?") and "utm_campaign=cc" in result.post.link
    )
    writer, checker = spy.prompts[0], spy.prompts[1]
    assert "promoting the course" in writer and "the book" not in writer
    assert "PASSAGE from a course" in checker and "Essays." in checker


def test_course_posts_walk_the_lessons_instead_of_staying_in_the_first() -> None:
    lessons = []
    for count in range(6):
        spy = PromptSpy()
        course_run(spy, count=count)
        lessons.append(spy.prompts[0].split("PASSAGE:\n")[1].split(" paragraph")[0])
    assert lessons == ["Lesson 0", "Lesson 1", "Lesson 2", "Lesson 0", "Lesson 1", "Lesson 2"]
    spy = PromptSpy()
    course_run(spy, count=3)  # the second time round, deeper into the lesson
    assert "paragraph 1" in spy.prompts[0]


def test_an_article_or_a_letter_from_a_course_stays_in_one_lesson() -> None:
    for policy, word in ((LONG_FORM, "article"), (LETTER_POLICY, "letter")):
        spy = PromptSpy()
        course_run(spy, policy, count=1)
        prompt = spy.prompts[0]
        assert "from the course 'Faith and Software" in prompt and word in prompt
        assert "Lesson 0" not in prompt and "Lesson 2" not in prompt


def test_a_course_without_a_source_is_a_missing_source() -> None:
    use_case = GeneratePost(
        Catalog((BOOK,), (COURSE,), ()), FakeSource(), FakeLlm("x"), FakeQueue()
    )
    with pytest.raises(FileNotFoundError, match="no course source"):
        use_case.run("cc", POLICY, 0, 99)
