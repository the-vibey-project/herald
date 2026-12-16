# ADR 0006: Auto where bots are allowed, a to-do list everywhere else

**Status:** accepted

Each channel runs in one of `auto`, `draft_only` or `disabled`. herald posts unattended only
on channels whose rules allow bots (LinkedIn own profile, Threads, Facebook Page, Instagram,
Discord webhook, Bluesky, Mastodon, dev.to, Hashnode, the opted-in newsletter), at caps
below each platform's limit. Reddit, Hacker News, Product Hunt, Goodreads, Amazon and
similar never get automation: herald writes ready-to-paste text into the daily digest.
herald never sends unsolicited DMs, follows, likes or replies, and never offers incentives
for reviews. TikTok stays `draft_only` until TikTok audits the app.
