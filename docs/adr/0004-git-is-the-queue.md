# ADR 0004: Git is the queue and the ledger lives beside it

**Status:** accepted. Scheduling superseded by ADR 0017: posts are drafted and published in one manual run.

Posts wait in `queue/<date>/<id>.json` and every attempt and result is appended to
`ledger/events.jsonl`, a hash chain produced with `vibey_bootstrap.audit`. The nightly Mac job
generates and pushes the queue; a GitHub Actions cron publishes what is due and commits the
results. Git gives durability (work outlives the machine, vibey ADR-0057), review, and a
free place to run. The ledger records `attempt` before an API call and `published(remote_id)`
after; an `attempt` with no result is reconciled against the channel before any retry. The
watermark is the ledger sequence number, never a timestamp.
