"""A second pass that drops any draft claiming more than its source passage says (ADR 0005)."""

_OK = "ok"
_UNSUPPORTED = "unsupported:"


class SupportVerifier:
    """Builds the fact-check prompt and reads the verdict, failing closed."""

    #: What a post may say that no passage could support: that readers should read the book.
    BOOK_ALLOWANCE = "Titles, subtitles and invitations to read are allowed."

    def community_allowance(self, pitch: str) -> str:
        """What a community post may say beyond its passage: the project's own pitch, from config,
        and the invitation to its Discord (where the people who build or use it meet)."""
        return (
            f"The project's own description is allowed: {pitch} An invitation to join the "
            "project's Discord community is allowed, including the statement that people who "
            "build or use the project meet there."
        )

    def course_allowance(self, tagline: str) -> str:
        """What a course post may say beyond its passage: the course's own tagline, from config."""
        return (
            "Titles and invitations to read are allowed. The course's own description is "
            f"allowed: {tagline}"
        )

    #: Added for a free-chapter post: the course's first chapter really is free.
    FREE_CHAPTER_ALLOWANCE = (
        " The statement that the first chapter of the course is free to read online is allowed."
    )

    def prompt(
        self, passage: str, draft: str, allowance: str = BOOK_ALLOWANCE, kind: str = "book"
    ) -> str:
        """Return the instruction asking whether ``passage`` supports every claim in ``draft``."""
        return (
            f"You are a strict fact-checker. Below is a PASSAGE from a {kind} and a DRAFT social "
            "post about it. Check every factual claim in the DRAFT about people, places, events "
            f"and what happens in the {kind}. A claim is supported only if the PASSAGE states it "
            f"or it follows directly. {allowance}\n"
            "Reply with exactly OK if every claim is supported. Otherwise reply "
            "UNSUPPORTED: followed by the first claim that is not.\n\n"
            f"PASSAGE:\n{passage}\n\nDRAFT:\n{draft}\n"
        )

    def verdict(self, reply: str) -> tuple[bool, str]:
        """Return ``(supported, reason)``; anything but a bare OK counts as unsupported."""
        cleaned = reply.strip().strip(".!").strip().lower()
        if cleaned == _OK:
            return True, ""
        if cleaned.startswith(_UNSUPPORTED):
            return False, reply.strip()[len(_UNSUPPORTED) :].strip()
        return False, "the checker's reply was not a clear OK"
