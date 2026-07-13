# ADR 0003: GoCardless Bank Account Data instead of direct FinTS/HBCI

Date: 2026-07-13 · Status: accepted (phase 4)

## Context

Phase 4 replaces manual CSV export with live, read-only access to bank accounts
(Revolut + Sparkasse). Two integration routes exist for German banks.

## Options considered

1. **Direct FinTS/HBCI** (e.g. `python-fints`). The German online-banking protocol:
   the app authenticates with the user's login and **online-banking PIN**.
   - The PIN must be stored in local config — one leak grants full account access,
     including payments. Unacceptable for a security-focused portfolio project.
   - PSD2 SCA forces recurring pushTAN confirmations, breaking unattended sync.
   - German banks only: Revolut would still need a separate custom integration.
   - Banks change protocol details without notice; client libraries are fragile.
2. **Screen scraping.** Strictly worse than (1) on every axis; against ToS. Rejected
   outright.
3. **GoCardless Bank Account Data** (former Nordigen) — a licensed PSD2 **AISP**
   (Account Information Service Provider, read-only by regulatory design).
   - OAuth-style consent: the user authenticates on the bank's own page; this
     application receives a read-only token and **never sees credentials**.
   - One API for ~2,500 EU banks — covers both Revolut and Sparkasse with a single
     connector.
   - Stable `transactionId` per transaction, which upgrades deduplication to the
     `external_id` path of ADR 0002.
   - Free tier sufficient for personal use; sandbox available for development.

## Decision

Option 3. Sensitive credentials never enter this system; the blast radius of a
compromise is a revocable read-only token.

## Consequences

- A third party (GoCardless) sees the transaction data — a real trade-off,
  documented in the README privacy section. For a portfolio project this is the
  right side of the trade: "I store bank PINs in a JSON file" is not.
- Consent expires (typically 90–180 days, bank-dependent) and must be renewed by
  the user; the connector has to surface expiry clearly instead of failing silently.
- CSV importers remain as the offline fallback path.
