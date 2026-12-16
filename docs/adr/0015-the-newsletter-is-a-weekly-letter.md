# ADR 0015: The newsletter is a weekly letter, not a blurb

**Status:** accepted

The newsletter channel used to take the same three-sentence post as Bluesky and send it as an
email campaign: the first line became the subject and the rest a paragraph. An email lands in an
inbox someone gave you, cannot be unsent, and a spam complaint hurts deliverability for every
later send. A blurb is the wrong thing to spend that trust on.

The newsletter now has its own shape, `PostShape.LETTER`, switched on by `letter = true` in
`config/channels.toml` the way `long_form` switches on articles (ADR 0013):

- **Structure.** Line one is the subject: plain text, at most 78 characters (Brevo cuts there),
  no headings. Three or four short paragraphs teach one idea from two consecutive passages, then a
  one-sentence close names the book and invites the reader. Between 120 and 400 words.
- **Same safety as everything else.** Quotes must appear verbatim (ADR 0003), the excerpt budget
  applies (ADR 0005), copied runs are sent back to be restated once or twice as for articles,
  and the fact-checker and the quality scorer judge the result. A letter is scored with
  `score_article`: a weak subject, a borrowed name, a fragment, hype or a near repeat of an
  earlier letter all lower it.
- **Weekly, at most.** `min_gap_days = 7` makes the slot planner leave a slot only when it is at
  least seven days from every queued post on the channel, before or after it. The daily cap stays
  at 1; the gap is the stricter rule.
- **Rotation is the "news".** herald has no way to know that something happened, and a letter
  that pretends to news is worse than none. What it can promise is that each letter is about the
  book the channel has featured least (`BookRotation`), so subscribers do not see a title twice
  until they have all had a turn. A release or price-change announcement is a human gate, written
  by hand, not generated.
- **Brevo renders the subject as a heading** and each paragraph as a paragraph, with the tracked
  link as a "Read more" button and Brevo's own unsubscribe and "view in browser" footer.
- **Projects have no letter yet.** A newsletter slot for Vibey returns "no letter shape for
  projects yet" and rotation moves on to a book.

The channel stays `disabled` until a test letter has been sent to a Brevo list containing only the
author's address. Posts still wait for approval (ADR 0008) after that.
