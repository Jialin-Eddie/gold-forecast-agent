# Gold Forecast Agent (黄金多尺度预测 Agent)

A multi-horizon gold price forecasting agent: tomorrow / 1-week / 1-month / 6-month / 1-year directions with **probability distributions + scenarios**, built around one core requirement — **reviewable, iterable reasoning chains**, not one-shot prompt engineering.

> 设计文档为中文（见 `docs/`），代码与注释将逐步双语化。
> Design docs are in Chinese (`docs/`); code and comments are being bilingualized.

## Architecture (v0 — skeleton verified by manual end-to-end runs)

```
Data Collection Agent (zero-LLM, deterministic)
  → Macro-Rate Researcher | Currency-Flows Researcher | Risk-Sentiment Researcher
  → Structured viewpoint cards + rebuttal debate
  → Router (chief synthesizer, dynamic weights, observe-mode gate)
  → predictions DB (immutable, original cards archived)
  ← Reviewer Agent (daily reconciliation / weekly attribution / monthly regime re-weigh)
```

Key design decisions (see `docs/2026-11-27-gold-agent-brainstorm.md`):

- **Hybrid LLM + deterministic**: LLMs fuse information and reason about scenarios; all numbers come from deterministic code. Backtests/factor math are tools the LLM can only parameterize.
- **Regime-aware**: the gold–real-rate correlation itself is a regime detector. When it breaks (−0.10 as of 2026-11-30), price is flow-driven (central-bank buying), and the rate researcher must self-downweight.
- **Debate protocol**: 3 researchers, structured cards (≤3 arguments, invalidation triggers mandatory), 1 rebuttal round, synthesis with anti-mushiness rules (no 50/50 cop-outs).
- **Immutable prediction ledger**: every run stores original cards + rebuttals; three-level attribution (researcher / router / system) powers a reflection memory with human-confirmed writes.
- **Data sourcing**: free authoritative sources first (FRED — note the no-User-Agent quirk, BIS, World Bank Pink Sheet, GPR, CFTC mirrors, WGC), Kimi/iFinD MCP plugins for cross-validation and gap-filling (GLD daily via iFinD works; COMEX `GC.CMX` and futures positioning are not covered by the plugin).

## Repo layout

```
docs/      design docs & meeting notes (Chinese), tagged milestones v0.0 / agent-layer-v1.x
scripts/   data-source probes (free sources verified 2026-11-27), DB init, factor state
reports/   manual end-to-end runs RUN-001/002/003 (2026-11-30), incl. full reasoning chains
data/      factor snapshots & predictions.db (gitignored; reproducible via scripts)
```

## Status

v0.0 — design frozen for the agent layer; three manual runs completed with all data gaps closed (gold daily via iFinD GLD, CFTC via mirrors, gold IV via FRED GVZ). Not investment advice. Observe mode only: no automation, no live trading.

## License

MIT — see [LICENSE](LICENSE).
