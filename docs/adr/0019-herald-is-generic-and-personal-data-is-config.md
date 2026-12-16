# ADR 0019: herald is generic; everything personal is configuration

**Status:** accepted

herald began as one author's marketing bot. It is now an open-source project anyone can point at
their own books, courses and projects, so nothing about one person may live in the code.

- **Catalog, channels and sources are config.** `config/herald.toml` (books, courses, projects),
  `config/channels.toml` and `config/sources.toml` are the only places a name, ASIN, URL or path
  appears. The shipped files are examples: one placeholder book, one placeholder course and the
  vibey project. Every channel starts `disabled`.
- **Private folders are the operator's list.** `private_folders` in `sources.toml` extends the
  built-in `personal` (ADR 0005). `SourcePolicy` takes the list; the readers take the policy.
- **The operator's name** comes from the secret `OPERATOR_NAME` (Keychain or `HERALD_OPERATOR_NAME`),
  and is used as the newsletter sender (unless `BREVO_SENDER_NAME` is set) and the Instagram card
  footer.
- **Reserved names come from the catalog.** A project's name belongs to that project: another
  subject's post may not use it (unless the subject's own description does). No list in the code.
- **Operator data stays out of the repository.** `ledger/`, `queue/` and `media-cache/` are the
  operator's; keep them in your own private repository or ignore them.
- **Tests use synthetic fixtures** (`tests/fixtures/config/`), not the shipped examples.
