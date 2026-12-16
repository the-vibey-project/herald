# ADR 0010: Engagement is measured into the ledger and a bandit sets book weights

**Status:** accepted

**Measuring.** A daily `metrics` workflow reads likes, reposts, replies and (where a platform
reports it) views for posts published in the last 14 days and appends a `metrics` event to the
ledger when the counts changed. It is a ledger writer, so it shares the publish workflow's
concurrency group (ADR 0008). A `metrics` event never closes a dangling attempt: it says
something about a post, it is not the result of an attempt. Bluesky (public AppView), Mastodon
(public status endpoint) and Threads (insights) report today; the other channels do not yet.

**Rewarding.** `domain/reward_rules.py` turns an engagement into a number from 0 to 1. It is a
small file the author edits, because "what counts as a win" is a judgment about the business,
not a fact. KDP sales have no API, so clicks and replies are the closest honest proxies.

**Learning.** Thompson sampling over books: each book's belief is Beta(1 + reward, 1 + trials
- reward), a draw becomes a weight from 1 to 5, and the weights feed `BookRotation`, which
already accepted them. Three properties were chosen on purpose. The floor of 1 means no book is
ever dropped, only heard from less often, which keeps the persistence the bot exists for. Wide
beliefs with little data mean new or unmeasured books are still explored. And a post is judged
only a day after it went out, so a slow burner is not scored as a failure. Projects keep the
weight written in `herald.toml`: recruiting contributors is a standing goal, not an experiment.

**Limits.** Rewards are not normalised per channel, so a book posted mostly on a busy channel
looks better than it is. Angles and channels are measured and reported (`herald insights`) but
do not yet steer anything. Both follow from having little data; revisit once there is a month.
