"""Triage only. A receipt is never an independent benchmark."""
import json
import math
import re
import sys


def need(condition, message):
    if not condition:
        raise ValueError(message)


def review(r):
    need(r["horizon"] in ("1w", "1m"), "unsupported horizon")
    if r["status"] in ("BLOCKED", "FAILED"):
        need(r["blocker"] and r["resume"], "missing recovery instructions")
        return "HOLD " + r["resume"]
    need(r["status"] == "COMPLETE", "unknown status")
    for k in ("generation", "parent", "window_utc", "command", "counterexample",
              "one_change", "falsifier", "distribution_metrics_by_arm"):
        need(r[k], k)
    for k in ("baseline_sha", "candidate_sha", "manifest_sha256", "protocol_sha256",
              "model_config_hash", "evidence_hash"):
        need(re.fullmatch("[0-9a-f]{%d}" % (40 if k.endswith("_sha") else 64), r[k]), k)
    for k in ("time_safe", "ledger_frozen", "budget_ok", "independent_rerun"):
        need(r["checks"][k] is True, k)
    for k in ("tokens", "cost_cny", "seconds", "attempts"):
        x = r["usage"][k]
        need(math.isfinite(x) and x >= 0, k)
    for k in ("researcher", "router", "system"):
        need(isinstance(r["failures_by_layer"][k], list), k)
    c = r["counts"]
    need(all(type(n) is int and n >= 0 for n in c.values()), "invalid counts")
    need(c["scheduled"] == sum(c[k] for k in ("pending", "missing", "paired", "excluded")),
         "unreconciled counts")
    need(0 < c["minimum"] and c["nonoverlap"] <= c["paired"], "sample plan")
    if c["nonoverlap"] < c["minimum"]:
        return "HOLD insufficient observations"
    a = r["arms"]
    for name in ("half", "single", "equal", "pre_router", "post_router"):
        for key in ("brier", "log_loss", "abstention"):
            x = a[name][key]
            need(math.isfinite(x) and 0 <= x and (key == "log_loss" or x <= 1), key)
    need(a["half"]["brier"] == .25, "check constant baseline")
    p, e = a["post_router"], a["equal"]
    lo, hi = r["delta_brier_ci95"]
    worst = r["worst_regime_delta"]
    need(all(map(math.isfinite, (lo, hi, worst))) and lo <= hi, "invalid interval")
    need(r["split"] in ("development", "selection", "validation", "locked"), "split")
    if r["split"] == "locked":
        return "SEAL independent review only"
    if (p["brier"] - e["brier"] > -.005 + 1e-12 or hi >= 0 or worst > 0
            or any(p["brier"] > a[k]["brier"] for k in ("half", "single", "pre_router"))
            or any(p[k] > e[k] for k in ("log_loss", "abstention"))):
        return "HOLD investigate on development data only"
    return "REVIEW independent confirmation required"


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf8") as f:
        print(review(json.load(f)))
