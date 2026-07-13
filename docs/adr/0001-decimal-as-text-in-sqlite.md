# ADR 0001: Store money as Decimal-serialized TEXT in SQLite

Date: 2026-07-13 · Status: accepted

## Context

The project rule is "money is always Decimal, never float" (CLAUDE.md). SQLite has
no native fixed-point DECIMAL type, so the storage layer is the place where that
guarantee is most easily lost.

## Options considered

1. **SQLAlchemy `Numeric` column.** Looks correct, but on SQLite it stores a REAL
   (float) under the hood — amounts like 0.10 silently pick up binary
   representation error. Rejected: violates the core rule while appearing to
   follow it, which is the worst failure mode.
2. **Integer minor units (cents).** Exact and fast. Workable, but the conversion
   logic must know each currency's exponent (JPY has 0 decimals, BHD has 3), and
   every raw SQL query has to remember to divide. More places to get it wrong.
3. **TEXT with canonical Decimal serialization** via a custom SQLAlchemy
   `TypeDecorator`. Exact, currency-agnostic, human-readable when inspecting the
   DB file; conversion lives in exactly one place (`storage/orm.py:DecimalText`).

## Decision

Option 3. The `TypeDecorator` also rejects non-Decimal values at bind time, so a
float cannot even reach the database.

## Consequences

- SQL-level arithmetic (`SUM(amount)`) is not exact on the TEXT column; aggregation
  must happen in Python on Decimal values, or via CAST with known precision.
  Acceptable at this data volume; revisit if we move to Postgres (which has a real
  NUMERIC type and would make this ADR obsolete).
- Round-trip exactness is covered by `tests/test_dedup.py::test_roundtrip_preserves_decimal_amounts`.
