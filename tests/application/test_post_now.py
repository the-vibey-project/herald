import dataclasses

from herald.application.generate_post import GeneratePost
from herald.application.interfaces.book_source_interface import BookSourceInterface
from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.application.interfaces.clock_interface import ClockInterface
from herald.application.interfaces.ledger_interface import LedgerInterface
from herald.application.interfaces.llm_interface import LlmInterface
from herald.application.interfaces.media_attacher_interface import (
    MediaAttacherInterface,
    MediaError,
)
from herald.application.interfaces.project_source_interface import ProjectSourceInterface
from herald.application.interfaces.queue_interface import QueueInterface
from herald.application.post_now import PostNow
from herald.application.publish_post import PublishPost
from herald.domain.book_text import BookText, Chapter
from herald.domain.catalog import Asin, Book, BookFormat, Catalog, Edition, OssProject
from herald.domain.channel_policy import ChannelMode, ChannelPolicy
from herald.domain.ledger import SECONDS_PER_DAY, EventKind, LedgerEvent
from herald.domain.post import Post

NOW = 20_000 * SECONDS_PER_DAY
PASSAGE = (
    "The river does not hurry, yet everything gets done, and the old man knew it well "
    "after sixty years of watching the water move past his door each morning."
)


def book(slug: str) -> Book:
    return Book(slug, "Alpha", "Sub", (Edition(BookFormat.KINDLE, Asin("B0TESTASIN"), 999),))


class Clock(ClockInterface):
    def now(self) -> int:
        return NOW


class Queue(QueueInterface):
    def __init__(self, posts: list[Post] | None = None) -> None:
        self.posts = posts or []

    def enqueue(self, post: Post) -> None:
        self.posts.append(post)

    def due(self, now: int) -> list[Post]:
        return [p for p in self.posts if p.due_at <= now]

    def all(self) -> list[Post]:
        return list(self.posts)


class Ledger(LedgerInterface):
    def __init__(self, events: list[LedgerEvent] | None = None) -> None:
        self._events = events or []

    def append(
        self, kind: EventKind, post_id: str, channel: str, at: int,
        remote_id: str | None = None, detail: str = "",
    ) -> LedgerEvent:  # fmt: skip
        event = LedgerEvent(len(self._events) + 1, kind, post_id, channel, at, remote_id, detail)
        self._events.append(event)
        return event

    def events(self) -> list[LedgerEvent]:
        return list(self._events)

    def verify(self) -> list[str]:
        return []


class Source(BookSourceInterface):
    def __init__(self, missing: set[str] | None = None) -> None:
        self.missing = missing or set()

    def read(self, book: Book) -> BookText:
        if book.slug in self.missing:
            raise FileNotFoundError(book.slug)
        return BookText(book.slug, (Chapter("c", PASSAGE), Chapter("d", "z" * 3000)))


VOCABULARY = [
    "river",
    "mountain",
    "desert",
    "forest",
    "ocean",
    "valley",
    "harbor",
    "meadow",
    "glacier",
    "canyon",
    "island",
    "prairie",
    "orchard",
    "lagoon",
    "plateau",
    "tundra",
    "savanna",
    "marsh",
    "ridge",
    "delta",
    "fjord",
    "reef",
    "steppe",
    "grove",
    "bayou",
]


class Llm(LlmInterface):
    """Every draft uses new words, so no draft repeats the last; the fact-check approves."""

    def __init__(self, fail: bool = False, explode: bool = False) -> None:
        self.calls = 0
        self.fail = fail
        self.explode = explode

    def complete(self, prompt: str) -> str:
        if "strict fact-checker" in prompt:
            return "OK"
        self.calls += 1
        if self.explode:
            raise RuntimeError("claude exited 1: usage limit")
        if self.fail:
            return ""
        w = [VOCABULARY[(self.calls * 4 + i) % len(VOCABULARY)] for i in range(4)]
        return f"Why do the {w[0]} {w[1]} {w[2]} {w[3]} wander? Alpha explains it. Read it, or join the Discord."


def policy(name: str = "bluesky", cap: int = 2, **extra: object) -> ChannelPolicy:
    return ChannelPolicy(name, ChannelMode.AUTO, cap, 250, 5, 500, 0, **extra)  # type: ignore[arg-type]


class Publisher(ChannelPublisherInterface):
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.sent: list[Post] = []

    def publish(self, post: Post) -> str:
        if self.fail:
            raise RuntimeError("503 from the platform")
        self.sent.append(post)
        return f"remote-{len(self.sent)}"


