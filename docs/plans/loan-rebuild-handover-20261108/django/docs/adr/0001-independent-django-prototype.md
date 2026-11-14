# ADR 0001: independent Django web prototype

Date: 2026-11-08. Status: selected direction for this rebuild only.

Owner requests two independent prototypes developed by separate agents, fast
delivery, clean architecture/UI and durable documentation. Choose an ordinary
Django/PostgreSQL monolith with server-rendered pages. Android has no runtime API
dependency. Shared behavioral specification and fixtures support comparison.

Preserve immutable loan evidence, actual custody, explicit scope, forced RLS and
restricted runtime roles. Exclude general ledger and maintained-application reuse.
Use a deliberately narrow fictional daily-interest profile; do not assert parity
with old contracts or production compliance.

Consequences: duplicate business-rule implementation across languages is intentional;
behavioral examples identify drift. This is a prototype-level choice, not a change
to maintained Rokkad architecture. A later integration/profile change needs a new ADR.
