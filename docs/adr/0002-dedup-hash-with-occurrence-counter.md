# ADR 0002: Deduplication via deterministic hash with an occurrence counter

Date: 2026-07-13 · Status: accepted

## Context

Imports must be idempotent (CLAUDE.md rule 1): re-importing the same CSV export,
or a newer export that overlaps the previous one, must never duplicate rows.
Bank CSV exports (both Revolut and Sparkasse) carry **no stable unique transaction
id**, so identity has to be derived from the data itself.

## Options considered

1. **UNIQUE constraint over the raw fields** (date, amount, counterparty,
   description). Fails on legitimate duplicates: two identical coffee purchases on
   the same day are two real transactions but would collide.
2. **Random UUID per imported row.** Trivially unique, but destroys idempotency —
   every re-import would insert everything again unless paired with a separate
   matching step, which just moves the problem.
3. **Deterministic SHA-256 fingerprint + occurrence counter.** Hash of
   source + date + amount + currency + counterparty + description; when several
   rows in one import batch share a fingerprint, the n-th occurrence gets counter
   n. CSV exports list rows in stable order, so a re-import (or an extended
   export) reproduces identical hashes.

## Decision

Option 3, implemented in `core/hashing.py`, with a UNIQUE index on the hash column
so idempotency is a database guarantee, not just application logic. When a source
provides a real id (future GoCardless connector, see ADR 0003), the hash switches
to `source + external_id` and the counter is unnecessary.

## Consequences

- Correctness depends on exports listing transactions in stable order — true for
  bank statement exports, and cheap to re-verify per source.
- If a bank ever *edits* a past row (rare, but possible for pending→booked
  transitions), it appears as delete+insert, not an update. Mitigated by importing
  only settled/COMPLETED rows.
- Proven by `tests/test_hashing.py` and `tests/test_dedup.py`.
