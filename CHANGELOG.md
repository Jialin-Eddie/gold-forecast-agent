# Changelog

All notable changes to this project are documented here. Format loosely follows [Keep a Changelog](https://keepachangelog.com/); versions are design-freeze milestones, not release cadence.

## [v0.1] — 2026-12-01 · Design freeze + observe-mode skeleton

First public snapshot. The system has been designed and hand-run three times (RUN-001/002/003, 2026-11-28 → 11-30); this commit freezes the design as reviewed code, tests, and ADRs. Nothing here trades or automates — **observe mode**.

### Added

- **Design documentation**
  - `README.md` rewritten around the six agents and their trade-offs (the "what we rejected" column), with architecture diagram, quickstart, and a real prediction example from RUN-003.
  - `docs/decisions/` — 10 ADRs: hybrid architecture (01), regime self-check (02), zero-LLM collector (03), horizon-mismatch rule (04), contrarian anchoring (05), debate protocol + anti-mushiness ban (06), immutable ledger + three-level attribution (07), three-layer memory (08), free-sources-first data policy (09), config externalization + observe mode (10).
  - `docs/data-sources.md` — live connectivity audit of every free source, CFTC mirrors, and the iFinD boundary (7 stock-class APIs probed; GLD works, GC.CMX has no permission).
  - `docs/2026-11-27-gold-agent-brainstorm.md` — original brainstorm minutes (kept for provenance).
- **Runnable skeleton (`src/gold_agent/`, installable via `pip install -e .`)**
  - `schemas.py` — pydantic contracts: researcher cards (≤3 key points, invalidation triggers **required**), merged predictions, attribution records. Bad output is rejected at the schema, not graded by vibes.
  - `config.py` + `config.yaml` — all weights, regime thresholds, shrink factors, FRED series lists, and source endpoints externalized. No tuning constants in code.
  - `data/` — FRED fetcher (curl subprocess; FRED resets connections that carry a custom User-Agent), gold price fetcher (GLD via iFinD MCP + gold-api spot), COT mirror reader (two-mirror agreement rule).
  - `tools/factor_snapshot.py` — deterministic factor math: z-scores, rolling percentiles, rolling correlations, regime classification from the gold–real-rate correlation.
  - `agents/` — Data Collector logic, three researcher base classes (macro-rate, currency-flows, risk-sentiment) with task templates, Router with **implemented** v0 synthesis math, Reviewer contract.
  - `memory/db.py` — SQLite immutable ledger (predictions frozen at write; original cards archived with every prediction).
  - `cli.py` — `gold-agent init-db / fetch / run`.
- **Tests** — 13 unit tests (factor math, router merge/shrink/discount/tie-break, schema + review-gate contracts). All passing.
- **Smoke-verified**: `init-db` and `fetch` run against live data (FRED through 2026-11-27; factor snapshot persisted).

### Deliberately not wired (honest placeholders)

- LLM researcher loops (`produce_card`) and full pipeline (`Router.run`) raise `NotImplementedError` with pointers to the governing ADR. Rationale: the reasoning-chain contracts are frozen and tested first; the LLM runtime lands behind them, not before them. ADR-10.

### Known gaps → roadmap

- LLM runtime integration behind the frozen contracts.
- Daily auto-reconcile (deterministic, scheduler-driven) — first scheduled attribution is due 2026-12-07 against RUN-003.
- WGC registration for central-bank buying / ETF flows (Currency-Flows factors currently flagged low-coverage).
- Two-mirror COT agreement check is manual; promote to collector-enforced.
- Backtest harness for the Router merge math (weights, shrink factor) before any weight tuning.

### Hand-run record (pre-code, retained in `data/predictions.db`, gitignored)

- **RUN-2026-11-28-001** — first full chain; exposed briefing-context bloat → card-first protocol (ADR-06).
- **RUN-2026-11-28-002** — debate protocol v1 with mandatory invalidation triggers; adopted.
- **RUN-2026-11-30-003** — first distribution-form forecast: 1-week P(up) 53% (P25/50/75 = 3560/3680/3860), 1-month P(up) 56% (3580/3780/4010); regime = **rate-channel broken** (60-day rolling corr gold↔real-rate −0.10 via GLD.O). Code reproduction of the merge gives 51.3% for the same cards — hand-arithmetic vs code drift is expected and documented; **the code is the reference** going forward.

## [v0.0] — 2026-11-27 · Brainstorm + free-source probe

Project inception. Agent roles, debate protocol, and memory architecture sketched in [`docs/2026-11-27-gold-agent-brainstorm.md`](docs/2026-11-27-gold-agent-brainstorm.md); free data-source connectivity audited live (`scripts/probe_free_sources.py`, `data/probe_report.json`). Gold chosen as the first instrument. Everything after this point grew from that sketch — see the v0.1 design freeze.

[Unreleased]: https://github.com/Jialin-Eddie/gold-forecast-agent/compare/v0.1...HEAD
[v0.1]: https://github.com/Jialin-Eddie/gold-forecast-agent/releases/tag/v0.1
[v0.0]: https://github.com/Jialin-Eddie/gold-forecast-agent/releases/tag/v0.0
