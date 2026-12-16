# ADR 0012: X stays a draft, finished by one tap, and nothing drives it with a cookie

**Status:** accepted

Asked to automate X fully, herald looked at XActions (github.com/nirholas/XActions), a toolkit
that drives X's internal GraphQL API with the browser's session cookies (`auth_token` and
`ct0`) and also offers follow, unfollow, like and DM automation. It was rejected.

- **ADR 0001 (free only).** X's official API charges per post, which is why X is draft-only. A
  cookie posts without paying, but only by going around the paid door. That is a workaround for
  the cost guard, not compliance with it.
- **ADR 0006 (bots only where bots are welcome).** X's automation rules allow posting bots
  through the official API. Driving the site with a user session is not that, and the toolkit's
  own disclaimer says accounts can be restricted. Its follow, like and DM tools are exactly what
  herald never automates.
- **Secrets.** A session cookie jar has no scopes. Stored as an Actions secret, a leak is a
  hijacked account, not a revoked token, and third-party code would hold it. The X account is
  the one asset herald cannot replace.

**What herald does instead.** The draft for X now ends with `Tap to post: <link>`, an
`https://x.com/intent/post?text=...` URL (`LinkBuilder.draft_link`). Opening it fills X's
composer with the already-grounded text; a person presses Post. It is free and allowed, because
a person acts, and it turns the chore from copy and paste into one tap. Only X has such a link.

**What would change this.** If X's API cost is accepted, declare it on the channel
(`cost_per_post_micros`), relax ADR 0001 for X alone in a new ADR with a daily spend cap, and
switch `mode` to `auto` with a proper API publisher. Not a cookie.
