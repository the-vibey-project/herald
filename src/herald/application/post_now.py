"""Draft one post for each chosen channel and publish it straight away (ADR 0017)."""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from herald.application.generate_post import GeneratePost
from herald.application.interfaces.clock_interface import ClockInterface
from herald.application.interfaces.ledger_interface import LedgerInterface
from herald.application.interfaces.media_attacher_interface import (
    MediaAttacherInterface,
    MediaError,
)
from herald.application.interfaces.queue_interface import QueueInterface
from herald.application.publish_post import PublishPost
from herald.domain.catalog import Catalog
from herald.domain.channel_policy import ChannelMode, ChannelPolicy
from herald.domain.ledger import LedgerView
from herald.domain.post import Post
from herald.domain.rotation import BookRotation


@dataclass(frozen=True, slots=True)
class ChannelResult:
    """What one channel did in a run: a publish outcome, or why nothing was posted."""

    channel: str
    outcome: str
    detail: str = ""


class PostNow:
    """The operator's run: one drafted, checked and published post per channel."""

    def __init__(
        self,
        catalog: Catalog,
        generator: GeneratePost,
        queue: QueueInterface,
        ledger: LedgerInterface,
        publisher: PublishPost,
        policies: Mapping[str, ChannelPolicy],
        clock: ClockInterface,
        attachers: Mapping[str, MediaAttacherInterface] | None = None,
    ) -> None:
        """Take the ports and use cases; nothing here builds an adapter (ADR 0002)."""
        self._catalog = catalog
        self._generator = generator
        self._queue = queue
        self._ledger = ledger
        self._publisher = publisher
        self._policies = policies
        self._clock = clock
        self._attachers = attachers or {}
        self._rotation = BookRotation()

    def run(
        self,
        channels: Sequence[str],
        attempts: int,
        candidates: int,
        book_tries: int = 3,
        learned: Mapping[str, int] | None = None,
    ) -> list[ChannelResult]:
        """Handle each channel in turn; one that fails or is skipped never stops the others.

        Channels run one after another on purpose: the ledger is a single hash chain, and two
        writers at once could lose an event.
        """
        results: list[ChannelResult] = []
        for channel in channels:
            policy = self._policies[channel]
            reason = self._skip(policy)
            if reason:
                results.append(ChannelResult(channel, "skipped", reason))
                continue
            try:
                post, why = self._draft(policy, attempts, candidates, book_tries, learned or {})
                if post is None:
                    results.append(ChannelResult(channel, "dropped", why))
                    continue
                result = self._publisher.run(post)
            except Exception as error:  # noqa: BLE001 - a model or network error must not stop the rest
                results.append(ChannelResult(channel, "error", str(error)))
                continue
            results.append(ChannelResult(channel, result.outcome.value, result.detail))
        return results

    def _skip(self, policy: ChannelPolicy) -> str:
        """Return why a channel should not be drafted for now, or an empty string."""
        mode = policy.effective_mode()
        if mode is ChannelMode.DISABLED:
            return "disabled in config/channels.toml"
        if policy.requires_media and policy.name not in self._attachers:
            return "needs ffmpeg, which this machine does not have"
        view = LedgerView(self._ledger.events())
        now = self._clock.now()
        if (
            mode is ChannelMode.AUTO
            and policy.allowed_today(view.published_on(now, policy.name)) == 0
        ):
            return "daily cap reached"
        if not policy.gap_open(view.last_posted(policy.name), now):
            return f"posted within the last {policy.min_gap_days} days"
        return ""

    def _draft(
        self,
        policy: ChannelPolicy,
        attempts: int,
        candidates: int,
        book_tries: int,
        learned: Mapping[str, int],
    ) -> tuple[Post | None, str]:
        """Make and queue one checked post for ``policy``; or return the last reason it failed."""
        posts = self._queue.all()
        on_channel = Counter(p.product_slug for p in posts if p.channel == policy.name)
        overall = Counter(p.product_slug for p in posts)
        # Projects come first so that a tie goes to the one that recruits contributors.
        subjects = [p.slug for p in self._catalog.projects if policy.name not in p.not_on]
        subjects += [book.slug for book in self._catalog.books]
        subjects += [course.slug for course in self._catalog.standalone_courses()]
        # Learned weights shift the books; a project keeps the weight you configured for it.
        weights = {**learned, **{p.slug: p.weight for p in self._catalog.projects}}
        attacher = self._attachers.get(policy.name)
        due_at = self._clock.now()
        reasons: list[str] = []
        tries = 0
        for slug in self._rotation.order(subjects, on_channel, weights, overall):
            if policy.requires_media and attacher and not attacher.has_media(slug):
                reasons.append(f"{slug}: no media to make a video from")
                continue
            try:
                result = self._generator.run(
                    slug, policy, overall[slug], due_at, attempts, candidates
                )
            except FileNotFoundError:  # a missing source is free: it must not use up a try
                reasons.append(f"{slug}: no source text")
                continue
            if result.post is not None:
                try:
                    post = attacher.attach(result.post) if attacher else result.post
                except MediaError as error:
                    reasons.append(f"{slug}: {error}")
                    tries += 1
                    if tries >= book_tries:
                        break
                    continue
                self._queue.enqueue(post)
                return post, ""
            reasons.append(f"{slug}: {result.reason}")
            tries += 1
            if tries >= book_tries:
                break
        return None, "; ".join(reasons[-3:]) or "nothing to write about"
