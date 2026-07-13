# ADR 0004: Compare two model tiers via the eval harness; use strict structured outputs

Date: 2026-07-13 · Status: accepted · Decided by: Zakhar

## Context

Phase 2 categorizes transactions with an LLM. Two choices had real alternatives:
which model to use, and how to get schema-conformant output from it.

## Options considered

### Model
1. Small tier only (e.g. gpt-5-mini): cheap and fast; likely sufficient for a
   16-category classification over short texts, but unverified on ambiguous cases.
2. Flagship tier only: better on edge cases, ~10-20x the cost — wasteful for bulk
   batches if the small model is good enough.
3. **Run both tiers through the eval harness** and publish the accuracy/cost
   comparison in the README, then pick the default based on data.

### Output format
1. **Strict structured outputs** (`json_schema` mode): the API guarantees the
   response matches our Pydantic-derived schema — like having the provider run
   the zod validation for us.
2. JSON mode + own validation: only guarantees syntactically valid JSON; our
   retry-then-flag logic becomes the primary defense instead of a safety net.

## Decision

Model option 3 + output option 1. The retry-then-flag rule (CLAUDE.md) stays as
defense in depth: structured outputs can still fail via refusals, API errors, or
out-of-range values the schema language cannot express (confidence bounds).

## Consequences

- The eval harness is a hard prerequisite for choosing a production default —
  which is the point: the choice is documented by data, not vibes.
- Cost: every eval run hits both models; runs are manual (not CI) and tracked
  per run (issue #6).
- Candidate models are configuration, not code — swapping tiers later reruns the
  same harness.
