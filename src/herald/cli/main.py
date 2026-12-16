"""The ``herald`` console entry point."""

import os
import random
import shutil
import sys
import tomllib
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from herald import __version__
from herald.application.collect_metrics import CollectMetrics
from herald.application.generate_post import GeneratePost
from herald.application.interfaces.media_attacher_interface import MediaAttacherInterface
from herald.application.interfaces.queue_interface import QueueInterface
from herald.application.learn_weights import Learning, LearnWeights
from herald.application.post_now import PostNow
from herald.application.publish_post import PublishPost
from herald.domain.bandit import AngleBandit
from herald.domain.catalog import Catalog
from herald.domain.channel_policy import ChannelMode, ChannelPolicy
from herald.domain.digest import DigestBuilder
from herald.domain.source_policy import SourcePolicy
from herald.infrastructure.audio_assets import AudioAssets
from herald.infrastructure.audiogram_attacher import AudiogramAttacher
from herald.infrastructure.audiogram_renderer import AudiogramRenderer
from herald.infrastructure.book_reader import BookReader
from herald.infrastructure.claude_code_llm import ClaudeCodeLlm, model_from
from herald.infrastructure.course_reader import CourseReader
from herald.infrastructure.env_secrets import EnvSecrets
from herald.infrastructure.file_queue import FileQueue
from herald.infrastructure.jsonl_ledger import JsonlLedger
from herald.infrastructure.keychain_secrets import KeychainSecrets
from herald.infrastructure.local_media_host import LocalMediaHost
from herald.infrastructure.metrics_source_factory import MetricsSourceFactory
from herald.infrastructure.project_reader import ProjectReader
from herald.infrastructure.publisher_factory import REQUIRED, PublisherFactory
from herald.infrastructure.requester import DEFAULT_REQUESTER
from herald.infrastructure.system_clock import SystemClock
from herald.infrastructure.toml_catalog_repository import TomlCatalogRepository
from herald.infrastructure.toml_channel_policy_repository import TomlChannelPolicyRepository
from herald.infrastructure.toml_manual_task_repository import TomlManualTaskRepository

USAGE = (
    "usage: herald (--version | post [--channels a,b,c] [--attempts N] [--candidates N] | "
    "audit | metrics | insights | doctor | digest) [--root DIR]"
)
DAY = 86_400


