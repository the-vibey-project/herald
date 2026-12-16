from herald.application.interfaces.channel_publisher_interface import ChannelPublisherInterface
from herald.application.interfaces.clock_interface import ClockInterface
from herald.application.interfaces.ledger_interface import LedgerInterface
from herald.application.publish_post import Outcome, PublishPost
from herald.domain.channel_policy import ChannelMode, ChannelPolicy
from herald.domain.ledger import EventKind, LedgerEvent
from herald.domain.post import Post


class FakeClock(ClockInterface):
    def now(self) -> int:
        return 1_000


class FakeLedger(LedgerInterface):
    def __init__(self) -> None:
        self.rows: list[LedgerEvent] = []

    def append(
        self,
        kind: EventKind,
        post_id: str,
        channel: str,
        at: int,
        remote_id: str | None = None,
        detail: str = "",
    ) -> LedgerEvent:
        event = LedgerEvent(len(self.rows) + 1, kind, post_id, channel, at, remote_id, detail)
        self.rows.append(event)
        return event

    def events(self) -> list[LedgerEvent]:
        return list(self.rows)

    def verify(self) -> list[str]:
        return []


class FakePublisher(ChannelPublisherInterface):
    def __init__(self, fail: bool = False) -> None:
        self.fail, self.sent = fail, []

    def publish(self, post: Post) -> str:
        if self.fail:
            raise RuntimeError("boom")
        self.sent.append(post)
        return "remote-1"


def post(channel: str = "threads", text: str = "t") -> Post:
    return Post(channel, "b", "quote", text, "https://e.com", 0)


def policy(
    name: str, mode: ChannelMode = ChannelMode.AUTO, cost: int = 0, cap: int = 1
) -> ChannelPolicy:
    return ChannelPolicy(name, mode, cap, 100, 1, 500, cost)


def build(publisher: FakePublisher | None, *policies: ChannelPolicy):
    ledger = FakeLedger()
    pubs = {"threads": publisher} if publisher else {}
    return PublishPost(ledger, pubs, {p.name: p for p in policies}, FakeClock()), ledger


def test_publishes_and_records_attempt_then_result() -> None:
    publisher = FakePublisher()
    use_case, ledger = build(publisher, policy("threads"))
    result = use_case.run(post())
    assert (result.outcome, result.detail) == (Outcome.PUBLISHED, "remote-1")
    assert [e.kind for e in ledger.rows] == [EventKind.ATTEMPT, EventKind.PUBLISHED]
    assert ledger.rows[1].remote_id == "remote-1" and len(publisher.sent) == 1


def test_the_same_post_is_never_sent_twice() -> None:
    publisher = FakePublisher()
    use_case, _ = build(publisher, policy("threads"))
    use_case.run(post())
    assert use_case.run(post()).outcome is Outcome.ALREADY_DONE and len(publisher.sent) == 1


def test_daily_cap_stops_second_post() -> None:
    use_case, _ = build(FakePublisher(), policy("threads", cap=1))
    assert use_case.run(post(text="a")).outcome is Outcome.PUBLISHED
    assert use_case.run(post(text="b")).outcome is Outcome.CAP_REACHED


def test_paid_channel_only_drafts() -> None:
    p = FakePublisher()
    use_case, ledger = build(p, policy("x", cost=200_000))
    assert use_case.run(post("x")).outcome is Outcome.DRAFTED
    assert ledger.rows[0].kind is EventKind.DRAFTED and p.sent == []


def test_a_draft_with_a_video_carries_its_link_into_the_ledger() -> None:
    video = Post("t", "b", "quote", "caption", "https://e.com", 0, "https://cdn.example/v.mp4")
    use_case, ledger = build(None, policy("t", ChannelMode.DRAFT_ONLY))
    result = use_case.run(video)
    assert result.outcome is Outcome.DRAFTED
    assert ledger.rows[0].detail == "caption\n\nVideo: https://cdn.example/v.mp4" == result.detail


def test_an_x_draft_carries_a_tap_to_post_link_with_the_text_encoded() -> None:
    tweet = Post("x", "b", "quote", "Fish & chips? Yes.\nRead it.", "https://e.com", 0)
    use_case, ledger = build(None, policy("x", cost=200_000))
    assert use_case.run(tweet).outcome is Outcome.DRAFTED
    assert ledger.rows[0].detail == (
        "Fish & chips? Yes.\nRead it.\n\nTap to post: "
        "https://x.com/intent/post?text=Fish%20%26%20chips%3F%20Yes.%0ARead%20it."
    )


def test_disabled_missing_policy_and_missing_publisher() -> None:
    use_case, ledger = build(None, policy("d", ChannelMode.DISABLED), policy("threads"))
    assert use_case.run(post("d")).outcome is Outcome.DISABLED
    assert use_case.run(post("unknown")).outcome is Outcome.NO_POLICY
    assert use_case.run(post("threads")).outcome is Outcome.NO_PUBLISHER
    assert ledger.rows == []


def test_a_failure_is_recorded_and_returned_and_never_retried_by_itself() -> None:
    publisher = FakePublisher(fail=True)
    use_case, ledger = build(publisher, policy("threads"))
    result = use_case.run(post())
    assert (result.outcome, result.detail) == (Outcome.FAILED, "boom")
    assert [e.kind for e in ledger.rows] == [EventKind.ATTEMPT, EventKind.FAILED]
    assert ledger.rows[1].detail == "boom"
