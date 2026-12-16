# ADR 0002: Onion layers, interfaces beside classes

**Status:** accepted (follows vibey ADR-0016, ADR-0017, ADR-0023)

`herald.domain` is pure (no I/O, clock, randomness, network; times arrive as integers and
the random source is injected). `herald.application` holds use cases and the ports they
need (`application/interfaces/*_interface.py`). `herald.infrastructure` holds adapters;
`herald.cli` is the only place adapters are built. `import-linter` enforces the direction.
Every class has an interface beside it; module-level functions need a written reason.
Code that exists in the vibey family (`vibey_bootstrap`: audit chain, retry, rate limit,
HTTP, email, path safety) is used instead of a third-party or hand-rolled equivalent.
CI requires 100% branch coverage per layer.
