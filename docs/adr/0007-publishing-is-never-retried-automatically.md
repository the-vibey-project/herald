# ADR 0007: Publishing is never retried automatically

**Status:** accepted

`vibey_bootstrap.http.build_session` retries POST up to five times on 500, 502, 503 and 504.
That is right for reads and for idempotent writes. It is wrong for a post: a webhook or a
feed post carries no idempotency key, so a 502 returned after the platform created the post
makes the retry publish it twice, and the ledger cannot see it because the retry happens
inside one `publish` call.

Every adapter and the local model therefore go through `publish_request`, which uses vibey's
hardened client with a session built with zero retries. A failure is raised, the ledger
records `failed`, and the next run decides (up to `MAX_FAILURES`). Mastodon additionally
sends an `Idempotency-Key`, so its next-run retry is safe; channels without one accept that
a lost response can produce one duplicate, which is rarer than a blind in-call retry and
visible in the ledger.
