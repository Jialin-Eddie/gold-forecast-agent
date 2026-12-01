# -*- coding: utf-8 -*-
"""复盘员：审计 + 教练（ADR-07/08）。

- 每日对账：到期预测 vs 实际，**零 LLM 确定性代码**；
- 每周归因：三级分解（研究员层 / Router 层 / 系统层），归因标签枚举见
  docs/decisions/ADR-07；教训必须带适用场景标签，否则禁止入库；
- write_reflection 带人工确认闸门：现阶段全部人工确认后才写入反思层。

归因提议与确认分离：归因由未参与当日预测的复盘员提议、人确认——
防止生成预测的模型自己给自己打分。
"""
from __future__ import annotations

import json
import sqlite3
import datetime as dt

ATTRIBUTION_TAGS = [
    "判断错", "信息缺失", "regime突变", "黑天鹅",
    "权重错配", "尺度错配", "contrarian否决错误",
]

_DDL = """
CREATE TABLE IF NOT EXISTS reflections (
    reflection_id TEXT PRIMARY KEY,
    created_at    TEXT NOT NULL,
    attribution   TEXT NOT NULL,
    lesson        TEXT NOT NULL,
    scene_tags    TEXT NOT NULL,
    source_pred   TEXT,
    verified_count INTEGER DEFAULT 0,
    hit_record    TEXT DEFAULT '[]',
    status        TEXT DEFAULT 'pending_human_confirm'
);
"""


class Reviewer:
    """反思层唯一写入者。"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        conn = sqlite3.connect(db_path)
        conn.executescript(_DDL)
        conn.commit()
        conn.close()

    def due_predictions(self, on_date: str | None = None) -> list[dict]:
        """扫描到期未回填的预测（每日对账的输入）。"""
        on = on_date or dt.date.today().isoformat()
        conn = sqlite3.connect(self.db_path)
        rows = conn.execute(
            "SELECT pred_id, horizon, p25, p50, p75 FROM predictions "
            "WHERE filled_at IS NULL AND created_at <= ?", (on,)
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def propose_reflection(self, attribution: str, lesson: str,
                           scene_tags: list[str], source_pred: str) -> dict:
        """提议一条反思（人工确认前 status=pending_human_confirm）。

        校验：归因标签必须在枚举内；无场景标签的万能教训拒绝入库。
        """
        if attribution not in ATTRIBUTION_TAGS:
            raise ValueError(f"attribution must be one of {ATTRIBUTION_TAGS}")
        if not scene_tags:
            raise ValueError("lesson without scene tags is forbidden (ADR-07)")
        return {"attribution": attribution, "lesson": lesson,
                "scene_tags": scene_tags, "source_pred": source_pred,
                "status": "pending_human_confirm"}

    def write_reflection(self, proposal: dict) -> str:
        """人工确认后写入。未经 confirm_reflection 的提案不得调用。"""
        if proposal.get("status") != "human_confirmed":
            raise PermissionError("reflection must be human-confirmed first (ADR-07)")
        rid = f"REF-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}"
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "INSERT INTO reflections VALUES (?,?,?,?,?,?,0,'[]','active')",
            (rid, dt.datetime.now().isoformat(), proposal["attribution"],
             proposal["lesson"], json.dumps(proposal["scene_tags"], ensure_ascii=False),
             proposal["source_pred"]))
        conn.commit()
        conn.close()
        return rid

    @staticmethod
    def confirm_reflection(proposal: dict) -> dict:
        proposal = dict(proposal)
        proposal["status"] = "human_confirmed"
        return proposal
