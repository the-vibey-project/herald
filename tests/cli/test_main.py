import os
import shutil
from pathlib import Path

import pytest

from herald.cli import main as cli_main
from herald.cli.main import main
from herald.domain.ledger import EventKind
from herald.domain.post import Post
from herald.infrastructure.env_secrets import EnvSecrets
from herald.infrastructure.file_queue import FileQueue
from herald.infrastructure.jsonl_ledger import JsonlLedger
from herald.infrastructure.keychain_secrets import KeychainSecrets
from herald.infrastructure.system_clock import SystemClock
from tests.infrastructure.fakes import Recorder

REPO = Path(__file__).resolve().parents[2]
REAL_SECRETS = cli_main._secrets  # captured before the autouse fixture replaces it


@pytest.fixture(autouse=True)
def no_real_keychain(monkeypatch: pytest.MonkeyPatch) -> None:
    """Credentials come from the test's environment only, never from this machine's Keychain."""
    monkeypatch.setattr("herald.cli.main._secrets", lambda: EnvSecrets(os.environ))


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--version"]) == 0
    assert capsys.readouterr().out.startswith("herald ")


def test_usage_on_unknown(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["nope"]) == 2
    assert "usage" in capsys.readouterr().err


def test_reads_process_argv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.argv", ["herald", "--version"])
    assert main() == 0


def project(tmp_path: Path) -> Path:
    (tmp_path / "config").mkdir()
    fixtures = REPO / "tests" / "fixtures" / "config"
    shutil.copy(fixtures / "channels.toml", tmp_path / "config" / "channels.toml")
    shutil.copy(fixtures / "sources.toml", tmp_path / "config" / "sources.toml")
    return tmp_path


def test_the_real_secrets_read_the_environment_then_the_keychain() -> None:
    assert isinstance(REAL_SECRETS(), KeychainSecrets)


def drafted_ledger(root: Path) -> JsonlLedger:
    ledger = JsonlLedger(root / "ledger" / "events.jsonl")
    ledger.append(EventKind.DRAFTED, "p1", "x", SystemClock().now(), detail="hand-post this")
    return ledger


