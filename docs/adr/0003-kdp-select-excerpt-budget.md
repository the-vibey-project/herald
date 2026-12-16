# ADR 0003: Quote at most a tenth of a book, only from its opening

**Status:** accepted

Ebooks enrolled in KDP Select stay exclusive to Amazon apart from a sample of up to 10% (KDP help
topic GD9PMU58BV24QFZ7). `ExcerptBudget` caps the characters herald may quote per book at 10% of
the manuscript, and the harvester only draws quotes from the opening tenth. Paraphrase and
questions are free. The cap applies to every book whether or not it is in Select
(`in_kdp_select` in the catalog is recorded for the operator, not used to loosen it). Whether a
paid course built on a book conflicts with Select is the author's decision and is not made by this
program.