def main(argv: Sequence[str] | None = None) -> int:
    """Run herald; a module-level function because the console-script contract needs one.

    This is a composition root: the only place adapters are built (ADR 0002).
    """
    args = list(sys.argv[1:] if argv is None else argv)
    root = Path(".")
    if "--root" in args:
        index = args.index("--root")
        root = Path(args[index + 1])
        del args[index : index + 2]
    if args == ["--version"]:
        print(f"herald {__version__}")
        return 0
    ledger = JsonlLedger(root / "ledger" / "events.jsonl")
    if args == ["audit"]:
        problems = ledger.verify()
        for problem in problems:
            print(problem)
        print("ledger intact" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0
    if args == ["doctor"]:
        return _doctor(root)
    if args == ["digest"]:
        return _digest(root, ledger)
    if args == ["metrics"]:
        return _metrics(ledger)
    if args == ["insights"]:
        return _insights(root, ledger)
    if args[:1] == ["post"]:
        return _post(root, ledger, dict(zip(args[1::2], args[2::2], strict=False)))
    print(USAGE, file=sys.stderr)
    return 2


def _books_root(root: Path) -> Path:
    override = os.environ.get("HERALD_BOOKS_ROOT")
    if override:
        return Path(override)
    sources = tomllib.loads((root / "config" / "sources.toml").read_text(encoding="utf-8"))
    return Path(sources["roots"]["books"])


def _doctor(root: Path) -> int:
    """Show each channel's mode, cost and missing credentials; exit 1 if any auto channel lacks some."""
    policies = TomlChannelPolicyRepository(root / "config" / "channels.toml").load()
    factory = PublisherFactory(_secrets(), DEFAULT_REQUESTER, SystemClock())
    claude = shutil.which("claude")
    print(f"{'claude':14} {'model':11} {claude or 'not found on PATH: `herald post` cannot draft'}")
    unready = 0 if claude else 1
    for name, policy in policies.items():
        mode = policy.effective_mode().value
        missing = factory.missing(name)
        if name not in REQUIRED:
            note = "no adapter yet" if mode == "auto" else "drafts only"
        else:
            note = f"missing {', '.join(missing)}" if missing else "ready"
        if mode == "auto" and (name not in REQUIRED or missing):
            unready += 1
        print(f"{name:14} {mode:11} cost={policy.cost_per_post_micros:>7}  {note}")
    return 1 if unready else 0


def _digest(root: Path, ledger: JsonlLedger) -> int:
    """Write today's digest to digests/<day>.md and print it."""
    now = SystemClock().now()
    label = datetime.fromtimestamp(now, UTC).strftime("%Y-%m-%d")
    tasks = TomlManualTaskRepository(root / "config" / "manual_tasks.toml").load()
    text = DigestBuilder().render(label, ledger.events(), tasks, now - DAY)
    target = root / "digests" / f"{label}.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(text)
    return 0


def _secrets() -> KeychainSecrets:
    """The environment first, then the login Keychain, so a laptop run finds every credential."""
    return KeychainSecrets(EnvSecrets(os.environ))


def _post(root: Path, ledger: JsonlLedger, options: dict[str, str]) -> int:
    """Draft and publish one post per channel, now. Exit 1 if any channel did not post."""
    clock = SystemClock()
    policies = TomlChannelPolicyRepository(root / "config" / "channels.toml").load()
    catalog = TomlCatalogRepository(root / "config" / "herald.toml").load()
    claude = shutil.which("claude")
    if claude is None:
        print("the Claude Code CLI (claude) is not on your PATH", file=sys.stderr)
        return 1
    requested = (
        [c for c in options["--channels"].split(",") if c] if "--channels" in options else None
    )
    unknown = [c for c in requested or [] if c not in policies]
    if unknown:
        print(f"unknown channel: {', '.join(unknown)}", file=sys.stderr)
        return 2
    factory = PublisherFactory(_secrets(), DEFAULT_REQUESTER, clock)
    chosen = requested if requested is not None else sorted(policies)
    # A channel that publishes for real needs its credentials; check before any model time is spent.
    blocked = {
        name: f"missing {', '.join(factory.missing(name))}"
        for name in chosen
        if policies[name].effective_mode() is ChannelMode.AUTO
        and (name not in REQUIRED or factory.missing(name))
    }
    queue = FileQueue(root / "queue")
    publisher = PublishPost(ledger, factory.build(), policies, clock)
    generator = _generator(root, catalog, queue, claude)
    learning = _learning(ledger, catalog, queue)
    results = PostNow(
        catalog, generator, queue, ledger, publisher, policies, clock, _attachers(root, policies)
    ).run(
        [c for c in chosen if c not in blocked],
        int(options.get("--attempts", "4")),
        int(options.get("--candidates", "1")),
        learned=learning.weights,
    )
    failed = 0
    for name, reason in blocked.items():
        print(f"{'skipped':12} {name:14} {reason}")
    for result in results:
        print(f"{result.outcome:12} {result.channel:14} {result.detail}")
        failed += result.outcome in ("failed", "error", "dropped")
    return 1 if failed else 0


def _policy(root: Path) -> SourcePolicy:
    """The source policy: the built-in private folders plus ``private_folders`` in sources.toml."""
    sources = tomllib.loads((root / "config" / "sources.toml").read_text(encoding="utf-8"))
    return SourcePolicy(sources.get("private_folders", ()))


def _project_root(root: Path) -> Path | None:
    override = os.environ.get("HERALD_PROJECT_ROOT")
    if override:
        return Path(override)
    sources = tomllib.loads((root / "config" / "sources.toml").read_text(encoding="utf-8"))
    configured = sources["roots"].get("project")
    return Path(configured) if configured else None


def _courses_root(root: Path) -> Path | None:
    override = os.environ.get("HERALD_COURSES_ROOT")
    if override:
        return Path(override)
    sources = tomllib.loads((root / "config" / "sources.toml").read_text(encoding="utf-8"))
    configured = sources["roots"].get("courses")
    return Path(configured) if configured else None


def _generator(root: Path, catalog: Catalog, queue: QueueInterface, claude: str) -> GeneratePost:
    project = _project_root(root)
    learn = _courses_root(root)
    policy = _policy(root)
    return GeneratePost(
        catalog,
        BookReader(_books_root(root), policy),
        ClaudeCodeLlm(claude, model_from(os.environ)),
        queue,
        ProjectReader(project, policy) if project else None,
        CourseReader(learn, policy) if learn else None,
    )


def _learning(ledger: JsonlLedger, catalog: Catalog, queue: QueueInterface) -> Learning:
    # random.betavariate is the bandit's only source of chance, passed in so the domain stays pure.
    bandit = AngleBandit(random.betavariate)
    return LearnWeights(ledger, queue, catalog, bandit).run()


def _metrics(ledger: JsonlLedger) -> int:
    """Read engagement for recent posts back from each platform and record it."""
    sources = MetricsSourceFactory(_secrets(), DEFAULT_REQUESTER).build()
    report = CollectMetrics(ledger, sources, SystemClock()).run()
    for error in report.errors:
        print(f"error  {error}")
    print(f"{report.recorded} recorded, {report.unchanged} unchanged")
    return 0


def _insights(root: Path, ledger: JsonlLedger) -> int:
    """Show what the bandit has learned: per book, per angle and per channel."""
    catalog = TomlCatalogRepository(root / "config" / "herald.toml").load()
    learning = _learning(ledger, catalog, FileQueue(root / "queue"))
    for title, arms in (
        ("books", learning.books),
        ("angles", learning.angles),
        ("channels", learning.channels),
    ):
        print(title)
        for name, stats in sorted(arms.items(), key=lambda kv: -kv[1].reward / kv[1].trials):
            print(
                f"  {name:32} {stats.trials:3} posts  mean reward {stats.reward / stats.trials:.2f}"
            )
        if not arms:
            print("  nothing measured yet")
    print("weights drawn for the next plan (a fresh draw each run)")
    for slug, weight in sorted(learning.weights.items(), key=lambda kv: -kv[1]):
        print(f"  {slug:32} {weight}")
    return 0


def _attachers(root: Path, policies: dict[str, ChannelPolicy]) -> dict[str, MediaAttacherInterface]:
    """Audiogram makers for the channels that need video, if this machine can make them.

    It needs ffmpeg. The video is kept in ``media-cache/`` unless the R2 secrets are set, then it
    is hosted there. Without ffmpeg a run reports a gap instead, so a laptop that cannot render
    never silently drops TikTok.
    """
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        return {}
    host = PublisherFactory(_secrets(), DEFAULT_REQUESTER, SystemClock()).media_host()
    host = host or LocalMediaHost(root / "media-cache")
    attacher = AudiogramAttacher(AudioAssets(_books_root(root)), AudiogramRenderer(ffmpeg), host)
    return {name: attacher for name, policy in policies.items() if policy.requires_media}


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
