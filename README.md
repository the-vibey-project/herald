# herald

A free, relentless, rule-abiding marketing bot for an author's books, courses and open-source
project. One command on your laptop, `uv run herald post`, drafts a checked post for every channel
with the [Claude Code](https://claude.com/claude-code) CLI and publishes it, with no approval step
and nothing running by itself (ADR 0016, ADR 0017). It posts only where a platform allows bots,
turns everything else into a to-do list, and adds no bill beyond your Claude subscription
(ADR 0001).

## What it does

- Rotates through your books, courses and projects so no one title takes over (ADR 0018).
- Writes each post from the real source text: quotations must appear verbatim in it, are capped at
  a tenth of a work, and a post that is not grounded is dropped (ADR 0003, ADR 0005).
- Publishes to Bluesky, Mastodon, LinkedIn, a Facebook Page, Instagram, Threads, Discord, Dev.to
  and a Brevo newsletter; drafts X, TikTok and Hashnode; lists Reddit, Hacker News, Product Hunt,
  Goodreads and Amazon as to-dos for you (ADR 0006).
- Learns which angles and channels earn engagement (ADR 0010).

## Quick start

```bash
uv sync --extra dev
# 1. Describe what you market: config/herald.toml (the book and course are placeholders)
# 2. Point config/sources.toml at your manuscripts, project and course lessons
# 3. Add each channel's secrets (docs/runbooks/accounts.md), then set its mode to "auto"
uv run herald doctor
uv run herald post --channels bluesky   # one channel at a time while you are testing
```

Needs Python 3.12+, [`uv`](https://docs.astral.sh/uv/) and the `claude` CLI signed in. Secrets live
in the macOS Keychain (service `herald`) or `HERALD_<NAME>` environment variables; set
`OPERATOR_NAME` to the name that signs your newsletter and Instagram cards. Keep your own
`ledger/`, `queue/` and `media-cache/` in a private repository, never this one.

## Develop

See [CONTRIBUTING.md](CONTRIBUTING.md). The decisions are in `docs/adr/`.

Part of the [vibey project](https://github.com/the-vibey-project). MIT licensed.
