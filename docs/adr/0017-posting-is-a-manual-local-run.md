# ADR 0017: Posting is one manual run on the operator's laptop

**Status:** accepted. Supersedes ADR 0008 and the scheduling parts of ADR 0004.

herald used to be four moving parts: a nightly launchd job that planned a week of posts, a
GitHub Actions cron that published them twice an hour, an approval step in between, and a metrics
workflow. The operator wants none of that running by itself. They want to start one command on the
laptop and have it draft and post everything, with nothing else involved.

`herald post [--channels a,b,c] [--attempts N] [--candidates N]` now does the whole job:

1. Pick the channels: the ones named, or every channel that is switched on and ready.
2. For each channel, one at a time: choose a book or project (least-served first, weighted by what
   the bandit has learned), draft one post with the Claude Code CLI (ADR 0016), run every check,
   and publish it straight away. No approval step.
3. Write the result to the ledger and print a line per channel. A draft-only channel (X, Hashnode,
   TikTok) records the draft and prints it, with X's one-tap link.

**What was removed.** The launchd job and `scripts/nightly.sh`; both publishing workflows (the CI
workflow stays: it runs tests, not posts); the `plan`, `publish`, `generate`, `approve` and
`schedule` commands; the approval step and its `require_approval` setting; and the slot planner.
Past `approved` events stay in the ledger because they are part of the hash chain.

**What was kept.**

- *Zero retries (ADR 0007).* A failed publish is recorded and never repeated by itself.
- *The ledger is one hash chain with one writer.* It is now the laptop. A run takes no lock, so
  do not start two at once. `herald audit` verifies the chain.
- *The daily cap and the platform limit.* A channel that has already reached them today is skipped
  before anything is drafted. A run posts at most one post per channel and the caps stop an
  accidental second run from flooding a feed.
- *`min_gap_days`.* The newsletter (ADR 0015) is skipped if a letter went out in the last seven
  days.
- *Posting is still unattended once started.* herald never waits on stdin.

**Credentials.** Nothing is read from GitHub any more. A run reads each credential from the
environment (`HERALD_<NAME>`) and falls back to the macOS login Keychain (service `herald`,
account `<NAME>`). Existing GitHub secrets cannot be read back, so each must be stored once on the
laptop; the runbook has the command.

**Trade-off.** Nothing posts while the laptop is closed, and there is no second device that can
post. That is what the operator asked for. Git still holds the queue files and the ledger, and the
operator commits and pushes them when they choose.
