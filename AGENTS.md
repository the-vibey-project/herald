# herald

<!-- Generated from docs/agents/instructions.toml by scripts/agent_instructions.py -- edit that file, not this one. `python scripts/agent_instructions.py check` fails when they differ. -->

`herald` is a free, relentless, rule-abiding marketing bot for an author's books, courses and
open-source project. Python 3.12+, `uv`, onion layers
(`domain`, `application`, `infrastructure`, `cli`). It follows vibey's engineering standards.

## Rules

- **Free only.** Nothing herald runs may add a bill. A channel with a nonzero declared cost can only produce drafts (ADR 0001). The one exception is the Claude Code CLI on the operator's own subscription (ADR 0016).
- **Layers point inward.** `domain/` is pure: no I/O, clock, randomness or network. `application/` holds use cases and ports; `infrastructure/` holds adapters; only `cli/` builds them. Enforced by import-linter (ADR 0002).
- **Every class has an interface beside it.** `x.py` has `interfaces/x_interface.py`. A module-level function needs its reason written at the definition.
- **Dogfood the vibey family.** Use `vibey.infrastructure.bootstrap` (audit chain, retry, rate limit, HTTP, email, path safety) before any third-party or hand-rolled equivalent.
- **100% branch coverage per layer.** ruff, ruff format, mypy --strict, import-linter, bandit, pip-audit and pytest at 100% must pass before anything merges.
- **Grounded or dropped.** Quotations must appear verbatim in the source, and at most 10% of a book may ever be quoted (ADR 0003, ADR 0005).
- **Bots only where bots are welcome.** No automated DMs, follows, likes or unsolicited replies. Reddit, Hacker News, Product Hunt, Goodreads and Amazon get a to-do list, never automation (ADR 0006).
- **Secrets never enter the repository.** Credentials come from the macOS Keychain or the environment. Folders you list as private (and any folder named `personal`) are never read (ADR 0005).
- **Never block on a human.** herald never waits on stdin. It runs only when the operator starts `herald post` on the laptop, then drafts and posts with no approval step (ADR 0017).
- **Decisions are written down.** Every hard call gets an ADR in `docs/adr/`.
