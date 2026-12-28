# Contributing to herald

Thanks for helping. herald follows the vibey project's engineering standards.

```bash
uv sync --extra dev
uv run pre-commit run --all-files --hook-stage pre-push
```

Everything must pass before a merge: `ruff check .`, `ruff format --check .`, `mypy --strict`,
`lint-imports`, `bandit`, `pip-audit` and `pytest` at 100% branch coverage.

- Layers point inward (ADR 0002): `domain/` is pure; only `cli/` builds adapters.
- Every class has an interface beside it; a module-level function needs its reason written at the
  definition.
- Use `vibey.infrastructure.bootstrap` before any third-party or hand-rolled equivalent.
- Every hard call gets an ADR in `docs/adr/`. Edit `docs/agents/instructions.toml`, then run
  `python scripts/agent_instructions.py` to regenerate the agent rule files.
- Never commit secrets, a real catalog, a ledger or a queue. Use the fixtures in
  `tests/fixtures/config/` for tests.
- New channels: only where a platform's rules welcome bots (ADR 0006), and only free ones
  (ADR 0001); anything else is a draft or a to-do-list entry.
