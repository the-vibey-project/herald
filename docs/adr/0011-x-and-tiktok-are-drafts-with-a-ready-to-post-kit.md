# ADR 0011: X and TikTok produce drafts, and TikTok's draft is a rendered video

**Status:** accepted

**X** is draft-only by ADR 0001: the API charges per post. `plan` now generates for draft-only
channels, `publish` records a `drafted` event (no approval needed, nothing leaves the building)
and the digest lists the text to paste.

**TikTok** was planned as an API integration that uploads to the creator's inbox (the
`video.upload` scope; the creator taps publish). That was dropped. TikTok rotates refresh
tokens: each refresh returns a new one and invalidates the old. A GitHub Actions run cannot
store the new value (workflows cannot rewrite their own secrets without a far more powerful
token), and a secret must never be committed (CLAUDE.md). A bot that works for a day and then
needs re-authorising is worse than one that asks for a minute of your time. The app would also
need TikTok's review.

So TikTok is a *ready-to-post kit*. The nightly Mac job (the only place the audiobook files
live) renders an audiogram with ffmpeg, uploads it to R2 and stores the link on the post
(`media_url`). The draft in the digest carries `Video: <link>` and the caption. Three
properties matter:

- Audiograms quote only the `-retail-sample.mp3` made for public sampling, never the full
  audiobook, in the spirit of the excerpt budget (ADR 0003).
- A channel with `requires_media = true` is planned only on a machine that can render; the
  planner reports a gap otherwise, so TikTok never silently disappears.
- A book with no audio is skipped for free, like one with no manuscript.

Revisit if TikTok stops rotating tokens, or if you decide a Mac-side upload with a Keychain
token is worth the app review.
