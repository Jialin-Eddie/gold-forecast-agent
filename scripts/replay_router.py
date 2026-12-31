"""Check the router against a signed-vote reference on a fixed synthetic grid."""
from itertools import product

from gold_agent.agents.router import synthesize
from gold_agent.config import load_config
from gold_agent.schemas import Direction, ViewpointCard


AGENTS = ("risk_sentiment", "macro_rate", "currency_flows")
# Fixed tenths from the original v0 policy. Changes require an explicit review.
WEIGHTS = {"1w": (5, 3, 2), "1m": (2, 4, 4)}
DIRECTION = {1: Direction.UP, -1: Direction.DOWN, 0: Direction.ABSTAIN}


def reference(votes, weights):
    """P(up) from signed margins in basis points, independently of router code."""
    mass = sum(w for v, w in zip(votes, weights) if v)
    if not mass:
        return None
    balance = sum(v * w for v, w in zip(votes, weights))
    if not balance:
        return 0.505  # v0 breaks equal weight ties toward UP
    margin = 1700 if min(votes) < 0 < max(votes) else 2000
    return (5000 + round(margin * balance / mass)) / 10000


def replay():
    cfg = load_config()
    for horizon, weights in WEIGHTS.items():
        for votes in product((-1, 0, 1), repeat=3):
            cards = [
                ViewpointCard(agent=name, horizon=horizon, direction=DIRECTION[v],
                              probability=0.70 if v else None,
                              invalidation_trigger="synthetic reversal")
                for name, v in zip(AGENTS, votes)
            ]
            expected = reference(votes, weights)
            try:
                result = synthesize(cards, horizon, "grid", cfg, "", 90, 100, 110,
                                    "fixture", "replay", "reversal",
                                    {c.agent: c.direction.name for c in cards})
            except ValueError as exc:
                if str(exc) != "no actionable cards":
                    raise
                observed = None
            else:
                observed = result.p_up, result.p_down
            target = None if expected is None else (expected, round(1 - expected, 4))
            yield horizon, votes, target, observed


def main():
    rows = list(replay())
    failed = 0
    for horizon in WEIGHTS:
        active = no_call = errors = 0
        for name, votes, target, observed in rows:
            if name != horizon:
                continue
            if observed != target:
                print(f"{name} {votes} expected={target} observed={observed}")
                failed += 1
            if target is None:
                no_call += observed is None
            else:
                active += 1
                errors += observed != target
        print(f"{horizon}   probability mismatches {errors}/{active}   "
              f"all-abstain rejected {no_call}/1")
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
