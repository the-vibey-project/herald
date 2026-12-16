from pathlib import Path

from herald.application.collect_metrics import WINDOW_DAYS, CollectMetrics
from herald.application.interfaces.clock_interface import ClockInterface
from herald.application.interfaces.metrics_source_interface import MetricsSourceInterface
from herald.application.learn_weights import MATURITY_SECONDS, LearnWeights
from herald.domain.bandit import AngleBandit
from herald.domain.catalog import Catalog
from herald.domain.engagement import Engagement
from herald.domain.ledger import SECONDS_PER_DAY, EventKind
from herald.domain.post import Post
from herald.infrastructure.file_queue import FileQueue
from herald.infrastructure.jsonl_ledger import JsonlLedger
from herald.infrastructure.toml_catalog_repository import TomlCatalogRepository

REPO = Path(__file__).resolve().parents[2]
NOW = 100 * SECONDS_PER_DAY


class FixedClock(ClockInterface):
    def now(self) -> int:
        return NOW


class FakeSource(MetricsSourceInterface):
    def __init__(self, answers: dict[str, Engagement | None | Exception]) -> None:
        self.answers = answers

    def fetch(self, remote_id: str) -> Engagement | None:
        answer = self.answers[remote_id]
        if isinstance(answer, Exception):
            raise answer
        return answer


def publish(ledger: JsonlLedger, post: Post, at: int, remote: str | None = "r") -> str:
    ledger.append(EventKind.PUBLISHED, post.post_id(), post.channel, at, remote)
    return post.post_id()


def make_post(channel: str, slug: str, angle: str, n: int = 0) -> Post:
    return Post(channel, slug, angle, f"text {slug} {angle} {n}", "https://e.com", 0)


def test_collect_records_changes_skips_the_rest_and_survives_a_broken_source(
    tmp_path: Path,
) -> None:
    ledger = JsonlLedger(tmp_path / "events.jsonl")
    recent = NOW - SECONDS_PER_DAY
    publish(ledger, make_post("bluesky", "a", "q", 1), recent, "ok")
    publish(ledger, make_post("bluesky", "a", "q", 2), recent, "gone")
    publish(ledger, make_post("bluesky", "a", "q", 3), recent, "boom")
    publish(
        ledger, make_post("bluesky", "a", "q", 4), NOW - (WINDOW_DAYS + 1) * SECONDS_PER_DAY, "ok"
    )
    publish(ledger, make_post("bluesky", "a", "q", 5), recent, None)
    publish(ledger, make_post("discord", "a", "q", 6), recent, "no-source")
    ledger.append(EventKind.DRAFTED, "d", "bluesky", recent, "ignored")
    source = FakeSource({"ok": Engagement(likes=2), "gone": None, "boom": RuntimeError("503")})
    use_case = CollectMetrics(ledger, {"bluesky": source}, FixedClock())

    first = use_case.run()
    assert (first.recorded, first.unchanged) == (1, 1)
    assert first.errors == ("bluesky boom: 503",)
    metrics = [e for e in ledger.events() if e.kind is EventKind.METRICS]
    assert len(metrics) == 1 and Engagement.from_detail(metrics[0].detail).likes == 2

    second = use_case.run()  # nothing moved, so the ledger does not grow
    assert second.recorded == 0 and len(ledger.events()) == len(metrics) + 7
    source.answers["ok"] = Engagement(likes=5)
    assert use_case.run().recorded == 1


def catalog() -> Catalog:
    return TomlCatalogRepository(REPO / "tests" / "fixtures" / "config" / "herald.toml").load()


def test_learning_scores_mature_posts_by_book_angle_and_channel(tmp_path: Path) -> None:
    ledger = JsonlLedger(tmp_path / "events.jsonl")
    queue = FileQueue(tmp_path / "queue")
    a, b = (book.slug for book in catalog().books[:2])
    t0 = NOW - 10 * SECONDS_PER_DAY
    good, ok, young, orphan, unpublished = (
        make_post("bluesky", a, "hook_title", 1),
        make_post("mastodon", a, "question", 2),
        make_post("bluesky", b, "hook_title", 3),
        make_post("bluesky", b, "hook_title", 4),
        make_post("bluesky", b, "hook_title", 5),
    )
    for post in (good, ok, young, unpublished):
        queue.enqueue(post)
    win = Engagement(clicks=5).to_detail()  # 25 points: a full success
    for post in (good, ok):
        publish(ledger, post, t0)
    ledger.append(EventKind.METRICS, good.post_id(), "bluesky", t0 + 2 * SECONDS_PER_DAY, "r", win)
    ledger.append(
        EventKind.METRICS,
        ok.post_id(),
        "mastodon",
        t0 + 2 * SECONDS_PER_DAY,
        "r",
        Engagement().to_detail(),
    )
    publish(ledger, young, t0)
    ledger.append(
        EventKind.METRICS, young.post_id(), "bluesky", t0 + MATURITY_SECONDS - 1, "r", win
    )
    publish(ledger, orphan, t0)  # published, but its queue file is gone
    ledger.append(
        EventKind.METRICS, orphan.post_id(), "bluesky", t0 + 2 * SECONDS_PER_DAY, "r", win
    )
    ledger.append(EventKind.METRICS, unpublished.post_id(), "bluesky", NOW, "r", win)

    learning = LearnWeights(ledger, queue, catalog(), AngleBandit(lambda x, y: x / (x + y))).run()

    assert (learning.books[a].trials, learning.books[a].reward) == (2, 1.0)
    assert b not in learning.books  # the young, orphaned and unpublished posts taught nothing
    assert learning.angles["hook_title"].trials == 1 and learning.angles["question"].trials == 1
    assert learning.channels["bluesky"].reward == 1.0
    subjects = {book.slug for book in catalog().books}
    subjects |= {course.slug for course in catalog().standalone_courses()}
    assert set(learning.weights) == subjects
    assert learning.weights[b] == 3  # unmeasured: an even prior, so a middling weight
    assert learning.weights[a] == 3  # one win and one loss: still an even belief


def test_learning_with_no_data_is_all_exploration(tmp_path: Path) -> None:
    learning = LearnWeights(
        JsonlLedger(tmp_path / "e.jsonl"),
        FileQueue(tmp_path / "q"),
        catalog(),
        AngleBandit(lambda x, y: 1.0),
    ).run()
    assert learning.books == {} and set(learning.weights.values()) == {5}
