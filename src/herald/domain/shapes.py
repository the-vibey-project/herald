"""Fixed post shapes: the structure is the code's job, the content is the model's."""

import re
from enum import StrEnum

_FIRST_SENTENCE = re.compile(r"(?<=[.!?])[\"”’']?\s+")


#: An article shorter than this is a blurb with a heading, which dev.to's guidelines discourage.
MIN_ARTICLE_WORDS = 300
#: An article needs structure a reader can scan: at least this many ``## `` section headings.
MIN_ARTICLE_SECTIONS = 2
#: How many consecutive passages of the book an article is written from.
ARTICLE_PASSAGES = 3
#: A letter shorter than this is a note, longer than the ceiling stops being read in an inbox.
MIN_LETTER_WORDS = 120
MAX_LETTER_WORDS = 400
#: How many consecutive passages of the book a letter is written from: one idea, not a tour.
LETTER_PASSAGES = 2
#: Mail clients cut a subject line near here; Brevo's publisher shortens at the same length.
MAX_SUBJECT_CHARS = 78


class PostShape(StrEnum):
    """A recipe for a post whose structure the scorer can check."""

    HOOK_TITLE = "hook_title"
    QUESTION = "question"
    FREE_CHAPTER = "free_chapter"
    COMMUNITY = "community"
    ARTICLE = "article"
    LETTER = "letter"

    @property
    def long(self) -> bool:
        """Whether the shape is prose of several paragraphs, not a post of a few sentences."""
        return self in (PostShape.ARTICLE, PostShape.LETTER)

    @property
    def passages(self) -> int:
        """How many consecutive passages of the book a draft of this shape may draw on."""
        if self is PostShape.ARTICLE:
            return ARTICLE_PASSAGES
        return LETTER_PASSAGES if self is PostShape.LETTER else 1

    def instruction(self, name: str, kind: str = "book") -> str:
        """Return what the model must build, given the subject's ``name`` and ``kind``."""
        if self is PostShape.HOOK_TITLE:
            return (
                "Shape: one short, vivid opening line taken from or closely based on the "
                f"passage (a quote is best); then one sentence that names '{name}' and what "
                "a reader gets from it, using only the passage; then a short invitation to "
                "read it. Three sentences at most."
            )
        if self is PostShape.QUESTION:
            return (
                f"Shape: open with a single question the passage lets the {kind} answer; "
                f"answer it in one sentence using only the passage; then name '{name}' and "
                "invite the reader to read it. Three sentences at most."
            )
        if self is PostShape.FREE_CHAPTER:
            return (
                "Shape: one short, vivid opening line from the passage; then say that the "
                f"first chapter of the course based on '{name}' is free to read online, and "
                "invite the reader to start it. Three sentences at most."
            )
        if self is PostShape.ARTICLE:
            return (
                f"Shape: an article for readers who have not read the {kind}. Line one is the "
                "title: plain text, no '#', under 90 characters, about the idea in the passages "
                "and not an advertisement. Then a blank line and an introduction of two or three "
                "sentences. Then two or three sections, each starting with a line '## ' and a "
                "short heading, followed by one or two paragraphs that teach something, using "
                "only the passages. Then a one-sentence closing paragraph that names "
                f"'{name}' and invites the reader to read it, promising nothing about what the "
                f"{kind} contains or will do for them. At least {MIN_ARTICLE_WORDS} words."
            )
        if self is PostShape.LETTER:
            return (
                f"Shape: a short letter to email subscribers who may not have read the {kind}. "
                f"Line one is the email subject: plain text, no '#', no quotation marks, at most "
                f"{MAX_SUBJECT_CHARS} characters, about the one idea in the passages and not an "
                "advertisement. Then a blank line and three or four short paragraphs, in the "
                "author's voice, that teach that one idea using only the passages; state no "
                "personal history or event they do not contain. Then a one-sentence closing "
                f"paragraph that names '{name}' and invites the reader to read it, promising "
                f"nothing about what the {kind} contains or will do for them. No greeting, no "
                f"sign-off, no headings. Between {MIN_LETTER_WORDS} and {MAX_LETTER_WORDS} words."
            )
        return (
            "Shape: one concrete sentence on what the project does, using only the "
            f"passage; then invite developers to join the {name} Discord community. "
            "Two sentences at most."
        )

    def met(self, body: str, name: str) -> bool:
        """Return whether ``body`` has the structure this shape promises."""
        lowered = body.lower()
        named = name.lower() in lowered
        if self is PostShape.HOOK_TITLE:
            return named
        if self is PostShape.QUESTION:
            return _FIRST_SENTENCE.split(body.strip())[0].endswith("?") and named
        if self is PostShape.FREE_CHAPTER:
            return "free" in lowered
        if self is PostShape.ARTICLE:
            sections = sum(1 for line in body.splitlines() if line.startswith("## "))
            long_enough = len(body.split()) >= MIN_ARTICLE_WORDS
            return named and long_enough and sections >= MIN_ARTICLE_SECTIONS
        if self is PostShape.LETTER:
            subject = body.strip().split("\n", 1)[0]
            words = len(body.split())
            headed = any(line.startswith("#") for line in body.splitlines())
            fits = MIN_LETTER_WORDS <= words <= MAX_LETTER_WORDS
            return named and fits and len(subject) <= MAX_SUBJECT_CHARS and not headed
        return "discord" in lowered and named


BOOK_SHAPES = (PostShape.HOOK_TITLE, PostShape.QUESTION)
