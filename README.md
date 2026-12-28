# herald

You wrote the book, built the course or released the project. Now it needs a steady stream of
posts on many sites, and each post takes time you do not have.

**herald is a free marketing bot for your books, courses and open-source projects.** You run one
command on your Mac. It drafts a post for each channel you switched on, checks it against your own
text, and publishes it.

It is for authors, teachers and project maintainers who are at home in a terminal. You need a
Claude subscription, because herald writes with the [Claude Code](https://claude.com/claude-code)
command-line tool.

```bash
uv run herald post
```

> [!IMPORTANT]
> `herald post` publishes straight away. There is no approval step
> ([ADR 0017](docs/adr/0017-posting-is-a-manual-local-run.md)). Nothing goes out until you switch a
> channel on, and nothing runs by itself.

## What it does

- **Shares the attention.** It rotates through your books, courses and projects, so no one title
  takes over ([ADR 0018](docs/adr/0018-every-course-is-a-subject-and-ties-rotate.md)).
- **Writes from your real text.** Every quotation must appear word for word in the source. A draft
  the source does not support is dropped
  ([ADR 0005](docs/adr/0005-grounded-generation.md)).
- **Protects your work.** It never quotes more than a tenth of a book or course
  ([ADR 0003](docs/adr/0003-kdp-select-excerpt-budget.md)).
- **Learns which titles work.** `herald metrics` reads likes, reposts and replies from Bluesky,
  Mastodon and Threads. Books and courses that do well then come up more often
  ([ADR 0010](docs/adr/0010-metrics-and-the-bandit.md)). `herald insights` also shows results by
  angle and channel, but those do not change what it posts.
- **Adds no bill.** A channel that charges per post can only produce drafts
  ([ADR 0001](docs/adr/0001-free-only-cost-guard.md)). Writing uses the Claude subscription you
  already pay for, never an API key
  ([ADR 0016](docs/adr/0016-the-model-is-the-claude-code-cli.md)).

## Where it posts

herald posts only where a platform allows bots
([ADR 0006](docs/adr/0006-channel-modes.md)).

- **It publishes** to Bluesky, Mastodon, LinkedIn, a Facebook Page, Instagram, Threads, Discord,
  dev.to and a Brevo newsletter.
- **It writes drafts** for X, TikTok and Hashnode, and you post them yourself.
- **It lists to-dos** for Reddit, Hacker News, Product Hunt, Goodreads and Amazon. `herald digest`
  shows the drafts and the list.

## Quick start

You need a Mac, Python 3.12 or later, [`uv`](https://docs.astral.sh/uv/), and the `claude` command
signed in.

1. Get herald:

   ```bash
   git clone https://github.com/the-vibey-project/herald.git
   cd herald
   uv sync
   ```

2. Describe what you market in `config/herald.toml`. The book and course there are placeholders. The
   project is vibey, so replace that too unless you want to market it.
3. Point `config/sources.toml` at your files:
   - `books`: a folder that holds `manuscripts/<folder>/*.md` or `<slug>.epub`.
   - `courses`: a folder that holds `<slug>/manuscript/*.md`.
   - `project`: the folder with its `README.md` and `CONTRIBUTING.md`.
4. Add the secrets for one channel. The [accounts guide](docs/runbooks/accounts.md) says where to get
   each one.
5. In `config/channels.toml`, set that channel's `mode` to `"auto"`.
6. See what is ready and what is missing, then post to that one channel. **The post is public at
   once.** There is no preview:

   ```bash
   uv run herald doctor
   uv run herald post --channels bluesky
   ```

The accounts guide also lists [the other commands](docs/runbooks/accounts.md#running-herald-adr-0017).

## Keep your secrets and your data private

- **Secrets** live in the macOS Keychain, under the service name `herald`. You can also set them as
  `HERALD_<NAME>` environment variables. Never put one in a file here.
- **Your name** is the secret `OPERATOR_NAME`. It signs your newsletter and Instagram cards.
- **Your data** is in `ledger/`, `queue/`, `digests/` and `media-cache/`. Keep it in a private
  repository, never in this public one. Git ignores all of these here
  except `digests/`, so take care not to commit that one.

## Limits

- **It is early software:** version 0.1.0a1, an alpha.
- **It is made for a Mac,** because it looks up secrets with a macOS tool.
- **It runs one at a time.** Do not start two runs at once, because they write to the same record.
- **Projects get short posts only.** Articles and newsletters cover books and courses.
- **TikTok drafts need `ffmpeg`** and an audiobook sample to make a video from.
- **Instagram needs Cloudflare R2,** a file store, because Meta fetches each picture from a public
  address.

## Work on herald

[CONTRIBUTING.md](CONTRIBUTING.md) has the setup and the checks. The reasons behind each choice are
in the [decision records](docs/adr/).

herald is part of the [vibey project](https://github.com/the-vibey-project). It is under the
[MIT license](LICENSE).
