"""What makes the first line of a post weak.

YOUR CALL: this file is deliberately small and meant to be edited. The scorer asks
``HookRules.weakness`` about every post's opening sentence and docks points when it returns a
reason. Add the openers you never want to read on your own feed, and set how long a first
sentence may run before it stops being a hook. Nothing else needs to change.
"""

#: Openers that have become noise. Matched case-insensitively at the start of the post.
WEAK_OPENERS = (
    "imagine",
    "discover",
    "dive into",
    "dive in",
    "hey friends",
    "hey everyone",
    "welcome to",
    "are you ready",
    "have you ever",
    "get ready",
    "introducing",
    "in a world",
    "did you know",
    "what if i told you",
)

#: A hook that needs more words than this has stopped being a hook.
MAX_HOOK_WORDS = 28


class HookRules:
    """Judges a post's opening sentence."""

    def weakness(self, first_sentence: str) -> str | None:
        """Return why the opening is weak, or ``None`` if it is strong enough."""
        opening = first_sentence.strip().lstrip("“\"'‘").lower()
        for weak in WEAK_OPENERS:
            if opening.startswith(weak):
                return f"opens with {weak!r}"
        words = len(first_sentence.split())
        if words > MAX_HOOK_WORDS:
            return f"first sentence runs {words} words"
        return None
