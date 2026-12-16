"""Publish one post, within its channel's rules, and record everything."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from herald.application.interfaces.channel_publisher_interface import (
    ChannelPublisherInterface,
)
from herald.application.interfaces.clock_interface import ClockInterface
from herald.application.interfaces.ledger_interface import LedgerInterface
from herald.domain.channel_policy import ChannelMode, ChannelPolicy
from herald.domain.ledger import EventKind, LedgerView
from herald.domain.links import LinkBuilder
from herald.domain.post import Post


class Outcome(StrEnum):
    """What happened to one post."""

    PUBLISHED = "published"
    DRAFTED = "drafted"
    FAILED = "failed"
    CAP_REACHED = "cap_reached"
    NO_POLICY = "no_policy"
    DISABLED = "disabled"
    NO_PUBLISHER = "no_publisher"
    ALREADY_DONE = "already_done"


@dataclass(frozen=True, slots=True)
class PostResult:
    """The outcome for one post."""

    post_id: str
    channel: str
    outcome: Outcome
    detail: str = ""


class PublishPost:
    """The publish use case: respects caps, drafts what costs money, records everything."""

    def __init__(
        self,
        ledger: LedgerInterface,
        publishers: Mapping[str, ChannelPublisherInterface],
        policies: Mapping[str, ChannelPolicy],
        clock: ClockInterface,
    ) -> None:
        """Take the ports; nothing here builds an adapter (ADR 0002)."""
        self._ledger = ledger
        self._publishers = publishers
        self._policies = policies
        self._clock = clock
        self._links = LinkBuilder()

    def run(self, post: Post) -> PostResult:
        """Publish ``post`` now, or draft it, or say why not. A failure is never retried (ADR 0007)."""
        now = self._clock.now()
        view = LedgerView(self._ledger.events())
        post_id = post.post_id()
        channel = post.channel
        policy = self._policies.get(channel)
        if policy is None:
            return PostResult(post_id, channel, Outcome.NO_POLICY)
        if view.is_finished(post_id):
            return PostResult(post_id, channel, Outcome.ALREADY_DONE)
        mode = policy.effective_mode()
        if mode is ChannelMode.DISABLED:
            return PostResult(post_id, channel, Outcome.DISABLED)
        if mode is ChannelMode.DRAFT_ONLY:
            detail = post.text
            if post.media_url is not None:
                detail += f"\n\nVideo: {post.media_url}"
            link = self._links.draft_link(channel, post.text)
            if link is not None:
                detail += f"\n\nTap to post: {link}"
            self._ledger.append(EventKind.DRAFTED, post_id, channel, now, detail=detail)
            return PostResult(post_id, channel, Outcome.DRAFTED, detail)
        if policy.allowed_today(view.published_on(now, channel)) == 0:
            return PostResult(post_id, channel, Outcome.CAP_REACHED)
        publisher = self._publishers.get(channel)
        if publisher is None:
            return PostResult(post_id, channel, Outcome.NO_PUBLISHER)
        self._ledger.append(EventKind.ATTEMPT, post_id, channel, now)
        try:
            remote_id = publisher.publish(post)
        except Exception as error:  # noqa: BLE001 - a failed channel must never stop the others
            self._ledger.append(EventKind.FAILED, post_id, channel, now, detail=str(error))
            return PostResult(post_id, channel, Outcome.FAILED, str(error))
        self._ledger.append(EventKind.PUBLISHED, post_id, channel, now, remote_id=remote_id)
        return PostResult(post_id, channel, Outcome.PUBLISHED, remote_id)
