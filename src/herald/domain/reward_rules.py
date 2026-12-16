"""What counts as a win.

YOUR CALL: this file is deliberately small and meant to be edited. The bandit learns
which books to post about more by asking ``RewardRules.reward`` how well each post did, and
the answer is a number from 0 (nobody cared) to 1 (a clear win). The weights say what you
value: a reply is someone talking to you, a repost is someone vouching for you, a click is
someone walking toward the book, a like is the cheapest signal there is.

KDP sales have no API, so clicks and replies are the closest honest proxies for "interested".
Change the weights, or ``FULL_SCORE`` (the points that earn a 1.0), and nothing else needs to.
"""

from herald.domain.engagement import Engagement

LIKE = 1
REPOST = 3
REPLY = 4
CLICK = 5
#: A post worth this many points is a full success. Set it near what a good post earns today,
#: not what a dream post would: a bar nobody clears teaches the bandit nothing.
FULL_SCORE = 10


class RewardRules:
    """Turns an engagement into a reward between 0 and 1."""

    def reward(self, engagement: Engagement) -> float:
        """Return the weighted points as a fraction of ``FULL_SCORE``, capped at 1."""
        points = (
            engagement.likes * LIKE
            + engagement.reposts * REPOST
            + engagement.replies * REPLY
            + engagement.clicks * CLICK
        )
        return min(1.0, points / FULL_SCORE)
