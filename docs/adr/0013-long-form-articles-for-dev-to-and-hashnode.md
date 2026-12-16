# ADR 0013: dev.to and Hashnode get articles, never blurbs

**Status:** accepted

Both sites publish articles. Herald's shapes were all micro-posts, so a naive dev.to channel
would have published a three-sentence "article" and a book link: the promotional thin content
dev.to's guidelines discourage, from the one account that cannot be replaced.

A channel with `long_form = true` in `config/channels.toml` therefore gets only
`PostShape.ARTICLE`:

- Written from **three consecutive passages** of the book's opening tenth (ADR 0003), not one.
- **Structure the code checks** (`PostShape.met`): the book is named, at least 300 words, and at
  least two `## ` headings. A draft that misses any of it is dropped as "not a article post".
- **Every existing safety check still runs**: quotes must be verbatim, runs copied without
  quotation marks are refused, the fact-checker reads the draft against the passages, and the
  excerpt budget counts every quoted character.
- **Copied runs get one chance.** An article this long nearly always lifts a run. Rather than
  throw away minutes of local model time, the runs are sent back to be restated, at most twice
  (`GeneratePost.REWORDS`), and the result faces every check again. Nothing is "fixed" by code:
  a draft is either clean or dropped. Blurbs are not reworded.
- **Scored for prose, not for punch** (`QualityScorer.score_article`): names the book, a title
  that is not a weak opener, no fragments, no hype, no borrowed product name, no near repeat. The
  micro-post rules (sentence count, call to action) do not apply.
- **The closing sentence promises nothing** about what the book contains or will do for the
  reader. The fact-checker rejects those, and a real run showed the model writing them.
- **Projects have no article shape yet.** A long-form channel reports a gap for them instead of
  a blurb. Vibey articles from its README are the obvious next step.

The article's last line is the tracked link, and `canonical_url` (dev.to) or
`originalArticleURL` (Hashnode) points at it so the books page, not the copy, gets the credit.
