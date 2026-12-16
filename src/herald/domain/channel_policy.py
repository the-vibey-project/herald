"""What a channel may do, and the rule that keeps herald free (ADR 0001)."""

from dataclasses import dataclass
from enum import StrEnum

from herald.domain.ledger import SECONDS_PER_DAY


class ChannelMode(StrEnum):
    """How a channel's posts leave the queue."""

    AUTO = "auto"
    DRAFT_ONLY = "draft_only"
    DISABLED = "disabled"


@dataclass(frozen=True, slots=True)
class ChannelPolicy:
    """The limits and cost of one channel, declared by its adapter and set in config.

    ``cost_per_post_micros`` is millionths of a US dollar. Money is an integer so the cost
    guard never compares floats.
    """

    name: str
    requested_mode: ChannelMode
    daily_cap: int
    platform_daily_limit: int
    max_links: int
    max_chars: int
    cost_per_post_micros: int
    #: The channel needs a video or image made for each post (TikTok); see ``MediaAttacher``.
    requires_media: bool = False
    #: The channel publishes articles (dev.to, Hashnode), not short posts; see ``PostShape.ARTICLE``.
    long_form: bool = False
    #: The channel sends a letter to subscribers (the newsletter); see ``PostShape.LETTER``.
    letter: bool = False
    #: Whole days that must separate two posts on the channel; 0 leaves only the daily cap.
    min_gap_days: int = 0

    def effective_mode(self) -> ChannelMode:
        """Return the mode the channel really runs in.

        A channel that costs money can only ever produce drafts: ``auto`` is downgraded to
        ``draft_only``. This is the code that makes "100% free" true instead of promised.
        """
        if self.requested_mode is ChannelMode.AUTO and self.cost_per_post_micros > 0:
            return ChannelMode.DRAFT_ONLY
        return self.requested_mode

    def gap_open(self, last_at: int | None, now: int) -> bool:
        """Return whether ``min_gap_days`` have passed since the channel's last post."""
        return last_at is None or now - last_at >= self.min_gap_days * SECONDS_PER_DAY

    def allowed_today(self, already_posted: int) -> int:
        """Return how many more posts may go out today, under both our cap and the platform's."""
        if self.effective_mode() is not ChannelMode.AUTO:
            return 0
        ceiling = min(self.daily_cap, self.platform_daily_limit)
        return max(0, ceiling - already_posted)
