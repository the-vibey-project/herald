# ADR 0001: Free only, enforced by a cost guard in the domain

**Status:** accepted. Amended by ADR 0016: the Claude Code CLI on the operator's subscription is the one declared exception.

herald must cost $0 to run, again and again. A promise is not enough, so the rule is code:
every channel adapter declares `cost_per_post_micros`, and `ChannelPolicy.effective_mode()`
downgrades any `auto` channel with a nonzero cost to `draft_only`. X's API has charged per
post since February 2026, so X can only ever produce drafts in the digest. The same rule
covers the model (local GPT-OSS 20B through Ollama), media (Pillow, ffmpeg) and hosting
(GitHub Actions free minutes, Cloudflare R2 free tier). Adding a paid service means
changing the guard in a reviewed pull request, not flipping a setting.

**Consequences:** `herald doctor` prints each channel's declared cost; a test fails if an
adapter reports a cost and is configured `auto`.
