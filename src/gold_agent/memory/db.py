# -*- coding: utf-8 -*-
"""记忆层：事实层（SQLite，不可变）+ 反思层（人工确认闸门）。

三层记忆架构（ADR-08）：
- 事实层：predictions / factor_snapshots（本模块）——落库即冻结，SQL 可统计；
- 知识层：向量库（长叙事，央行购金/去美元化叙事）——运行时未接入；
- 反思层：reflections（reviewer.py 管理）——按 regime+因子组合检索注入。
"""
from __future__ import annotations

import json
import sqlite3

DDL = """
CREATE TABLE IF NOT EXISTS factor_snapshots (
    snapshot_id   TEXT PRIMARY KEY,
    asof          TEXT NOT NULL,
    factors_json  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS predictions (
    pred_id       TEXT PRIMARY KEY,
    run_id        TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    horizon       TEXT NOT NULL,
    anchor        TEXT NOT NULL,
    spot_at_pred  REAL NOT NULL,
    p_up REAL NOT NULL, p_down REAL NOT NULL,
    p25 REAL, p50 REAL, p75 REAL,
    dominant_factor TEXT, narrative TEXT, invalidation TEXT,
    regime_tag TEXT, confidence TEXT,
    cards_json TEXT NOT NULL,
    outcome_value REAL, outcome_correct INTEGER, outcome_label TEXT,
    attribution TEXT, lesson TEXT, filled_at TEXT
);
"""


def init_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    conn.executescript(DDL)
    conn.commit()
    conn.close()


def insert_prediction(db_path: str, pred: dict) -> None:
    """预测落库即冻结：INSERT OR REPLACE 仅允许在 outcome 回填前的同一 run 内使用。"""
    cols = ["pred_id", "run_id", "created_at", "horizon", "anchor", "spot_at_pred",
            "p_up", "p_down", "p25", "p50", "p75", "dominant_factor", "narrative",
            "invalidation", "regime_tag", "confidence", "cards_json"]
    conn = sqlite3.connect(db_path)
    conn.execute(
        f"INSERT OR REPLACE INTO predictions ({','.join(cols)}) "
        f"VALUES ({','.join('?' * len(cols))})",
        tuple(pred.get(c) for c in cols))
    conn.commit()
    conn.close()


def insert_snapshot(db_path: str, snapshot_id: str, asof: str, state: dict) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute("INSERT OR REPLACE INTO factor_snapshots VALUES (?,?,?)",
                 (snapshot_id, asof, json.dumps(state, ensure_ascii=False)))
    conn.commit()
    conn.close()
