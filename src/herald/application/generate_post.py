"""Generate one grounded post for a book or project, or say exactly why it was dropped (ADR 0005)."""

from collections.abc import Callable
from dataclasses import dataclass

from herald.application.interfaces.book_source_interface import BookSourceInterface
from herald.application.interfaces.course_source_interface import CourseSourceInterface
from herald.application.interfaces.llm_interface import LlmInterface
from herald.application.interfaces.project_source_interface import ProjectSourceInterface
from herald.application.interfaces.queue_interface import QueueInterface
from herald.domain.book_text import BookText
from herald.domain.catalog import Catalog
from herald.domain.channel_policy import ChannelPolicy
from herald.domain.excerpt_budget import ExcerptBudget
from herald.domain.grounding import GroundingChecker
from herald.domain.links import LinkBuilder
from herald.domain.post import Post
from herald.domain.prompt import PostPromptBuilder
from herald.domain.quality import QualityScorer
from herald.domain.shapes import BOOK_SHAPES, PostShape
from herald.domain.verification import SupportVerifier


@dataclass(frozen=True, slots=True)
class Generated:
    """Either a post and its quality score, or the reason none was made."""

    post: Post | None
    reason: str = ""
    score: int = 0


@dataclass(frozen=True, slots=True)
class _Subject:
    """What one post is about, and the rules that depend on what that is."""

    slug: str
    name: str
    text: BookText
    passages: tuple[str, ...]
    source: str  # the only text a quotation may come from
    budgeted: bool  # books are capped by KDP Select; an MIT project's README is not
    shapes: tuple[PostShape, ...]
    link: Callable[[PostShape], str]
    allowance: Callable[[PostShape], str]  # what the fact-checker lets a draft say
    prompt: Callable[[str, int, PostShape], str]
    #: A project has no article or letter shape yet; those channels get a reason, not a post.
    articles: bool = True
    about: str = ""  # its own description: a name in it is the subject's to use
    kind: str = "book"  # what the prompts call it: a course is not a book
    #: Which passage a post starts from, given how many posts it already has; a course walks
    #: lesson by lesson, so that nothing but the first lesson is ever drawn on.
    start: Callable[[int], int] = lambda count: count


