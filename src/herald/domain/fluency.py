"""Does this read like a sentence a person wrote? Catches the model's telegraphic fragments."""

import re

_WORD = re.compile(r"[a-z']+")

#: Words every real sentence leans on. A run of content words with none of these is a fragment.
FUNCTION_WORDS = frozenset(
    """a an the of to in on at by for with from and or but so if as is are was were be been
    it its this that these those you your we our they their he she his her i my not no can
    will would could should do does did has have had what how who why when where there then
    than into about over under through never always still just only more most""".split()  # noqa: SIM905 - a word list reads better as prose than as a list literal
)  # fmt: skip
#: A sentence cannot end on one of these; the model ran out of words mid-thought.
DANGLING_ENDINGS = frozenset(
    "a an the of to in on at by for with from and or but as if that".split()  # noqa: SIM905 - see above
)
#: Fewer words than this are a slogan, which is allowed to skip function words.
MIN_FRAGMENT_WORDS = 4


class FluencyRules:
    """Judges whether one sentence is a complete thought."""

    def problem(self, sentence: str) -> str | None:
        """Return why ``sentence`` reads as a fragment, or ``None`` if it reads fine."""
        words = _WORD.findall(sentence.lower())
        if words and words[-1] in DANGLING_ENDINGS:
            return f"ends on {words[-1]!r}"
        if len(words) >= MIN_FRAGMENT_WORDS and not FUNCTION_WORDS.intersection(words):
            return "a pile of nouns with no connecting words"
        return None
