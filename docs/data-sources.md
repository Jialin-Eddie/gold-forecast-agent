# Data sources — connectivity & policy audit

Audited live on **2026-11-27/30** from the dev machine (Git Bash, Windows). This document is the evidence backing [ADR-09](decisions/ADR-09-data-sourcing.md) (free sources first, paid MCP only as cross-validation / gap-filling). Status legend: ✅ working as-is · ⚠️ works with friction · ❌ blocked from this machine.

## Free sources — working today

| Source | Series used | Status | Notes |
|---|---|---|---|
| **FRED** (St. Louis Fed) | DGS10, DGS2, T10YIE, T10Y2Y, DTWEXBGS, DTWEXEMEGS, VIXCLS, **GVZCLS**, WALCL | ✅ | **Quirk:** bare `curl` succeeds; any custom `User-Agent` header gets connection-reset by the CDN. `src/gold_agent/data/fred.py` therefore shells out to curl without a UA. No API key needed for fredgraph CSV endpoints. Verified through 2026-11-27 (e.g. T10YIE 2.15, 1-year percentile ≈ 1.6%; GVZCLS 31.78). |
| **BIS** | Nominal broad US dollar index (monthly) | ✅ | Direct CSV download, no key. |
| **World Bank Pink Sheet** | Gold monthly price | ✅ | Excel download, no key. |
| **GPR Index** (policyuncertainty.com) | Geopolitical Risk index | ✅ | Monthly Excel, no key. |
| **CFTC COT** — **mirror sites** | Gold futures managed-money net positioning | ✅ | See "CFTC mirrors" below. |
| **gold-api.com** | Spot XAU/USD | ✅ | No key, simple JSON. Used as the free spot check alongside GLD via iFinD. |

## Free sources — friction

| Source | Status | Notes |
|---|---|---|
| **LBMA** | ⚠️ | Requires registration / login for historical data downloads. |
| **World Gold Council** | ⚠️ | Same — registration required for full datasets (central-bank buying, ETF flows). Public articles only. |

## Free sources — blocked from this machine (2026-11-27)

These resolve elsewhere / are gated, so the pipeline must not depend on them:

| Source | Status | Notes |
|---|---|---|
| **CFTC.gov** (direct COT files) | ❌ | Connection reset from this network. Hence mirrors, below. |
| **US Treasury** (daily yield curve) | ❌ | Blocked from this machine. FRED already carries DGS10/DGS2 — no loss. |
| **IMF** (direct) | ❌ | Blocked. Not load-bearing. |
| **Stooq** | ❌ | Blocked. Not load-bearing. |
| **SHFE** gold futures | ❌ | Endpoint restructured; old URLs dead. Re-probe before adding Chinese onshore flows. |

## CFTC mirrors (COT data via third parties)

Primary gold positioning input until direct CFTC access is restored. Cross-checked 2026-11-17, **all three agree**: managed-money net long **102,942 contracts**, ≈ **37th percentile of 3 years**.

| Mirror | Status | Notes |
|---|---|---|
| metalcharts.org | ✅ | HTML tables; scrape with parser, no key. |
| cotdata.net | ✅ | Subscription tier exists; free tables sufficient. |
| aurumgamma.cloud | ✅ | JSON-ish API, free tier. |

Rule (see ADR-03): at least **two mirrors must agree** before a COT reading enters `factor_state`; disagreement → quality flag → factor discounted in the briefing.

## Paid MCP plugins (iFinD) — boundary after live probing

Probed 2026-11-27 with the installed iFinD plugin (7 stock-class APIs available):

| Capability | Status | Notes |
|---|---|---|
| **GLD.US (GLD.N / GLD.O)** daily bars | ✅ | Working — used for the gold price series in `data/gold_price.py`. |
| **GC.CMX COMEX gold futures** | ❌ | No permission on this account. |
| **COT / futures positioning** | ❌ | Not exposed by any of the 7 APIs. Stays on mirrors. |
| **Options / implied vol (GVZ via exchange)** | ❌ | Not exposed. FRED's GVZCLS covers it. |
| **ETF flows, central-bank buying** | ❌ | Not exposed. WGC registration path remains the gap-filler. |

Positioning: iFinD/Wind are **cross-validation and gap-filling** (GLD spot check, any future permission unlocks), never the backbone — ADR-09.

## Coverage gaps worth filling (ranked by decision value)

| Missing series | Why it matters | Candidate route |
|---|---|---|
| Central-bank gold purchases (quarterly) | Core Currency-Flows factor; the 2022-regime rewrite variable | WGC registration (⚠️) |
| Global gold ETF flows (daily) | Fast-flow complement to COT; leads positioning shifts | WGC / paid data |
| COMEX futures (GC) OHLC + volume | On-exchange confirmation of spot moves | iFinD permission request |
| Onshore China premium (SHFE–LBMA spread) | East–west flow signal, matters in current regime | SHFE re-probe + paid feed |
| Options implied vol beyond GVZ (skew/term structure) | Tail-risk pricing for scenario bands | Paid; not in free set today |

## Re-verification duty

Connectivity is machine- and time-dependent. `gold-agent fetch` writes a dated `factor_snapshots` row per run, so a silently-dead source degrades into a visible data-quality flag instead of stale numbers. Re-run `scripts/probe_free_sources.py` after network changes.
