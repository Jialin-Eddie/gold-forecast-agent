# -*- coding: utf-8 -*-
"""CLI 入口：gold-agent <command>。

Quickstart:
    pip install -e .
    gold-agent fetch            # 拉今日因子 + 金价，生成因子状态表并落库
    gold-agent init-db          # 初始化预测账本
    gold-agent run              # 全链路（LLM 运行时接入前提示占位）

采集层与因子表今天就能跑（通道均已实测）；LLM 推理环为契约占位。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os

from .config import load_config
from .data import fred as fred_mod
from .data.gold_price import fetch_spot
from .memory import db as db_mod
from .tools.factor_snapshot import build_factor_state

DEFAULT_DB = os.path.join(os.getcwd(), "data", "predictions.db")


def cmd_fetch(args) -> None:
    cfg = load_config()
    print("[fetch] FRED series ...")
    series = fred_mod.fetch_many(cfg.fred_series)
    ok = [k for k, v in series.items() if not v.attrs.get("error")]
    fail = [k for k, v in series.items() if v.attrs.get("error")]
    state = build_factor_state(series)
    try:
        spot = fetch_spot()
        state["spot_gold"] = {"value": spot["price"], "asof": spot["updatedAt"]}
        print(f"[fetch] spot gold: {spot['price']} ({spot['updatedAt']})")
    except Exception as e:  # noqa: BLE001
        state["spot_gold"] = {"error": str(e)}
        print(f"[fetch] spot gold FAILED: {e}")
    captured = dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")
    snap_id = f"SNAP-{captured}"
    os.makedirs(os.path.dirname(args.db), exist_ok=True)
    db_mod.init_db(args.db)
    db_mod.insert_snapshot(args.db, snap_id, captured, state)
    print(f"[fetch] factor_state ok={ok} fail={fail} -> snapshot {snap_id}")
    print(json.dumps(state, ensure_ascii=False, indent=1)[:2000])


def cmd_init_db(args) -> None:
    os.makedirs(os.path.dirname(args.db), exist_ok=True)
    db_mod.init_db(args.db)
    print(f"[init-db] {args.db} ready (predictions / factor_snapshots / reflections)")


def cmd_run(args) -> None:
    from .agents.router import Router
    Router(load_config()).run()  # 运行时接入前抛 NotImplementedError（含说明）


def main() -> None:
    p = argparse.ArgumentParser(prog="gold-agent", description="Gold Forecast Agent v0")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, help_text in (("fetch", "pull factors + spot, build factor_state, save snapshot"),
                            ("init-db", "initialize immutable prediction ledger"),
                            ("run", "full pipeline (requires LLM runtime)")):
        sp = sub.add_parser(name, help=help_text)
        sp.add_argument("--db", default=DEFAULT_DB, help="SQLite path (default ./data/predictions.db)")
    args = p.parse_args()
    {"fetch": cmd_fetch, "init-db": cmd_init_db, "run": cmd_run}[args.cmd](args)


if __name__ == "__main__":
    main()
