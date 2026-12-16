# ADR 0018: Every course is a subject, and ties in the rotation rotate

**Status:** accepted

Two faults made every post sound like one book, the first in the catalog.

**Ties.** The rotation ranks subjects by posts so far divided by weight. A channel with no posts
scores every subject 0, so weights counted for nothing and the tie went to catalog order: every
new channel opened with the first book. Ties now break on how often a subject has been used on
every channel, then on a starting point that moves one place with each post made.

**Courses.** Courses were only ever a free-chapter link on a book. A course with no book behind it was never
promoted, and no lesson text was ever read.

- **A standalone course is a subject** (`Catalog.standalone_courses`): a course no book names and
  whose slug no book has. A course that a book names stays
  part of that book: its lessons are the book's text.
- **Source.** `CourseReader` reads `<root>/<course>/manuscript/*.md` from the courses repository
  (`roots.courses` in `config/sources.toml`; `HERALD_COURSES_ROOT` overrides), one chapter per
  lesson, without front matter, code, tables, lists or formulas. The private-folder policy
  (ADR 0005) applies to the root like any other.
- **Walk the lessons.** A post begins in lesson *n* and goes deeper into each lesson only once
  every lesson has been used, so a hundred essays are all drawn on. An article or letter
  (consecutive passages) stays in one lesson.
- **Quoting.** Posts may draw on every lesson, but the same cap as a book applies: never more than
  a tenth of a course is quoted word for word, and everything else is restated. herald cannot tell
  which lessons are behind a login, so the cap protects paid material. Loosen it only by
  deciding so here.
- **Wording.** Prompts, shapes and the fact-checker say "course", not "book". The link is the
  course page, tagged like any other. The course's own tagline is allowed in a post, and a name in
  it (the orchestrating course is about vibey) is not "borrowed" by the quality scorer.
