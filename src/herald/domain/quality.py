"""Is this post any good? Cheap, deterministic rules that rank drafts the safety checks passed."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from herald.domain.fluency import FluencyRules
from herald.domain.hook_rules import HookRules

_SENTENCE = re.compile(r"(?<=[.!?])[\"”’']?\s+")
_WORD = re.compile(r"[a-z0-9']+")

#: Words that make a post sound like an advertisement for itself.
HYPE = ("amazing", "must-read", "game-changing", "unputdownable", "life-changing", "masterpiece")
#: A closing sentence with one of these tells the reader what to do next.
CALL_TO_ACTION = (
    "read", "join", "start", "begin", "meet", "find", "see", "get", "try", "open", "explore",
    "follow", "come", "pick up", "grab",
)  # fmt: skip


@dataclass(frozen=True, slots=True)
class Score:
    """Points out of 100, and the reasons for every deduction."""

    points: int
    notes: tuple[str, ...]


class QualityScorer:
    """Scores a draft from 0 to 100; below ``MIN_SCORE`` it is not worth posting."""

    MIN_SCORE = 60
    #: Share of the channel's room beyond which a post stops being punchy.
    LONG_SHARE_PERCENT = 90
    #: Word-overlap with a recent post at which a new one counts as a repeat.
    REPEAT_PERCENT = 60

    def __init__(
        self,
        hooks: HookRules | None = None,
        fluency: FluencyRules | None = None,
        reserved: Mapping[str, str] | None = None,
    ) -> None:
        """Take the hook and fluency rules; the defaults are in ``hook_rules.py``.

        ``reserved`` maps a name that belongs to one product to that owner: another product's
        post must not use it (a project's name must not leak into a book's post).
        """
        self._reserved = dict(reserved or {})
        self._hooks = hooks or HookRules()
        self._fluency = fluency or FluencyRules()

    def score(
        self, body: str, name: str, room: int, recent: Sequence[str], about: str = ""
    ) -> Score:
        """Score ``body`` (the post without its link) for ``name``; shape is checked elsewhere.

        ``about`` is the subject's own description: a reserved name it contains is allowed.
        """
        sentences = [s.strip() for s in _SENTENCE.split(body.strip()) if s.strip()]
        deductions: list[tuple[int, str]] = []
        if name.lower() not in body.lower():
            deductions.append((40, f"never names {name!r}"))
        weakness = self._hooks.weakness(sentences[0] if sentences else "")
        if weakness:
            deductions.append((25, f"weak opening: {weakness}"))
        deductions += self._borrowed(body, name, about)
        broken = [why for why in map(self._fluency.problem, sentences) if why]
        if broken:
            deductions.append((40, f"reads as a fragment: {broken[0]}"))
        if len(sentences) > 4:
            deductions.append((15, f"{len(sentences)} sentences reads as an essay"))
        words = len(body.split())
        if sentences and words / len(sentences) > 26:
            deductions.append((10, "sentences average over 26 words"))
        hype = [w for w in HYPE if w in body.lower()]
        if hype:
            deductions.append((min(20, 10 * len(hype)), f"hype: {', '.join(hype)}"))
        if len(body) * 100 > room * self.LONG_SHARE_PERCENT:
            deductions.append((10, "uses almost all the room"))
        last = sentences[-1].lower() if sentences else ""
        if not any(cue in last for cue in CALL_TO_ACTION):
            deductions.append((15, "no call to action in the last sentence"))
        if any(self._overlap(body, earlier) * 100 >= self.REPEAT_PERCENT for earlier in recent):
            deductions.append((50, "a near repeat of a recent post"))
        points = max(0, 100 - sum(points for points, _ in deductions))
        return Score(points, tuple(note for _, note in deductions))

    def score_article(self, body: str, name: str, recent: Sequence[str], about: str = "") -> Score:
        """Score an article or letter: its title (or subject) and prose, not the headings.

        Length is expected of both, so the micro-post rules about sentence count do not apply.
        """
        lines = [line.strip() for line in body.strip().splitlines() if line.strip()]
        title, prose = lines[0], [line for line in lines[1:] if not line.startswith("#")]
        sentences = [s.strip() for line in prose for s in _SENTENCE.split(line) if s.strip()]
        deductions: list[tuple[int, str]] = []
        if name.lower() not in body.lower():
            deductions.append((40, f"never names {name!r}"))
        weakness = self._hooks.weakness(title)
        if weakness:
            deductions.append((25, f"weak title: {weakness}"))
        deductions += self._borrowed(body, name, about)
        broken = [why for why in map(self._fluency.problem, sentences) if why]
        if broken:
            deductions.append((40, f"reads as a fragment: {broken[0]}"))
        hype = [w for w in HYPE if w in body.lower()]
        if hype:
            deductions.append((min(20, 10 * len(hype)), f"hype: {', '.join(hype)}"))
        if any(self._overlap(body, earlier) * 100 >= self.REPEAT_PERCENT for earlier in recent):
            deductions.append((50, "a near repeat of a recent post"))
        points = max(0, 100 - sum(points for points, _ in deductions))
        return Score(points, tuple(note for _, note in deductions))

    def _borrowed(self, body: str, name: str, about: str) -> list[tuple[int, str]]:
        return [
            (50, f"uses {term!r}, which belongs to another product")
            for term, owner in self._reserved.items()
            if owner != name.lower()
            and re.search(rf"\b{term}\b", body.lower())
            and not re.search(rf"\b{term}\b", about.lower())
        ]

    @staticmethod
    def _overlap(a: str, b: str) -> float:
        left, right = set(_WORD.findall(a.lower())), set(_WORD.findall(b.lower()))
        return len(left & right) / len(left | right) if left | right else 0.0
