# Accounts and tokens

herald reads each credential from the environment variable `HERALD_<NAME>` first, then from the
macOS login Keychain (service `herald`, account `<NAME>`, without the `HERALD_` prefix). It reads
nothing from GitHub. **Never commit a value.** `herald doctor` lists what is still missing.

Store a value in the Keychain once (herald never writes it; the prompt hides what you type):

```bash
for name in BLUESKY_HANDLE BLUESKY_APP_PASSWORD DISCORD_WEBHOOK MASTODON_INSTANCE MASTODON_TOKEN DEVTO_API_KEY; do
  read -s "value?$name: " && security add-generic-password -U -s herald -a "$name" -w "$value"
done
```

Do the same for any other name in the table below. Values you already put in GitHub Actions
cannot be read back from it, so each one has to be entered here once.

| Channel | Variables | How to get it |
|---|---|---|
| Discord | `HERALD_DISCORD_WEBHOOK` | Server Settings, Integrations, Webhooks, New Webhook, copy URL |
| Bluesky | `HERALD_BLUESKY_HANDLE`, `HERALD_BLUESKY_APP_PASSWORD` | Settings, Privacy and security, App passwords (never your real password) |
| Mastodon | `HERALD_MASTODON_INSTANCE`, `HERALD_MASTODON_TOKEN` | Preferences, Development, New application, scope `write:statuses`. Also tick "This is a bot account" in Profile settings |
| dev.to | `HERALD_DEVTO_API_KEY` | Settings, Extensions, DEV Community API Keys |
| Threads | `HERALD_THREADS_TOKEN`, `HERALD_THREADS_USER_ID` | See Meta below |
| Facebook Page | `HERALD_FACEBOOK_PAGE_TOKEN`, `HERALD_FACEBOOK_PAGE_ID` | See Meta below |
| Instagram | `HERALD_INSTAGRAM_TOKEN`, `HERALD_INSTAGRAM_USER_ID`, plus the five `HERALD_R2_*` secrets | See Meta and R2 below |
| LinkedIn | `HERALD_LINKEDIN_TOKEN`, `HERALD_LINKEDIN_AUTHOR` | See below |
| Newsletter (Brevo) | `HERALD_BREVO_API_KEY`, `HERALD_BREVO_LIST_ID`, `HERALD_BREVO_SENDER_EMAIL`, optional `HERALD_BREVO_SENDER_NAME` | See below |
| Hashnode | none: draft only (ADR 0014) | Its API needs a paid Pro plan since 2026-05-13. Herald drafts the article; you paste it into the editor |

Not built yet: TikTok (draft only until audited) and the metrics loop.
X stays draft-only because posting costs money (ADR 0001).

Bots are welcome on Bluesky and Mastodon only if they do not like, reply or repost unprompted.
herald never does any of those.

## Running herald (ADR 0017)

Nothing runs by itself. Start it from the repo on your laptop:

```bash
uv run herald post                           # one post on every channel that is switched on and ready
uv run herald post --channels bluesky,discord  # or only the channels you name
uv run herald doctor                         # which channels are ready, and what is missing
uv run herald digest                         # drafts to paste by hand, and the to-do list
uv run herald metrics                        # read engagement back (a day or more after posting)
uv run herald audit                          # verify the ledger's hash chain
```

`herald post` needs the Claude Code CLI installed and signed in (`claude` on your PATH); it uses
your subscription and never an API key (ADR 0016). For each channel, one after another, it
drafts a post, runs every check, and publishes it straight away with no approval step. A channel
without credentials, at its daily cap, or switched off is skipped and says why. X, Hashnode and
TikTok produce drafts instead, printed at the end, and the digest lists them again.

`--attempts N` (default 4) is how many source passages to try per channel, and `--candidates N`
(default 1) is how many good drafts to compare. A run takes a minute or two per channel.

The ledger and queue are written on this machine only. Commit them whenever you like
(`git add ledger queue digests && git commit`). Do not start two runs at once: the ledger is a
single hash chain with one writer.

## LinkedIn (your own profile, free)

1. Create an app at linkedin.com/developers (it needs a LinkedIn Page to associate with).
2. Under Products add **Share on LinkedIn** (scope `w_member_social`) and **Sign In with
   LinkedIn using OpenID Connect** (scopes `openid profile`).
3. Under Auth, generate a member access token with those three scopes (the developer portal's
   token generator is enough for your own account). **It expires after about 60 days**, so
   put a reminder in your calendar; when it lapses posts fail and `herald digest` lists them.
4. Find your author id with the token, then store `urn:li:person:<sub>` as
   `HERALD_LINKEDIN_AUTHOR`:

   `curl -H "Authorization: Bearer $TOKEN" https://api.linkedin.com/v2/userinfo`

LinkedIn text is plain: herald escapes the characters LinkedIn treats as markup. The API
version header is `202611`; LinkedIn sunsets old versions after about a year, so this needs
bumping (`LinkedInPublisher(version=...)`) once a year.

## Newsletter (Brevo, free: 300 emails a day)

1. Create a **list** of people who opted in. herald only ever sends to that list.
2. Add and verify a **sender** (the address people get mail from).
3. Make an API key (SMTP and API, API keys). `HERALD_BREVO_LIST_ID` is the list's **number**
   from its page, not its name.
4. Your Brevo account needs a postal address in its footer settings (CAN-SPAM).

Every email carries Brevo's unsubscribe and "view in browser" links. The newsletter sends a
short letter, at most one a week (ADR 0015): the subject is its first line and Brevo shows it as
the heading. The channel is `disabled` in `config/channels.toml` until you switch it to
`auto`, and the next `herald post` sends a letter (at most one a week).

