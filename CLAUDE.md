# Project: bank-insights — personal finance analyzer (Revolut + Sparkasse)

## Purpose & audience
Portfolio project for fintech job applications (target: digital banks like Plata).
Every decision must survive review by a fintech engineer: security, data modeling,
and evaluation rigor matter more than feature count. This is also my vehicle for
learning Python/AI engineering — prefer teaching-quality code over clever code.

## What it does
Ingests my bank transactions (Revolut + Sparkasse), normalizes them into a unified
model, enriches them with LLM-based categorization, and serves insights (spending
by category, trends, anomalies) via API + dashboard. Also exposed as an MCP server
so an AI assistant can answer questions about my spending.

## Architecture (fixed)
Pipeline: ingestion → normalization → storage → enrichment → insights
- `connectors/` — one module per source. Phase 1: CSV importers for Revolut and
  Sparkasse exports. Phase 2: GoCardless Bank Account Data API (PSD2 aggregator).
  Do NOT implement direct FinTS/HBCI or scraping.
- `core/` — unified Transaction model (Pydantic): id, external_id, source, booking
  date, value date, amount (Decimal, never float), currency, counterparty, raw
  description, normalized description, category, hash. Money is always Decimal.
- `storage/` — SQLite via SQLAlchemy; migrations with Alembic from day one.
- `enrichment/` — LLM categorization (see below).
- `api/` — FastAPI; `mcp/` — MCP server wrapping the same service layer.

## Non-negotiable engineering rules
1. **Idempotent sync**: re-running any import must never duplicate transactions.
   Deduplicate by deterministic hash (source + external_id, fallback:
   date+amount+counterparty+description). Write tests proving this.
2. **No real data in the repo — ever.** Real exports live in `data/` which is
   gitignored. The repo ships a synthetic transaction generator and a demo dataset.
   Before any commit, check nothing personal (names, IBANs, balances) leaks into
   code, tests, or fixtures.
3. **No secrets in code.** `.env` + committed `.env.example`. CI uses GitHub
   secrets. API access is read-only, minimal scopes.
4. **Type hints everywhere**, mypy clean, ruff for lint/format, pytest for tests.
   Minimum test coverage: normalization, deduplication, categorization schema
   validation.
5. CI via GitHub Actions from the first week: lint + typecheck + tests on PR.

## LLM categorization (the showcase part)
- OpenAI API with structured outputs validated against a Pydantic schema
  (category enum + confidence + reasoning). Invalid outputs are retried once,
  then flagged for manual review — never silently accepted.
- Fixed category taxonomy (~15 categories), defined in one place.
- **Evaluation is mandatory**: a hand-labeled eval set (100+ transactions,
  synthetic/anonymized), an eval script comparing prompt/model variants, and
  accuracy results published as a table in the README. When changing a prompt,
  re-run the eval and record the diff.
- Batch processing with cost tracking (log tokens/cost per run).

## Documentation requirements
README in English: what & why (2 paragraphs), architecture diagram (mermaid),
quickstart with the demo dataset, eval results table, security/privacy section
("privacy by design" — explain rules 2-3 above), roadmap. Screenshots of the
dashboard once it exists.

## Roadmap phases (build in this order)
1. CSV import (both banks) + unified model + dedup + tests + CI
2. LLM categorization + eval harness + README with results
3. FastAPI endpoints + simple dashboard (Vue)
4. GoCardless API connector (sandbox first)
5. MCP server (tools: search_transactions, spending_summary, category_breakdown)

## Workflow rules (binding for AI agents working in this repo)
1. **No direct commits to main.** Every change goes through a feature branch
   (`feat/...`, `fix/...`, `docs/...`) and a PR with a What/Why/How-tested
   description. Merge only with green CI.
2. **Conventional commits**: `feat:`, `fix:`, `test:`, `docs:`, `ci:`, `refactor:`.
   One commit = one logical change.
3. **ADRs for architectural decisions.** Any decision with real alternatives
   (library choice, data model, protocol, storage format) gets a short record in
   `docs/adr/NNNN-title.md`: context → options considered → decision → consequences.
4. **Issues & milestones.** Each roadmap phase is a milestone broken into issues;
   PRs reference them (`Closes #N`). Tag a release (`v0.x.0`) when a phase completes.
5. Keep infrastructure proportional to the project — no tooling for its own sake.
6. **Process audit — check ME.** At the start of every session in this repo (and
   before starting any new phase), the AI must verify and call out violations:
   - `git log origin/main --first-parent --oneline -15` — any commits that
     landed on main without a PR (except the initial bootstrap commits)?
   - `git tag` vs the roadmap — is there a completed phase without a `v0.x.0`
     tag and GitHub release? If yes, remind me to cut it.
   - Any merged PR without a linked issue, or stale open PRs/branches?
   Report findings in one short paragraph; nag me until fixed. Being checked is
   the point — do not politely skip this.

## Learning mode (how the AI must work with me — this overrides "just do it")
I am using this project to learn. Speed is NOT the goal; my understanding is.
1. **Decisions are mine.** Before implementing anything with meaningful
   alternatives, present 2-3 options with honest trade-offs (in chat, briefly)
   and WAIT for my choice. Never silently pick the architecture for me.
   The ADR gets written after I've decided, recording MY decision.
2. **Teach-back before merge.** When a PR is ready, ask me 2-3 concrete questions
   about the change ("why does the hash need an occurrence counter?",
   "what breaks if this were a float?"). If I can't answer, explain and re-ask
   later — don't merge past my confusion.
3. **I write some of the code.** For each phase, propose one well-scoped module
   or test file that I implement myself; you review it like a senior reviewing
   a junior's PR — point at problems, don't rewrite.
4. Python idioms: keep explaining briefly with JS/TS comparisons (see Style below).

## Style for explanations
I'm a frontend developer (Vue/TS) learning Python and AI engineering. When you
introduce a Python idiom, pattern, or library choice, explain it briefly —
one or two sentences, comparing to JS/TS equivalents where it helps.

## Dev commands
- Setup: `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`
- Tests: `.venv/bin/pytest`
- Lint: `.venv/bin/ruff check . && .venv/bin/ruff format --check .`
- Types: `.venv/bin/mypy bank_insights tests`
- Demo data: `.venv/bin/python scripts/generate_demo_data.py`
- Import demo data: `.venv/bin/python -m bank_insights.cli import-csv --source revolut demo_data/revolut_demo.csv`