class GeneratePost:
    """Writes the best of several checked drafts for a book or a project."""

    #: How many recent posts on a channel a new one must not repeat.
    RECENT = 10
    #: How many times an article's copied runs may be sent back to be restated.
    REWORDS = 2

    def __init__(
        self,
        catalog: Catalog,
        source: BookSourceInterface,
        llm: LlmInterface,
        queue: QueueInterface,
        projects: ProjectSourceInterface | None = None,
        courses: CourseSourceInterface | None = None,
    ) -> None:
        """Take the ports; nothing here builds an adapter (ADR 0002)."""
        self._catalog = catalog
        self._source = source
        self._llm = llm
        self._queue = queue
        self._projects = projects
        self._courses = courses
        self._grounding = GroundingChecker()
        self._verifier = SupportVerifier()
        names = {project.name.lower(): project.name.lower() for project in catalog.projects}
        self._scorer = QualityScorer(reserved=names)

    def run(
        self,
        slug: str,
        policy: ChannelPolicy,
        passage_index: int,
        due_at: int,
        attempts: int = 1,
        candidates: int = 1,
    ) -> Generated:
        """Make one post: try up to ``attempts`` passages, keep the best of ``candidates`` winners.

        A draft must pass the safety checks (quotes, copying, facts, budget, duplicates) and
        score at least ``QualityScorer.MIN_SCORE``. Dropping costs nothing because the model
        runs locally, so persistence is cheap. Passages and shapes rotate together.
        """
        subject = self._subject(slug, policy)
        if (policy.long_form or policy.letter) and not subject.articles:
            kind = "article" if policy.long_form else "letter"
            return Generated(None, f"no {kind} shape for projects yet")
        if not subject.passages:
            return Generated(None, "no usable passage")
        winners: list[Generated] = []
        last = Generated(None, "no attempts made")
        for offset in range(attempts):
            shape = subject.shapes[(passage_index + offset) % len(subject.shapes)]
            passage = self._material(subject, shape, passage_index + offset)
            result = self._attempt(subject, passage, shape, policy, due_at)
            if result.post is None:
                last = result
                continue
            winners.append(result)
            if len(winners) >= candidates:
                break
        return max(winners, key=lambda g: g.score) if winners else last

    @staticmethod
    def _material(subject: _Subject, shape: PostShape, index: int) -> str:
        """The text a draft may draw on: one passage, or a run of them for an article or letter."""
        passages = subject.passages
        first = subject.start(index)
        return "\n\n".join(
            passages[(first + step) % len(passages)] for step in range(shape.passages)
        )

    def _subject(self, slug: str, policy: ChannelPolicy) -> _Subject:
        builder = PostPromptBuilder()
        links = LinkBuilder()
        if any(p.slug == slug for p in self._catalog.projects):
            if self._projects is None:
                raise FileNotFoundError(f"no project source configured for {slug}")
            project = self._catalog.project(slug)
            text = self._projects.read(project)
            return _Subject(
                slug,
                project.name,
                text,
                text.all_passages(),
                text.full_text(),
                False,
                (PostShape.COMMUNITY,),
                lambda shape: links.utm(project.chat_url, policy.name, slug, shape.value),
                lambda shape: self._verifier.community_allowance(project.pitch),
                lambda passage, room, shape: builder.build_community(
                    project.name, project.pitch, passage, room, policy.name, shape
                ),
                articles=False,
            )
        if any(c.slug == slug for c in self._catalog.standalone_courses()):
            return self._course_subject(slug, policy)
        book = self._catalog.book(slug)
        text = self._source.read(book)
        course = self._catalog.course(book.course) if book.course else None
        shapes: tuple[PostShape, ...] = (
            (*BOOK_SHAPES, PostShape.FREE_CHAPTER) if course else BOOK_SHAPES
        )
        if policy.long_form:
            shapes = (PostShape.ARTICLE,)
        if policy.letter:
            shapes = (PostShape.LETTER,)

        def link(shape: PostShape) -> str:
            url = (
                course.free_chapter_url
                if course and shape is PostShape.FREE_CHAPTER
                else book.kindle_url()
            )
            return links.utm(url, policy.name, slug, shape.value)

        def allowance(shape: PostShape) -> str:
            extra = (
                SupportVerifier.FREE_CHAPTER_ALLOWANCE if shape is PostShape.FREE_CHAPTER else ""
            )
            return SupportVerifier.BOOK_ALLOWANCE + extra

        return _Subject(
            slug,
            book.title,
            text,
            text.opening_passages(),
            text.opening_text(),
            True,
            shapes,
            link,
            allowance,
            lambda passage, room, shape: (
                builder.build_article(book.title, book.subtitle, passage, policy.name, shape)
                if shape is PostShape.ARTICLE
                else builder.build_letter(book.title, book.subtitle, passage, policy.name, shape)
                if shape is PostShape.LETTER
                else builder.build(book.title, book.subtitle, passage, room, policy.name, shape)
            ),
        )

    def _course_subject(self, slug: str, policy: ChannelPolicy) -> _Subject:
        """A course with no book behind it: lessons are the text, the course page is the link."""
        if self._courses is None:
            raise FileNotFoundError(f"no course source configured for {slug}")
        course = self._catalog.course(slug)
        text = self._courses.read(course)
        builder = PostPromptBuilder()
        shapes: tuple[PostShape, ...] = BOOK_SHAPES
        if policy.long_form:
            shapes = (PostShape.ARTICLE,)
        if policy.letter:
            shapes = (PostShape.LETTER,)
        groups = text.passages_by_chapter()
        passages = tuple(passage for group in groups for passage in group)
        sizes = [len(group) for group in groups]
        firsts = [sum(sizes[:i]) for i in range(len(sizes))]

        def start(count: int) -> int:
            # Post n begins in lesson n, then goes deeper into it once every lesson has been
            # used; it stops three short of a lesson's end, so an article stays in one lesson.
            lesson = count % len(sizes)
            return firsts[lesson] + (count // len(sizes)) % max(1, sizes[lesson] - 2)

        links = LinkBuilder()
        return _Subject(
            slug,
            course.title,
            text,
            passages,
            text.full_text(),
            True,  # a course's words are capped like a book's: never more than a tenth quoted
            shapes,
            lambda shape: links.utm(course.url, policy.name, slug, shape.value),
            lambda shape: self._verifier.course_allowance(course.tagline),
            lambda passage, room, shape: (
                builder.build_article(
                    course.title, course.tagline, passage, policy.name, shape, "course"
                )
                if shape is PostShape.ARTICLE
                else builder.build_letter(
                    course.title, course.tagline, passage, policy.name, shape, "course"
                )
                if shape is PostShape.LETTER
                else builder.build(
                    course.title, course.tagline, passage, room, policy.name, shape, "course"
                )
            ),
            about=course.tagline,
            kind="course",
            start=start,
        )

    @staticmethod
    def _tidy(raw: str, shape: PostShape) -> str:
        """Plain text lines; a long shape's title also loses the '#' and bold marks models add."""
        lines = [line.rstrip() for line in raw.strip().splitlines()]
        if shape.long and lines:
            lines[0] = lines[0].strip("#* ").strip()
        return "\n".join(lines)

    def _reworded(self, draft: str, source: str, shape: PostShape, kind: str) -> str:
        """Ask for the copied runs of an article or letter to be restated; every check runs again.

        Long prose drawn from several passages nearly always lifts a run. Blurbs are too short
        to be worth it: they are dropped, as before. The result gets no leniency: it is judged
        by the same checks as any draft.
        """
        if not shape.long:
            return draft
        for _ in range(self.REWORDS):
            copies = self._grounding.unquoted_copies(draft, source)
            if not copies:
                break
            raw = self._llm.complete(PostPromptBuilder().build_reword(draft, copies, kind))
            draft = self._tidy(raw, shape)
        return draft

    def _attempt(
        self,
        subject: _Subject,
        passage: str,
        shape: PostShape,
        policy: ChannelPolicy,
        due_at: int,
    ) -> Generated:
        link = subject.link(shape)
        room = policy.max_chars - len(link) - 1
        raw = self._llm.complete(subject.prompt(passage, room, shape))
        # Models end lines with two spaces (a markdown line break); a post is plain text.
        draft = self._tidy(raw, shape)
        if not draft or len(draft) > room:
            return Generated(None, "draft is empty or longer than the channel allows")
        if self._grounding.ungrounded(draft, subject.source):
            return Generated(None, "a quotation is not in the source text")
        if self._grounding.unquoted_copies(draft, subject.source):
            draft = self._reworded(draft, subject.source, shape, subject.kind)
            if self._grounding.unquoted_copies(draft, subject.source):
                return Generated(None, "copies the source without quotation marks")
            if self._grounding.ungrounded(draft, subject.source):
                return Generated(None, "a quotation is not in the source text")
        verdict_prompt = self._verifier.prompt(
            passage, draft, subject.allowance(shape), subject.kind
        )
        supported, why = self._verifier.verdict(self._llm.complete(verdict_prompt))
        if not supported:
            return Generated(None, f"unsupported claim: {why}")
        if not shape.met(
            draft, subject.name
        ):  # the link is tagged with the shape, so it must be true
            return Generated(None, f"not a {shape.value} post")
        posts = self._queue.all()
        existing = [p for p in posts if p.product_slug == subject.slug]
        if subject.budgeted:
            used = sum(self._grounding.quote_chars(p.text) for p in existing)
            budget = ExcerptBudget(subject.text.total_chars(), used)
            if not budget.can_spend(self._grounding.quote_chars(draft)):
                return Generated(None, "the book's excerpt budget is spent")
        post = Post(policy.name, subject.slug, shape.value, f"{draft}\n{link}", link, due_at)
        if any(p.post_id() == post.post_id() for p in existing):
            return Generated(None, "duplicate of a queued post")
        recent = [
            p.text.rsplit("\n", 1)[0]
            for p in sorted(posts, key=lambda p: p.due_at)
            if p.channel == policy.name
        ][-self.RECENT :]
        score = (
            self._scorer.score_article(draft, subject.name, recent, subject.about)
            if shape.long
            else self._scorer.score(draft, subject.name, room, recent, subject.about)
        )
        if score.points < self._scorer.MIN_SCORE:
            return Generated(
                None, f"quality {score.points}: {'; '.join(score.notes)}", score.points
            )
        return Generated(post, score=score.points)
