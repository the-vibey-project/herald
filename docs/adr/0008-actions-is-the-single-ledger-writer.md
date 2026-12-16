# ADR 0008: GitHub Actions is the single writer of the ledger

**Status:** superseded by ADR 0017 (the laptop is now the only writer)

The ledger is a hash chain: each line's link covers the previous one. If the Mac and Actions
both appended, a rejected push could drop a `published` event and the next run would send
that post again, and a rebase over two appenders cannot be resolved by a merge.

So only the `publish` workflow writes `ledger/events.jsonl`, one run at a time
(`concurrency: herald-publish`, never cancelled). It audits the chain before and after,
commits the ledger back, and fails loudly rather than guess if the push cannot be rebased.
Approvals are ledger events too, so they run through the same workflow (`workflow_dispatch`,
input `approve`), which also makes them possible from a phone. The Mac only adds files under
`queue/` and `digests/`, which can never conflict with the ledger.
