from herald.domain.ledger import (
    MAX_FAILURES,
    SECONDS_PER_DAY,
    EventKind,
    LedgerChain,
    LedgerEvent,
    LedgerView,
)


def ev(seq: int, kind: EventKind, post: str = "p", channel: str = "x", at: int = 0) -> LedgerEvent:
    return LedgerEvent(seq, kind, post, channel, at, None, "")


def chain(events: list[LedgerEvent]) -> list[tuple[LedgerEvent, str]]:
    c, prev, out = LedgerChain(), LedgerChain.GENESIS, []
    for e in events:
        prev = c.link(prev, e)
        out.append((e, prev))
    return out


def test_intact_chain_verifies() -> None:
    assert LedgerChain().verify(chain([ev(1, EventKind.ATTEMPT), ev(2, EventKind.PUBLISHED)])) == []


def test_tampered_event_is_found() -> None:
    entries = chain([ev(1, EventKind.ATTEMPT), ev(2, EventKind.PUBLISHED)])
    entries[0] = (ev(1, EventKind.FAILED), entries[0][1])
    assert LedgerChain().verify(entries) == ["event 1: link does not match its content"]


def test_removed_event_is_found_by_seq() -> None:
    entries = chain([ev(1, EventKind.ATTEMPT), ev(2, EventKind.PUBLISHED), ev(3, EventKind.FAILED)])
    problems = LedgerChain().verify([entries[0], entries[2]])
    assert "expected seq 2, found 3" in problems[0]


def test_view_finished_dangling_dead_and_counts() -> None:
    events = [
        ev(1, EventKind.ATTEMPT, "a"),
        ev(2, EventKind.PUBLISHED, "a", "x", SECONDS_PER_DAY + 5),
        ev(3, EventKind.ATTEMPT, "b"),
        ev(4, EventKind.ATTEMPT, "c"),
        ev(5, EventKind.FAILED, "c"),
        ev(6, EventKind.DRAFTED, "d"),
    ]
    events += [ev(7 + i, EventKind.FAILED, "z") for i in range(MAX_FAILURES)]
    view = LedgerView(events)
    assert view.is_finished("a") and view.is_finished("d") and not view.is_finished("b")
    assert view.is_dangling("b") and not view.is_dangling("a") and not view.is_dangling("c")
    assert view.is_dead("z") and not view.is_dead("c")
    assert view.published_on(SECONDS_PER_DAY + 99, "x") == 1
    assert view.published_on(0, "x") == 0


def test_old_approvals_stay_in_the_chain_and_do_not_close_an_open_attempt() -> None:
    view = LedgerView([ev(1, EventKind.ATTEMPT, "a"), ev(2, EventKind.APPROVED, "a")])
    assert view.is_dangling("a") and not view.is_finished("a")


def test_last_posted_is_the_latest_publish_or_draft_on_a_channel() -> None:
    events = [
        ev(1, EventKind.PUBLISHED, "a", at=500),
        ev(2, EventKind.DRAFTED, "b", at=900),
        ev(3, EventKind.PUBLISHED, "c", at=700),
        ev(4, EventKind.FAILED, "d", at=9_000),
    ]
    view = LedgerView(events)
    assert view.last_posted("x") == 900 and view.last_posted("nobody") is None
