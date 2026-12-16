# ADR 0009: Quote cards are rendered and hosted at publish time

**Status:** accepted

Instagram only publishes pictures, and fetches them itself from a public URL. Rather than
render cards during `plan` (on the Mac) and carry image URLs in the queue, the Instagram
adapter renders the card from the post's first sentence, uploads it to Cloudflare R2 under
`cards/<post id>.jpg`, and then creates the container, all inside one `publish` call.

Why: the queue stays plain text and diffable; the Actions run, which is already the only
ledger writer (ADR 0008), is the only thing that needs the R2 and Instagram secrets; and a
retry re-renders and overwrites the same key, so an upload that succeeded before a failed
publish leaves nothing to clean up. The cost is that rendering happens at post time, so a
rendering bug surfaces as a failed post, not a failed plan. The renderer has its own tests
and an image check, and Pillow is a normal dependency so every environment can draw cards.

R2 is the host because its free tier (10 GB, no egress fees) covers years of cards. Signing
is hand-written SigV4 (`sigv4.py`), tested against the published AWS example, to avoid a
heavyweight SDK for one PUT.