def test_audit_is_clean_for_an_intact_ledger(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = project(tmp_path)
    drafted_ledger(root)
    assert main(["--root", str(root), "audit"]) == 0
    assert "ledger intact" in capsys.readouterr().out


def test_audit_reports_tampering(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = project(tmp_path)
    drafted_ledger(root)
    ledger = root / "ledger" / "events.jsonl"
    ledger.write_text(ledger.read_text().replace("drafted", "failed"))
    assert main(["--root", str(root), "audit"]) == 1
    assert "problem" in capsys.readouterr().out


class FakeLlm:
    def __init__(self, *args: object) -> None:
        """Stands in for ``ClaudeCodeLlm(executable, model)``."""

    reply = (
        "Why do the heavens declare so much? Field Notes asks it, and the free chapter "
        "is online. Read it today."
    )
    #: A post about vibey itself may use the name; a book post may not (see ``QualityScorer``).
    vibey_reply = (
        "Why do agents need a conductor? Vibey records every step. Join the Vibey Discord."
    )

    def complete(self, prompt: str) -> str:
        if "strict fact-checker" in prompt:
            return "OK"
        return self.vibey_reply if "vibey" in prompt.lower() else self.reply


def generate_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = project(tmp_path)
    shutil.copy(
        REPO / "tests" / "fixtures" / "config" / "herald.toml", root / "config" / "herald.toml"
    )
    books = tmp_path / "Books"
    manuscript = books / "manuscripts" / "field-notes"
    manuscript.mkdir(parents=True)
    paragraph = "The heavens declare the glory of God and the skies proclaim His handiwork to all. "
    (manuscript / "01_one.md").write_text("# One\n" + "\n\n".join([paragraph * 2] * 60))
    monkeypatch.setenv("HERALD_BOOKS_ROOT", str(books))
    vibey = tmp_path / "vibey"
    vibey.mkdir()
    (vibey / "README.md").write_text(
        "Vibey conducts AI coding agents through six phases and records every step in an "
        "append-only ledger, so no job is ever lost.\n\nIt keeps its engines local, so the "
        "agents run on the machine of the developer who started them, not in a vendor's cloud."
    )
    monkeypatch.setenv("HERALD_PROJECT_ROOT", str(vibey))
    learn = tmp_path / "learn"  # no lessons: the courses are skipped for want of a source
    learn.mkdir()
    monkeypatch.setenv("HERALD_COURSES_ROOT", str(learn))
    monkeypatch.setattr("herald.cli.main.ClaudeCodeLlm", FakeLlm)
    monkeypatch.setattr(
        "herald.cli.main.shutil.which", lambda name: "/bin/claude" if name == "claude" else None
    )
    return root


def post_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project where only Discord has credentials, and the platform answers every request."""
    root = generate_project(tmp_path, monkeypatch)
    monkeypatch.setenv("HERALD_DISCORD_WEBHOOK", "https://hook")
    for name in ("BLUESKY_HANDLE", "MASTODON_INSTANCE", "DEVTO_API_KEY", "HASHNODE_TOKEN"):
        monkeypatch.delenv(f"HERALD_{name}", raising=False)
    monkeypatch.setattr("herald.cli.main.DEFAULT_REQUESTER", Recorder(*[{"id": "m1"}] * 9))
    return root


def test_post_drafts_and_publishes_one_post_per_ready_channel(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = post_project(tmp_path, monkeypatch)
    # Hashnode wants an article and the fake model only writes a blurb, so it is dropped (exit 1).
    assert main(["--root", str(root), "post"]) == 1
    out = capsys.readouterr().out
    assert f"{'published':12} {'discord':14} m1" in out
    assert (
        f"{'drafted':12} {'x':14} " in out and "Tap to post: https://x.com/intent/post?text=" in out
    )
    assert f"{'skipped':12} {'bluesky':14} missing BLUESKY_HANDLE" in out
    assert f"{'skipped':12} {'tiktok':14} needs ffmpeg, which this machine does not have" in out
    assert f"{'dropped':12} {'hashnode':14} " in out and "not a article post" in out
    assert {p.channel for p in FileQueue(root / "queue").all()} == {"discord", "x"}
    assert main(["--root", str(root), "audit"]) == 0


def test_post_can_be_limited_to_the_channels_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = post_project(tmp_path, monkeypatch)
    assert main(["--root", str(root), "post", "--channels", "discord,x"]) == 0
    out = capsys.readouterr().out
    assert "published" in out and "discord" in out and "drafted" in out
    assert "hashnode" not in out and "bluesky" not in out


def test_post_refuses_a_channel_that_does_not_exist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = post_project(tmp_path, monkeypatch)
    assert main(["--root", str(root), "post", "--channels", "discord,nope"]) == 2
    assert "unknown channel: nope" in capsys.readouterr().err
    assert not (root / "ledger").exists()


def test_post_needs_the_claude_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = post_project(tmp_path, monkeypatch)
    monkeypatch.setattr("herald.cli.main.shutil.which", lambda name: None)
    assert main(["--root", str(root), "post"]) == 1
    assert "claude" in capsys.readouterr().err


def test_post_exits_nonzero_when_a_channel_could_not_post(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = post_project(tmp_path, monkeypatch)
    monkeypatch.setattr(FakeLlm, "reply", "")
    assert main(["--root", str(root), "post", "--channels", "discord", "--attempts", "1"]) == 1
    assert f"{'dropped':12} {'discord':14}" in capsys.readouterr().out


def test_post_can_promote_the_project_discord(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = post_project(tmp_path, monkeypatch)
    assert main(["--root", str(root), "post", "--channels", "x"]) == 0
    [queued] = FileQueue(root / "queue").all()
    assert queued.product_slug == "vibey"
    assert "https://discord.gg/example?" in queued.text and "utm_campaign=vibey" in queued.text


def test_a_channel_already_at_its_daily_cap_is_skipped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = post_project(tmp_path, monkeypatch)
    ledger = JsonlLedger(root / "ledger" / "events.jsonl")
    for n in range(2):  # Discord's cap is 2 a day
        ledger.append(EventKind.PUBLISHED, f"old{n}", "discord", SystemClock().now(), "m")
    assert main(["--root", str(root), "post", "--channels", "discord"]) == 0
    assert "daily cap reached" in capsys.readouterr().out
    assert FileQueue(root / "queue").all() == []


def test_books_root_comes_from_sources_toml(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from herald.cli.main import _books_root

    monkeypatch.delenv("HERALD_BOOKS_ROOT", raising=False)
    (tmp_path / "config").mkdir()
    shutil.copy(
        REPO / "tests" / "fixtures" / "config" / "sources.toml",
        tmp_path / "config" / "sources.toml",
    )
    assert _books_root(tmp_path).name == "Books"


def test_doctor_reports_missing_credentials_and_exits_nonzero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = project(tmp_path)
    for name in ("DISCORD_WEBHOOK", "BLUESKY_HANDLE"):
        monkeypatch.delenv(f"HERALD_{name}", raising=False)
    monkeypatch.setenv("HERALD_DEVTO_API_KEY", "k")
    monkeypatch.setattr("herald.cli.main.shutil.which", lambda name: "/bin/claude")
    channels = root / "config" / "channels.toml"
    head, tiktok = channels.read_text().split("[tiktok]")
    channels.write_text(head + "[tiktok]" + tiktok.replace("draft_only", "auto", 1))
    assert main(["--root", str(root), "doctor"]) == 1
    out = capsys.readouterr().out
    assert "bluesky" in out and "missing BLUESKY_HANDLE" in out
    assert "devto" in out and "ready" in out
    assert "x " in out and "draft_only" in out
    assert "tiktok" in out and "no adapter yet" in out
    assert "x              draft_only" in out and "drafts only" in out


def test_doctor_passes_when_nothing_automated_is_unready(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = project(tmp_path)
    monkeypatch.setattr("herald.cli.main.shutil.which", lambda name: "/bin/claude")
    (root / "config" / "channels.toml").write_text(
        '[x]\nmode="draft_only"\ndaily_cap=1\nplatform_daily_limit=5\nmax_links=1\n'
        "max_chars=10\ncost_per_post_micros=0\n"
    )
    assert main(["--root", str(root), "doctor"]) == 0
    assert "/bin/claude" in capsys.readouterr().out
    monkeypatch.setattr("herald.cli.main.shutil.which", lambda name: None)
    assert main(["--root", str(root), "doctor"]) == 1
    assert "not found on PATH" in capsys.readouterr().out


def test_digest_writes_a_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = project(tmp_path)
    shutil.copy(
        REPO / "tests" / "fixtures" / "config" / "manual_tasks.toml",
        root / "config" / "manual_tasks.toml",
    )
    drafted_ledger(root)
    assert main(["--root", str(root), "digest"]) == 0
    out = capsys.readouterr().out
    assert "hand-post this" in out and "Goodreads" in out
    assert len(list((root / "digests").glob("*.md"))) == 1


def test_project_root_comes_from_sources_toml_and_may_be_absent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from herald.cli.main import _project_root

    monkeypatch.delenv("HERALD_PROJECT_ROOT", raising=False)
    (tmp_path / "config").mkdir()
    sources = tmp_path / "config" / "sources.toml"
    shutil.copy(REPO / "tests" / "fixtures" / "config" / "sources.toml", sources)
    assert _project_root(tmp_path) == Path("~/git/vibey")
    sources.write_text('[roots]\nbooks = "~/Books"\n')
    assert _project_root(tmp_path) is None


def learning_project(tmp_path: Path) -> Path:
    root = project(tmp_path)
    shutil.copy(
        REPO / "tests" / "fixtures" / "config" / "herald.toml", root / "config" / "herald.toml"
    )
    return root


def test_insights_say_so_when_nothing_has_been_measured(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = learning_project(tmp_path)
    assert main(["--root", str(root), "insights"]) == 0
    out = capsys.readouterr().out
    assert out.count("nothing measured yet") == 3 and "weights drawn for the next plan" in out


def test_metrics_and_insights_close_the_loop_from_a_published_post(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = learning_project(tmp_path)
    post = Post("bluesky", "example_book", "hook_title", "text", "https://e.com", 1)
    FileQueue(root / "queue").enqueue(post)
    ledger = JsonlLedger(root / "ledger" / "events.jsonl")
    old = SystemClock().now() - 5 * 86_400
    ledger.append(EventKind.PUBLISHED, post.post_id(), "bluesky", old, "at://x/1")
    monkeypatch.setattr(
        "herald.cli.main.DEFAULT_REQUESTER",
        Recorder({"posts": [{"likeCount": 3, "replyCount": 1}]}),
    )
    assert main(["--root", str(root), "metrics"]) == 0
    assert "1 recorded, 0 unchanged" in capsys.readouterr().out

    assert main(["--root", str(root), "insights"]) == 0
    out = capsys.readouterr().out
    assert "example_book" in out and "hook_title" in out and "bluesky" in out
    assert "mean reward 0.70" in out  # 3 likes + 1 reply = 7 of the 10 points for a full win

    monkeypatch.setattr("herald.cli.main.DEFAULT_REQUESTER", Recorder())  # answers nothing: errors
    ledger.append(EventKind.PUBLISHED, "other", "bluesky", old, "at://x/2")
    assert main(["--root", str(root), "metrics"]) == 0
    assert "error  bluesky at://x/2" in capsys.readouterr().out


class FakeAttacher:
    """Stands in for the audiogram maker: marks the post with a video link."""

    def __init__(self, assets: object, renderer: object, host: object) -> None:
        self.host = host

    def has_media(self, slug: str) -> bool:
        return True

    def attach(self, post: Post) -> Post:
        import dataclasses

        return dataclasses.replace(post, media_url=f"https://cdn.example/{post.post_id()}.mp4")


def test_a_machine_with_ffmpeg_and_r2_secrets_drafts_tiktok_with_a_video_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = post_project(tmp_path, monkeypatch)
    for name in (
        "R2_ACCOUNT_ID",
        "R2_BUCKET",
        "R2_ACCESS_KEY_ID",
        "R2_SECRET_ACCESS_KEY",
        "R2_PUBLIC_URL",
    ):
        monkeypatch.setenv(f"HERALD_{name}", "v")
    monkeypatch.setattr("herald.cli.main.shutil.which", lambda name: f"/opt/bin/{name}")
    monkeypatch.setattr("herald.cli.main.AudiogramAttacher", FakeAttacher)
    assert main(["--root", str(root), "post", "--channels", "tiktok"]) == 0
    [tiktok] = FileQueue(root / "queue").all()
    assert tiktok.channel == "tiktok" and tiktok.media_url and tiktok.media_url.endswith(".mp4")
    assert f"{'drafted':12} {'tiktok':14}" in capsys.readouterr().out


def test_courses_root_comes_from_sources_toml_and_may_be_absent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from herald.cli.main import _courses_root

    monkeypatch.delenv("HERALD_COURSES_ROOT", raising=False)
    (tmp_path / "config").mkdir()
    sources = tmp_path / "config" / "sources.toml"
    shutil.copy(REPO / "tests" / "fixtures" / "config" / "sources.toml", sources)
    assert _courses_root(tmp_path) == Path("~/git/courses")
    sources.write_text('[roots]\nbooks = "~/Books"\n')
    assert _courses_root(tmp_path) is None


def test_without_r2_the_tiktok_video_is_kept_on_this_machine(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from herald.infrastructure.local_media_host import LocalMediaHost

    root = post_project(tmp_path, monkeypatch)
    monkeypatch.setattr("herald.cli.main.shutil.which", lambda name: f"/opt/bin/{name}")
    hosts: list[object] = []

    class SpyAttacher(FakeAttacher):
        def __init__(self, assets: object, renderer: object, host: object) -> None:
            hosts.append(host)

    monkeypatch.setattr("herald.cli.main.AudiogramAttacher", SpyAttacher)
    assert main(["--root", str(root), "post", "--channels", "tiktok"]) == 0
    assert isinstance(hosts[0], LocalMediaHost)
    assert f"{'drafted':12} {'tiktok':14}" in capsys.readouterr().out


def test_private_folders_in_sources_toml_extend_the_source_policy(tmp_path: Path) -> None:
    from herald.cli.main import _policy

    (tmp_path / "config").mkdir()
    sources = tmp_path / "config" / "sources.toml"
    sources.write_text('private_folders = ["Taxes"]\n[roots]\nbooks = "~/Books"\n')
    with pytest.raises(ValueError, match="private folder"):
        _policy(tmp_path).check_root(Path("/Users/a/Taxes/Books"))
    sources.write_text('[roots]\nbooks = "~/Books"\n')
    _policy(tmp_path).check_root(Path("/Users/a/Taxes/Books"))
