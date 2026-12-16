from herald.domain.digest import DigestBuilder, ManualTask
from herald.domain.ledger import MAX_FAILURES, EventKind, LedgerEvent


def ev(
    seq: int, kind: EventKind, post: str, channel: str = "x", at: int = 100, detail: str = ""
) -> LedgerEvent:
    return LedgerEvent(seq, kind, post, channel, at, None, detail)


def test_empty_digest() -> None:
    text = DigestBuilder().render("today", [], [], 0)
    assert "- nothing" in text and "- none" in text


def test_digest_sections() -> None:
    events = [
        ev(1, EventKind.PUBLISHED, "a", "bluesky"),
        ev(2, EventKind.PUBLISHED, "b", "bluesky"),
        ev(3, EventKind.DRAFTED, "c", "x", detail="Hand-post me"),
        ev(4, EventKind.ATTEMPT, "d", "mastodon"),
        ev(5, EventKind.ATTEMPT, "e", "discord"),
        ev(6, EventKind.FAILED, "e", "discord"),
        ev(7, EventKind.PUBLISHED, "old", "discord", at=1),
    ]
    events += [ev(8 + i, EventKind.FAILED, "f", "hashnode") for i in range(MAX_FAILURES)]
    events.append(ev(20, EventKind.ATTEMPT, "d", "mastodon"))
    text = DigestBuilder().render("today", events, [ManualTask("HN", "https://h", "post it")], 50)
    assert "- bluesky: 2" in text and "discord: 1" not in text
    assert "### x\n\nHand-post me" in text
    assert "mastodon d: attempt has no result" in text
    assert "hashnode f: failed too often" in text
    assert text.count("hashnode f") == 1 and "discord e" not in text
    assert "[HN](https://h): post it" in text


def test_the_digest_has_no_approval_section_any_more() -> None:
    assert "approval" not in DigestBuilder().render("t", [], [], 0)
