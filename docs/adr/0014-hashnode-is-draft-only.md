# ADR 0014: Hashnode is draft-only because its API is no longer free

**Status:** accepted

Hashnode announced on 2026-05-13 that free GraphQL API access is retired: every request,
reads and publishing, needs a Pro plan on the publication. `gql.hashnode.com` now redirects to
that announcement. ADR 0001 says nothing herald runs may cost money, so the publisher cannot be
switched on.

Hashnode is therefore a draft channel, like X (ADR 0012). It keeps `long_form = true`
(ADR 0013), so `plan` writes a whole article for it, and `publish` records a `drafted` event
whose detail is that article. The digest lists it and the manual task says how to paste it and
set the canonical link. The last line of the draft is the tracked link, which is also what the
canonical link should be.

`HashnodePublisher` stays in the tree and is covered by tests. It is only built when
`HERALD_HASHNODE_TOKEN` and `HERALD_HASHNODE_PUBLICATION_ID` are set, and a channel in
`draft_only` mode never calls a publisher. To post automatically: pay for Pro, declare the cost,
relax ADR 0001 for Hashnode alone in a new ADR, and set `mode = "auto"`.
