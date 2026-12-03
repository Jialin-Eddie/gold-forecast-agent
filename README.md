# Gold Forecast Agent

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)
[![Tests](https://img.shields.io/badge/tests-13%20passed-green.svg)](#development)
[![Status](https://img.shields.io/badge/status-v0.1%20observe--mode-orange.svg)](#roadmap)

**Multi-horizon gold forecasting agent** — predicts gold at 1-week / 1-month / 6-month / 1-year horizons as **probability distributions + scenarios**, not point calls. Built around one non-negotiable: **reviewable, iterable reasoning chains** — every prediction is argued by debating specialists, archived with original cards, reconciled against outcomes, and fed back as weighted lessons. Not one-shot prompt engineering.

> ⚠️ Research project in observe mode. Nothing here is investment advice; no automation, no live trading. Predictions are logged to an immutable ledger and reviewed before any lesson enters memory (human confirmation gate).

## 设计卡片 Design Card (中文速览)

> 一页看懂系统：它是什么 → 为什么 → 怎么工作 → 关键取舍。详细论证见下方 ADR 索引。

**它是什么**：对黄金 1 周 / 1 月 / 半年 / 1 年 四个周期输出**概率分布**（方向概率 + P25/P50/P75 情景带）的多智能体系统。不输出点位。

**为什么**：黄金的定价规律在 2022 年后失效——实际利率与金价 50 年的稳定关系被打破。静态规则会在新环境下系统性同向出错。所以系统最想要的能力是：**发现自己的规律何时失效，并自我降权**。

**怎么工作**（流水线 8 步）：

1. **采集员**：纯代码抓数据，LLM 不许碰数据链路
2. **因子快照**：z-score / 滚动分位 / 滚动相关 / regime 读数，落库留痕
3. **三个研究员**（宏观利率｜货币流向｜风险情绪）：同一份简报，三个视角，各自出观点卡
4. **Router**：确定性数学合并三张卡（加权 / 分歧收缩 / 折扣），输出一个概率分布
5. **账本**：预测 + 原始观点卡写入即冻结，永远可回放"当时知道什么"
6. **审计员**：对账 → 三级归因（研究员 / Router / 系统）→ 教训**人工确认后**才进记忆
7. **记忆**：带场景标签（regime / 周期 / 分歧度）的 lesson 回流到下一次简报

**三个最不像常规多 agent 系统的设计**：

- **辩论不自由**：观点必须压成卡片（≤3 条论点 + 失效触发器必填），辩论记录只存档、不回读——卡片就是会议要点。
- **不许和稀泥**：有分歧禁止 50/50 中性，Router 必须选边、给概率、写拒收理由。
- **会自我怀疑**：利率框架失效时，利率研究员自动降权并在卡上声明，不靠别人纠正。

**现状**：骨架可运行，13 测试通过，采集/因子/合成数学已跑通真实数据；LLM 研究员循环刻意未接入——契约先冻结，再接脑子（observe mode）。

## Why this design

Gold pricing in the 2020s broke its classic model. The correlation between real rates and gold — the single most reliable relationship in the market for 50 years — failed repeatedly after 2022 as central-bank buying rewrote the pricing mechanism. An agent that just feeds "real rates up → gold down" into an LLM is not just wrong; it is *systematically* wrong, in the same direction, forever. Every design decision below exists because of a specific, named failure mode.

### The six agents and their trade-offs

| Agent | Job | Core trade-off (what we rejected) |
|---|---|---|
| **Data Collector** | Pull, validate, store. Zero LLM. | **Refused** to let LLMs touch the data path. Collection errors can't be attributed to "judgment" — they silently poison everything downstream. Reliability over flexibility. |
| **Macro-Rate Researcher** | The real-rate → gold transmission chain | **Mandatory decomposition** (Δreal rate = Δnominal − Δbreakeven). Rejected "throw factors at the LLM, let it call direction" — because nominal rates rising *while inflation expectations rise faster* is bullish for gold, and no-decomposition systematically misreads exactly the 2022-style regime shifts this system exists to catch. |
| **Currency-Flows Researcher** | Who's buying, where's the money | **Horizon-mismatch hard rule**: slow variables (quarterly central-bank buying) may not solely support short-horizon views. Rejected the eternal-bull narrative ("central banks always buy") as a justification for tomorrow's move — the most expensive hidden laziness in gold research. |
| **Risk-Sentiment Researcher** | Positioning & fear; leads the 1-week horizon | **Contrarian anchoring**: direction probabilities must be anchored to deterministic percentile rules (CFTC). When the anchor is missing, bare contrarian calls are *forbidden*. Rejected free-floating contrarianism — without an anchor, "always calling the reversal" is a mood, not an edge. |
| **Router** | Chief synthesizer; sole external voice | **Anti-mushiness ban**: on disagreement, a 50/50 non-call is forbidden — must pick a side, give a probability, and record per-researcher adoption/rejection reasons. LLMs under disagreement pressure default to "neutral with caveats," which is unreviewable garbage. |
| **Reviewer** | Auditor + coach; sole writer to reflection memory | **Three-level attribution** (researcher / router / system) instead of "was the prediction right." "All three researchers right but the synthesis wrong" and "one researcher misled the room" are different bugs with different fixes. Lessons without scene tags are refused entry. |

Supporting decisions, each with an ADR in [`docs/decisions/`](docs/decisions/):

- **ADR-01 · Hybrid architecture** — LLMs fuse and narrate; deterministic code computes every number. Rejected "LLM does everything" (recursive temporal tasks: pure-thinking LLMs score <10%, per FINDEEPFORECAST, EMNLP 2026).
- **ADR-02 · Regime self-check** — the gold–real-rate rolling correlation is itself a factor. At −0.10 (2026-11-30), rate research must self-downweight and say so on the card.
- **ADR-06 · Structured debate** — cards (≤3 arguments, invalidation triggers mandatory) are the only synthesis input; transcripts are audit material, never re-read into the reasoning chain. Points aren't summarized out of meetings; the card *is* the summary.
- **ADR-07 · Immutable ledger + gated reflections** — predictions freeze at write; attribution proposals are confirmed by a human before entering the lesson memory that gets injected into future briefings.
- **ADR-09 · Free sources first** — FRED (with its no-User-Agent quirk), BIS, World Bank Pink Sheet, GPR, CFTC mirrors, WGC; paid MCP plugins (iFinD/Wind) are cross-validation and gap-filling, not the backbone.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Data Collector (zero-LLM, deterministic)                    │
│  FRED · GLD via iFinD MCP · CFTC mirrors · gold-api · WGC   │
│       → factor_state (readings/z-score/percentile/asof)     │
│       → factor_snapshots (immutable) + data-quality report  │
└──────────────┬──────────────────────────────────────────────┘
               │ briefing (cut per factor, quality-discounted)
   ┌───────────┼───────────────┐
   ▼           ▼               ▼
Macro-Rate  Currency-Flows  Risk-Sentiment        ← cards + rebuttal
   └───────────┴───────┬───────┴──────────────────┘
                       ▼
              Router (dynamic weights, regime-match
              adjustment, divergence shrink v0)
                       ▼
        predictions (immutable, original cards archived)
                       ▲
              Reviewer — daily reconcile (deterministic),
              weekly 3-level attribution, monthly regime
              re-weigh · reflections (human-confirmed only)
```

## Quickstart

```bash
git clone https://github.com/Jialin-Eddie/gold-forecast-agent.git
cd gold-forecast-agent
pip install -e .            # exposes the `gold-agent` CLI

gold-agent init-db          # immutable prediction ledger (SQLite)
gold-agent fetch            # pulls FRED factors + spot gold, builds
                            # factor_state, saves a dated snapshot
gold-agent run              # full pipeline — requires LLM runtime
                            # (not wired yet; raises with explanation)
```

`fetch` works today — every data channel in it was connectivity-verified on 2026-11-27/30 ([`docs/data-sources.md`](docs/data-sources.md), [`scripts/probe_free_sources.py`](scripts/probe_free_sources.py)). The synthesis math (`router.synthesize`) is implemented and unit-tested; the LLM-facing loops (`Researcher.produce_card`, `Router.run`) are contract-first placeholders that raise with pointers to the ADRs — the skeleton is honest about what is and isn't wired.

## What a prediction looks like

From RUN-2026-11-30-003 (full chain in [`reports/`](reports/)):

| Horizon | Call | P25 / P50 / P75 | Regime | Invalidation triggers |
|---|---|---|---|---|
| 1 week | UP 53% | 3,560 / 3,680 / 3,860 | Rate-broken (corr −0.10) | GVZ >40 & close <3,450 → flip short · Dec-9 non-hawkish + USD <122 → target 3,750 |
| 1 month | UP 56% | 3,580 / 3,780 / 4,010 | Rate-broken | Dec-9 dots imply consecutive hikes → neutral · USD >125 → P50 to 3,650 |

Every run stores the three original viewpoint cards plus rebuttal summaries — the audit trail that makes "the router mis-weighted" distinguishable from "the researcher misjudged."

## Project layout

```
src/gold_agent/
├── agents/        # 4 researchers + router + reviewer (task templates final;
│                  #  produce_card/run raise until LLM runtime lands)
├── tools/         # factor_snapshot (z-score/percentile/rolling-corr/regime)
├── data/          # fred.py (no-UA quirk) · gold_price.py (iFinD GLD.O + spot)
│                  #  cot_mirror.py (CFTC via mirrors, availability-date tracked)
├── memory/        # db.py — immutable predictions/factor_snapshots DDL
├── schemas.py     # viewpoint card & merged prediction contracts (pydantic)
├── config.py + config.yaml   # all weights/thresholds externalized (reviewable)
└── cli.py         # gold-agent init-db / fetch / run
tests/             # 13 unit tests: factor math, merge/shrink, contract gates
docs/
├── decisions/     # ADR-01..10 — background/options/decision/consequences
├── data-sources.md# free-source verification results & quirks
└── 2026-11-27-gold-agent-brainstorm.md   # original design session (ZH)
reports/           # RUN-001/002/003 full reasoning chains (ZH)
scripts/           # source probes + ledger init used in the manual runs
```

## Development

```bash
pip install -e ".[dev]"
pytest          # 13 tests: pure-function, no network, no LLM
```

## Roadmap

- [x] v0.0 — agent-layer design frozen; free data sources verified; three manual end-to-end runs; immutable ledger; synthesis math + tests
- [ ] v0.1 — LLM runtime (Kimi k2 reasoning, DeepSeek-flash news batching), `Router.run` live, daily cron `fetch` + snapshot
- [ ] v0.2 — news/event pipeline (DeepSeek batch scoring), `verify_number` tool
- [ ] v0.3 — daily reconciliation automation + weekly attribution workflow UI (human confirm gate)
- [ ] v1.0 — exit observe mode after calibration targets (direction accuracy + Brier score) hold for 4–6 weeks

## References

- TradingAgents — multi-agent trading framework (Xiao et al., arXiv:2412.20138)
- FinMem — layered memory trading agent (arXiv:2311.13743); FinAgent (arXiv:2402.18485)
- Stock-R1 — consistency-grounded RL for verifiable financial reasoning (arXiv:2605.21975)
- FINDEEPFORECAST — Deep-Research-agent forecasting benchmark (EMNLP 2026)
- DeepSeek SuperAgent prototype — Router+Worker architecture (deepseek-ai/dsh-superagent-prototype)

## License

[MIT](LICENSE). Not investment advice.