class Rig:
    """A PostNow wired to fakes, with the fakes kept for the assertions."""

    def __init__(
        self,
        llm: Llm | None = None,
        missing: set[str] | None = None,
        policies: dict[str, ChannelPolicy] | None = None,
        attachers: dict[str, MediaAttacherInterface] | None = None,
        publisher: Publisher | None = None,
        catalog: Catalog | None = None,
        projects: ProjectSourceInterface | None = None,
    ) -> None:
        self.queue, self.ledger = Queue(), Ledger()
        self.publisher = publisher or Publisher()
        self.policies = policies or {"bluesky": policy()}
        self.catalog = catalog or Catalog((book("alpha"), book("beta")), (), ())
        generator = GeneratePost(self.catalog, Source(missing), llm or Llm(), self.queue, projects)
        publish = PublishPost(
            self.ledger, dict.fromkeys(self.policies, self.publisher), self.policies, Clock()
        )
        self.now = PostNow(
            self.catalog,
            generator,
            self.queue,
            self.ledger,
            publish,
            self.policies,
            Clock(),
            attachers,
        )

    def run(self, channels: list[str] | None = None, **kwargs: object):  # type: ignore[no-untyped-def]
        return self.now.run(channels or list(self.policies), 1, 1, **kwargs)  # type: ignore[arg-type]

    def kinds(self) -> list[EventKind]:
        return [e.kind for e in self.ledger.events()]


def test_a_run_drafts_checks_and_publishes_one_post_immediately() -> None:
    rig = Rig()
    [result] = rig.run()
    assert (result.channel, result.outcome, result.detail) == ("bluesky", "published", "remote-1")
    assert (
        [p.product_slug for p in rig.queue.posts]
        == ["alpha"]
        == [p.product_slug for p in rig.publisher.sent]
    )
    assert rig.queue.posts[0].due_at == NOW
    assert rig.kinds() == [EventKind.ATTEMPT, EventKind.PUBLISHED]


def test_books_rotate_from_one_run_to_the_next() -> None:
    rig = Rig()
    rig.run()
    rig.run()
    assert [p.product_slug for p in rig.queue.posts] == ["alpha", "beta"]


def test_learned_weights_make_the_better_book_come_round_more_often() -> None:
    rig = Rig(policies={"bluesky": policy(cap=9)})
    for _ in range(4):
        rig.run(learned={"alpha": 1, "beta": 5})
    # Alpha opens (a tie goes to the first), then beta is under-served for its weight until
    # it has been heard from five times as often.
    assert [p.product_slug for p in rig.queue.posts] == ["alpha", "beta", "beta", "beta"]


def test_every_channel_gets_its_own_post_and_one_failure_does_not_stop_the_rest() -> None:
    policies = {"bluesky": policy(), "mastodon": policy("mastodon")}
    rig = Rig(policies=policies, publisher=Publisher(fail=True))
    results = rig.run()
    assert [(r.channel, r.outcome) for r in results] == [
        ("bluesky", "failed"),
        ("mastodon", "failed"),
    ]
    assert "503" in results[0].detail
    assert rig.kinds() == [EventKind.ATTEMPT, EventKind.FAILED] * 2


def test_a_channel_at_its_daily_cap_is_skipped_before_anything_is_drafted() -> None:
    llm = Llm()
    rig = Rig(llm)
    for n in range(2):
        rig.ledger.append(EventKind.PUBLISHED, f"old{n}", "bluesky", NOW, "r")
    [result] = rig.run()
    assert (result.outcome, result.detail) == ("skipped", "daily cap reached")
    assert llm.calls == 0 and rig.queue.posts == []


def test_a_disabled_channel_is_skipped() -> None:
    off = ChannelPolicy("bluesky", ChannelMode.DISABLED, 1, 250, 5, 500, 0)
    [result] = Rig(policies={"bluesky": off}).run()
    assert (result.outcome, result.detail) == ("skipped", "disabled in config/channels.toml")


def test_the_weekly_gap_skips_a_channel_that_posted_recently_and_frees_it_after() -> None:
    weekly = {"bluesky": policy(min_gap_days=7)}
    recent = Rig(policies=weekly)
    recent.ledger.append(EventKind.PUBLISHED, "old", "bluesky", NOW - 3 * SECONDS_PER_DAY, "r")
    assert recent.run()[0].detail == "posted within the last 7 days"
    later = Rig(policies=weekly)
    later.ledger.append(EventKind.PUBLISHED, "old", "bluesky", NOW - 8 * SECONDS_PER_DAY, "r")
    assert later.run()[0].outcome == "published"


def test_a_draft_only_channel_records_a_draft_and_shows_it() -> None:
    draft = ChannelPolicy("x", ChannelMode.DRAFT_ONLY, 1, 250, 5, 500, 0)
    rig = Rig(policies={"x": draft})
    [result] = rig.run()
    assert result.outcome == "drafted" and "Alpha" in result.detail
    assert rig.publisher.sent == [] and rig.kinds() == [EventKind.DRAFTED]


