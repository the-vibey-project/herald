"""Learn which books, angles and channels earn engagement, and turn it into rotation weights."""

from dataclasses import dataclass, field

from herald.application.interfaces.ledger_interface import LedgerInterface
from herald.application.interfaces.queue_interface import QueueInterface
from herald.domain.bandit import AngleBandit, ArmStats
from herald.domain.catalog import Catalog
from herald.domain.engagement import Engagement
from herald.domain.ledger import SECONDS_PER_DAY, EventKind
from herald.domain.reward_rules import RewardRules

#: A post's counts keep climbing for a day or so; judging it sooner punishes late bloomers.
MATURITY_SECONDS = SECONDS_PER_DAY


@dataclass(frozen=True, slots=True)
class Learning:
    """What has been learned so far."""

    books: dict[str, ArmStats] = field(default_factory=dict)
    angles: dict[str, ArmStats] = field(default_factory=dict)
    channels: dict[str, ArmStats] = field(default_factory=dict)
    weights: dict[str, int] = field(default_factory=dict)


class LearnWeights:
    """Joins the ledger (what happened) to the queue (what each post was about)."""

    def __init__(
        self,
        ledger: LedgerInterface,
        queue: QueueInterface,
        catalog: Catalog,
        bandit: AngleBandit,
    ) -> None:
        """Take the ports, the catalog (which books exist) and the bandit."""
        self._ledger = ledger
        self._queue = queue
        self._catalog = catalog
        self._bandit = bandit
        self._rules = RewardRules()

    def run(self) -> Learning:
        """Score every mature, measured post and derive a weight for every book."""
        events = self._ledger.events()
        published = {e.post_id: e.at for e in events if e.kind is EventKind.PUBLISHED}
        latest = {e.post_id: e for e in events if e.kind is EventKind.METRICS}
        posts = {p.post_id(): p for p in self._queue.all()}
        books: dict[str, ArmStats] = {}
        angles: dict[str, ArmStats] = {}
        channels: dict[str, ArmStats] = {}
        for post_id, metrics in latest.items():
            post = posts.get(post_id)
            if post is None or post_id not in published:
                continue
            if metrics.at - published[post_id] < MATURITY_SECONDS:
                continue
            reward = self._rules.reward(Engagement.from_detail(metrics.detail))
            for arms, key in (
                (books, post.product_slug),
                (angles, post.angle),
                (channels, post.channel),
            ):
                seen = arms.get(key, ArmStats())
                arms[key] = ArmStats(seen.trials + 1, seen.reward + reward)
        slugs = [book.slug for book in self._catalog.books]
        slugs += [course.slug for course in self._catalog.standalone_courses()]
        weights = self._bandit.weights({slug: books.get(slug, ArmStats()) for slug in slugs})
        return Learning(books, angles, channels, weights)
