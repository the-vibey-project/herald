from pathlib import Path

from herald.domain.ledger import EventKind
from herald.domain.post import Post
from herald.infrastructure.file_queue import FileQueue
from herald.infrastructure.jsonl_ledger import JsonlLedger
from herald.infrastructure.system_clock import SystemClock


def post(due: int, text: str = "t") -> Post:
    return Post("x", "b", "quote", text, "https://e.com", due, None)


def test_queue_enqueue_due_ordering_and_idempotence(tmp_path: Path) -> None:
    queue = FileQueue(tmp_path / "queue")
    assert queue.due(10) == []
    queue.enqueue(post(5, "later"))
    queue.enqueue(post(1, "first"))
    queue.enqueue(post(1, "first"))
    queue.enqueue(post(99, "future"))
    assert [p.text for p in queue.due(10)] == ["first", "later"]
    assert len(list((tmp_path / "queue").rglob("*.json"))) == 3
    assert len(queue.all()) == 3


def test_ledger_round_trip_and_tamper_detection(tmp_path: Path) -> None:
    path = tmp_path / "ledger" / "events.jsonl"
    ledger = JsonlLedger(path)
    assert ledger.events() == [] and ledger.verify() == []
    ledger.append(EventKind.ATTEMPT, "p", "x", 1)
    ledger.append(EventKind.PUBLISHED, "p", "x", 2, remote_id="r1")
    assert [e.kind for e in ledger.events()] == [EventKind.ATTEMPT, EventKind.PUBLISHED]
    assert ledger.verify() == []
    path.write_text(path.read_text().replace('"remote_id": "r1"', '"remote_id": "r2"'))
    path.write_text(path.read_text().replace('"remote_id":"r1"', '"remote_id":"r2"'))
    assert ledger.verify() != []


def test_clock_is_recent() -> None:
    assert SystemClock().now() > 1_700_000_000
