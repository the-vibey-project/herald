# ADR 0005: Generated posts are grounded or dropped

**Status:** accepted (follows engineering-influence ADR 0013)

The local model may rephrase and frame text taken from the sources, never invent claims.
Every quotation in a generated post must be found verbatim in the manuscript, and every
scripture quotation is checked against a bundled translation. A post that fails is dropped
and logged, not repaired. Posts are deduplicated by content hash and each source atom has a
cooldown before it can be reused.