def test_a_draft_that_fails_every_check_is_dropped_with_the_reason() -> None:
    rig = Rig(Llm(fail=True))
    [result] = rig.run(book_tries=2)
    assert (
        result.outcome == "dropped"
        and "alpha" in result.detail
        and "empty or longer" in result.detail
    )
    assert rig.queue.posts == [] and rig.ledger.events() == []


def test_a_model_error_is_reported_and_the_other_channels_still_run() -> None:
    class Flaky(Llm):
        def complete(self, prompt: str) -> str:
            if self.calls == 0 and "strict fact-checker" not in prompt:
                self.calls += 1
                raise RuntimeError("claude exited 1: usage limit")
            return super().complete(prompt)

    rig = Rig(Flaky(), policies={"bluesky": policy(), "mastodon": policy("mastodon")})
    first, second = rig.run()
    assert (first.outcome, "usage limit" in first.detail) == ("error", True)
    assert second.outcome == "published"


def test_a_book_without_source_text_is_skipped_without_using_a_try() -> None:
    catalog = Catalog((book("alpha"), book("beta"), book("gamma")), (), ())
    rig = Rig(missing={"alpha", "beta"}, catalog=catalog)
    [result] = rig.run(book_tries=1)
    assert result.outcome == "published" and [p.product_slug for p in rig.queue.posts] == ["gamma"]


def test_with_nothing_to_write_about_the_reason_says_so() -> None:
    [result] = Rig(catalog=Catalog((), (), ())).run()
    assert (result.outcome, result.detail) == ("dropped", "nothing to write about")


class Projects(ProjectSourceInterface):
    def read(self, project: OssProject) -> BookText:
        return BookText(project.slug, (Chapter("README.md", PASSAGE),))


def test_the_project_gets_airtime_by_weight_and_skips_excluded_channels() -> None:
    vibey = OssProject(
        "vibey", "V", "r", "https://discord.gg/x", "d", "p", weight=4, not_on=("quiet",)
    )
    catalog = Catalog((book("alpha"), book("beta")), (), (vibey,))
    policies = {"bluesky": policy(cap=9), "quiet": policy("quiet", cap=9)}
    rig = Rig(policies=policies, catalog=catalog, projects=Projects())
    for _ in range(3):
        rig.run()
    by_channel = {
        channel: [p.product_slug for p in rig.queue.posts if p.channel == channel]
        for channel in policies
    }
    assert by_channel["bluesky"] == ["vibey", "alpha", "beta"]
    assert "vibey" not in by_channel["quiet"] and len(by_channel["quiet"]) == 3


class Attacher(MediaAttacherInterface):
    def __init__(self, without: set[str] | None = None, broken: set[str] | None = None) -> None:
        self.without, self.broken = without or set(), broken or set()

    def has_media(self, slug: str) -> bool:
        return slug not in self.without

    def attach(self, post: Post) -> Post:
        if post.product_slug in self.broken:
            raise MediaError("ffmpeg exited 1")
        return dataclasses.replace(post, media_url=f"https://cdn.example/{post.post_id()}.mp4")


def video_rig(attacher: Attacher | None) -> Rig:
    video = ChannelPolicy("tiktok", ChannelMode.DRAFT_ONLY, 1, 250, 5, 500, 0, requires_media=True)
    return Rig(policies={"tiktok": video}, attachers={"tiktok": attacher} if attacher else None)


def test_a_channel_that_needs_media_gets_a_post_with_a_video_link() -> None:
    rig = video_rig(Attacher())
    [result] = rig.run()
    assert result.outcome == "drafted" and ".mp4" in result.detail
    assert rig.queue.posts[0].media_url


def test_a_channel_that_needs_media_is_skipped_when_nothing_can_make_it() -> None:
    [result] = video_rig(None).run()
    assert result.outcome == "skipped" and "needs ffmpeg" in result.detail


def test_a_book_without_media_is_skipped_for_free() -> None:
    rig = video_rig(Attacher(without={"alpha"}))
    [result] = rig.run(book_tries=1)
    assert result.outcome == "drafted" and [p.product_slug for p in rig.queue.posts] == ["beta"]


def test_a_failed_render_costs_a_try_and_is_reported_then_the_next_book_is_used() -> None:
    both = video_rig(Attacher(broken={"alpha", "beta"}))
    [dropped] = both.run(book_tries=2)
    assert (
        dropped.outcome == "dropped"
        and "alpha: ffmpeg exited 1; beta: ffmpeg exited 1" in dropped.detail
    )
    one = video_rig(Attacher(broken={"alpha"}))
    assert one.run()[0].outcome == "drafted" and one.queue.posts[0].product_slug == "beta"
