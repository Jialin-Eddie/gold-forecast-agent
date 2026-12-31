# Gold Forecast Agent

**Can a forecasting system preserve a bearish view all the way to settlement?** This prototype separates researcher judgments from the arithmetic that combines them. It supports one-week and one-month cards. The language-model debate and automatic settlement remain unconnected.

## A failure that passed the original tests

Give the router one card with a **70% probability of a decline**. The original code put the larger probability first, recording a 70% chance of a rise. Both fields still summed to one. The fix keeps each probability attached to its event.

| Synthetic check | [Original code](https://github.com/Jialin-Eddie/gold-forecast-agent/tree/c28ad2efde685d46e3a40426ac47eb72b42ad006) | Current code |
| --- | ---: | ---: |
| Weekly probability mismatches | 12 / 26 | **0 / 26** |
| Monthly probability mismatches | 12 / 26 | **0 / 26** |
| All researchers abstain, correctly rejected | 2 / 2 | 2 / 2 |

These are implementation checks. They measure neither predictive accuracy nor investment returns. [Inspect the replay](scripts/replay_router.py) · [Check write protection](tests/test_forecast_integrity.py) · [Read the evaluation protocol (中文)](docs/experiments/G26.md)

## Reproduce the result

From the repository root, use Python 3.10+ with the [project dependencies](pyproject.toml). Once installed, the replay and tests run offline without accounts, quotes or model calls.

```bash
python -m pip install -e ".[dev]"
python scripts/replay_router.py
python -m pytest -q
```

To compare versions, run the **same** replay against the original source in a temporary checkout. In a full Git clone on Bash, the old run prints each mismatch and returns exit code 1. The current run returns 0.

```bash
baseline=$(mktemp -d)
git archive c28ad2efde685d46e3a40426ac47eb72b42ad006 src | tar -x -C "$baseline"
PYTHONPATH="$baseline/src" python scripts/replay_router.py
PYTHONPATH=src python scripts/replay_router.py
```

### How the reference works

Each of three researchers supplies an up card at 70%, a down card at 70% or an abstention. The replay enumerates all 27 combinations per horizon. It sets aside the one all-abstain case in each horizon and checks **both** event probabilities on the other 26.

| Researcher | One week | One month |
| --- | ---: | ---: |
| Risk sentiment | 50% | 20% |
| Macro rates | 30% | 40% |
| Currency flows | 20% | 40% |

The reference independently computes the difference between bullish and bearish weights divided by total active weight. Multiply that balance by 20 percentage points, or 17 if the views conflict, then add 50%. An exact tie breaks toward 50.5% up under the current policy. The grid fixes confidence and omits regime discounts to isolate the event-label error. It does not establish that the weights or tie rule are optimal.

## Research architecture

| Stage | What runs today | Audit boundary |
| --- | --- | --- |
| [Factors](src/gold_agent/tools/factor_snapshot.py) | The [CLI](src/gold_agent/cli.py) can fetch factors and spot gold and store a timestamped snapshot. | Capture time alone cannot establish when each input first became available. |
| [Researcher cards](src/gold_agent/schemas.py) | A typed card carries the horizon, direction, confidence, up to three arguments and an invalidation trigger. | Callers supply cards and scenario quantiles. Six-month and one-year labels have no router weights. |
| [Router](src/gold_agent/agents/router.py) | Convert to a common up event, discount low confidence and regime mismatch, then shrink disagreement toward 50%. | [Configured weights](src/gold_agent/config.yaml) are frozen for the replay. Duplicate researchers and mixed horizons are rejected. |
| [Ledger](src/gold_agent/memory/db.py) | Store original cards alongside a prediction. Duplicate prediction or snapshot IDs raise an integrity error. | [Manual seeding](scripts/init_db.py) skips existing IDs. Direct SQL can still modify the database. |
| [Review](src/gold_agent/agents/reviewer.py) | Proposed lessons need scene tags and confirmation before the write method accepts them. | The caller supplies confirmation. Maturity checks and independent outcome scoring remain open work. |

**Migration note.** Existing date-only snapshot keys stay readable in SQLite. New fetches use `SNAP-` followed by the full UTC timestamp with microseconds. Store the full snapshot ID printed by the CLI instead of deriving it from a date. Give each forecast revision a fresh ID. Historical forecasts have not been rewritten.

## Next experiment

Does debate improve the Brier score over an equal-weight pool on the same settled dates? The [research plan](docs/experiments/G26.md) specifies baselines, overlap checks, abstention reporting and a separate settlement step. The [sample receipt](docs/experiments/receipt.json) records the pending data requirement. The [manual reports](reports/) document earlier judgments and cannot establish calibration.

[Design decisions](docs/decisions/) · [Data source notes](docs/data-sources.md) · [Regression tests](tests/test_observe.py) · [MIT license](LICENSE)