To test: set `HERALD_BREVO_LIST_ID` to a list containing only your own address, switch the channel
to `auto`, run `herald post --channels newsletter`, and check the
email and its unsubscribe link in your inbox. Only then point the secret at the real list.

Neither adapter has been run against the live service yet. Send the first post to yourself:
a Brevo list containing only your address, and a LinkedIn post you delete afterwards.

## Meta: Threads, Facebook Page, Instagram (free)

Create one app at developers.facebook.com and add the products below. Your own accounts can
be app roles, so no App Review is needed while you are the only user.

- **Threads:** add the Threads API product, scope `threads_content_publish`. Generate a
  long-lived token (it lasts about 60 days and can be refreshed before it lapses; set a
  reminder). `HERALD_THREADS_USER_ID` is the numeric Threads user id from `GET /me`.
- **Facebook Page:** the API cannot post to a personal profile, so you need a Page. Get a
  Page access token with `pages_manage_posts` (a Page token derived from a long-lived user
  token does not expire). `HERALD_FACEBOOK_PAGE_ID` is the Page's numeric id.
- **Instagram:** the account must be Professional (Business or Creator). Newer Meta apps only
  have Unified Login, and an app owned by your own business will not let you be its tester, so
  skip the dashboard's Generate token button. In Business Settings, give a system user full
  control of the Instagram account and the app, generate its token (expiry Never, permissions
  `instagram_basic` and `instagram_content_publish`), then
  `GET https://graph.facebook.com/v24.0/me/assigned_instagram_accounts?fields=id,username`
  returns the Instagram user id. Store both as `INSTAGRAM_TOKEN` and `INSTAGRAM_USER_ID`. The
  adapter calls `graph.facebook.com`. Instagram posts are pictures; captions are not clickable,
  so the channel allows no links.

The Graph API version in the adapters is `v24.0` (Threads uses `v1.0`). Meta retires old
versions after about two years, so bump `base_url` in the adapters when that approaches.

## Cloudflare R2 (only needed for Instagram, and optional for TikTok)

Instagram's API makes Meta's servers download each picture from a public address, so a file on
this laptop cannot work for it. Leave Instagram disabled if you do not want R2.

1. Create a bucket (for example `herald-cards`) and enable its public `r2.dev` URL, or
   attach a custom domain. That URL is `HERALD_R2_PUBLIC_URL`.
2. Create an R2 API token with object read and write on that bucket. Its Access Key ID and
   Secret Access Key are `HERALD_R2_ACCESS_KEY_ID` and `HERALD_R2_SECRET_ACCESS_KEY`.
3. `HERALD_R2_ACCOUNT_ID` is your Cloudflare account id and `HERALD_R2_BUCKET` the bucket name.

herald deletes each Instagram picture from the bucket as soon as the post has published (or
failed). As a backstop for anything left behind, and for TikTok videos hosted there, add an
expiry rule: bucket **Settings**, **Object lifecycle rules**, **Add rule**, delete objects 7 days
after they were created.

R2's free tier covers this use. Cloudflare may ask for a payment method at sign-up; herald
never uploads enough to leave the free tier (one small JPEG per Instagram post).

All three Meta channels are `disabled` in `config/channels.toml` until their secrets exist,
and none of the three adapters has run against the live service yet. First posts should go
to a test Page and a private Instagram account.

## Measuring results and learning

Run `uv run herald metrics` a day or more after posting. It needs no new secrets: Bluesky is
read publicly, and it reuses `HERALD_MASTODON_INSTANCE` and `HERALD_THREADS_TOKEN` if you have
set them.

- `uv run herald insights` shows what the bandit has learned per book, angle and channel, and
  the weights it would draw for the next post.
- **Your call:** edit `src/herald/domain/reward_rules.py` to say what a win is. The defaults
  (like 1, repost 3, reply 4, click 5 points; 10 points is a full win) are a starting guess.
- Nothing is learned until posts are at least a day old and measured, so expect random-looking
  weights for the first couple of weeks. That is the bandit exploring, not a bug.

## TikTok and X: drafts you post yourself (ADR 0011)

Neither is automated. Every `herald post` writes one draft for each, prints it, and the digest's
"Drafts to post by hand" section lists them.

- **X** costs money per API post, so herald only drafts the text (280 characters, one link).
  Copy it from the digest into x.com if you want it.
- **TikTok** rotates API refresh tokens on every use, so herald does not call the API at all.
  Instead `herald post` renders a
  40-second audiogram (the book's cover, a waveform and the first 40 seconds of its public
  audiobook sample, 1080x1920) and uploads it to R2. The digest draft ends with
  `Video: <link>`: open it on your phone, save it, post it to TikTok and paste the caption.
  Twelve of the fifteen titles have audiobook samples; the rest are skipped, and vibey has no
  audio so it is never planned for TikTok.

TikTok needs only ffmpeg (`brew install ffmpeg`). Each video is saved in `media-cache/` on this
laptop (git-ignored) and the digest prints its path; open it, upload it to TikTok yourself and
paste the caption. R2 is optional: if its five secrets are in the Keychain the video is hosted
there and the digest shows a link you can open on your phone instead. Without ffmpeg `herald post`
skips TikTok and says so.

`herald post` reads them from the Keychain by itself.

## Course lessons

Three courses have no book (Faith & Technology, Orchestrating AI Coding Agents, Self-Publishing
with AI). herald reads their lesson text from `~/git/learn/content/sources/<course>/manuscript/`
(`HERALD_LEARN_ROOT` overrides the path). If the folder is missing the courses are skipped, with
the reason `no source text`, and the books and vibey carry on (ADR 0018).
