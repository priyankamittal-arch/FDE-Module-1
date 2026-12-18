# FNOL Triage Core Implementation

## Implemented

- Typed FNOL report, source, state, severity, transition, and result models
- Email and web normalization
- Required-field and damage-category hold precedence
- Severity boundaries and whole-word severity keyword matching
- Coverage confirmation and mandatory exclusion holds
- Adjuster routing score calculation and deterministic tiebreaking
- Reusable state-machine transitions and terminal-state protection

## Run

```sh
.venv/bin/python -m pytest -q
PYTHONPATH=src .venv/bin/python demo.py
```

## Next implementation slices

1. Add policy SOAP adapter and fuzzy-match handling.
2. Add CRM REST adapter, durable acknowledgment queue, and claim idempotency.
3. Add atomic duplicate reservations and specialist escalation queue adapters.
4. Add FastAPI or CLI ingestion endpoints for email, phone, and web reports.
5. Add integration-contract tests and outage simulations.

The current package deliberately contains only deterministic core behavior. External systems are represented by interfaces that can be implemented without changing the rules or state model.
