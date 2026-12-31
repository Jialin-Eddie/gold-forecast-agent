# -*- coding: utf-8 -*-
"""初始化 predictions.db（最小可用 schema，第 0 次手工演练落库）。
表结构是接口定义文档的先行实现，后续以 docs/api-contract-draft.md 为准演进。
"""
import json
import sqlite3
import os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(BASE, "data", "predictions.db")

DDL = """
CREATE TABLE IF NOT EXISTS factor_snapshots (
    snapshot_id   TEXT PRIMARY KEY,
    asof          TEXT NOT NULL,
    factors_json  TEXT NOT NULL          -- 因子状态表全量快照（读数/变化/z60/分位/数据截至日期）
);

CREATE TABLE IF NOT EXISTS predictions (
    pred_id       TEXT PRIMARY KEY,     -- RUN-日期-序号-尺度
    run_id        TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    horizon       TEXT NOT NULL,        -- 1w / 1m
    anchor        TEXT NOT NULL,        -- COMEX主力收盘（手工演练用现货近似，已标注）
    spot_at_pred  REAL NOT NULL,
    p_up          REAL NOT NULL,        -- 涨概率
    p_down        REAL NOT NULL,
    p25           REAL, p50 REAL, p75 REAL,
    dominant_factor TEXT,
    narrative     TEXT,                 -- 主导叙事
    invalidation  TEXT,                 -- 改判触发条件
    regime_tag    TEXT,
    confidence    TEXT,
    cards_json    TEXT NOT NULL,        -- 三张原始观点卡+rebuttal摘要（全量留档，不可变）
    -- 回填区（复盘员写入）
    outcome_value REAL,
    outcome_correct INTEGER,
    outcome_label TEXT,                 -- 区间命中: in_range / below / above
    attribution   TEXT,                 -- 归因标签（复盘员提议+人工确认后写）
    lesson        TEXT,
    filled_at     TEXT
);

CREATE TABLE IF NOT EXISTS reflections (
    reflection_id TEXT PRIMARY KEY,
    created_at    TEXT NOT NULL,
    attribution   TEXT NOT NULL,
    lesson        TEXT NOT NULL,
    scene_tags    TEXT NOT NULL,        -- 适用场景标签（JSON数组）
    source_pred   TEXT,
    verified_count INTEGER DEFAULT 0,   -- 教训复利：命中验证次数
    hit_record    TEXT,                 -- JSON: [帮上忙/没帮上, ...]
    status        TEXT DEFAULT 'pending_human_confirm'  -- 人工确认闸门（现阶段全人工）
);
"""

CARDS = {
    "macro_rate": {
        "horizon_cards": {
            "1w": {"direction": "空", "probability": 0.55,
                   "key_points": ["12/9加息预期压制，实际利率88分位高位",
                                  "但11月已-8%，利空大幅定价，下方空间有限",
                                  "实际利率5日已从2.88%回落15bp"],
                   "max_risk": "通胀数据爆冷→加息预期崩塌→空头踩踏",
                   "invalidation": "DFII10跌破2.60%转中性", "regime_tag": "无法自检(数据缺失)降权", "confidence": "中"},
            "1m": {"direction": "多", "probability": 0.55,
                   "key_points": ["盈亏平衡通胀0分位，坍塌空间有限，实际利率再上行燃料不足",
                                  "曲线0分位+HY 99分位=衰退信号，1-3个月实际利率见顶概率高",
                                  "12/9若按预期加息=利空出尽"],
                   "max_risk": "12/9点阵图暗示连续加息",
                   "invalidation": "点阵图暗示2027连续加息则转空", "regime_tag": "衰退定价型实际利率", "confidence": "中"}
        }
    },
    "currency_flows": {
        "regime_output": "去美元化平稳偏强",
        "horizon_cards": {
            "1w": {"direction": "空", "probability": 0.60,
                   "key_points": ["美元20日+2.24%处100分位，利差驱动(标准利空)",
                                  "12/9前无催化剂"],
                   "max_risk": "美元动量衰竭", "invalidation": "美元指数跌破122转中性",
                   "regime_tag": "利差驱动型美元强", "confidence": "中",
                   "slow_var_check": "央行购金论据未用于本卡(尺度错配硬规则✓)"},
            "1m": {"direction": "中性", "probability": 0.50,
                   "key_points": ["央行购金Q3+321t(+42%y/y)与ETF连续四月流入=官方下跌中接盘",
                                  "美元100分位均值回归风险", "利差仍走扩形成对冲"],
                   "max_risk": "美元突破125加速", "invalidation": "站稳125上方转空",
                   "regime_tag": "去美元化平稳偏强", "confidence": "中"}
        }
    },
    "risk_sentiment": {
        "data_gap_declared": ["CFTC分位锚缺失", "期权IV缺失"],
        "contrarian_signal": {"rule_output": "无法计算(锚缺失)", "llm_override": "禁止", "per_rule": "锚缺失时禁止裸逆向"},
        "horizon_cards": {
            "1w": {"direction": "多", "probability": 0.55,
                   "key_points": ["12/9前事件真空+超跌(自1月高点-35%)",
                                  "实际利率5日已回落"],
                   "max_risk": "恐慌未释放完(VIX 95分位)", "invalidation": "DFII10重回2.88%上方撤销",
                   "confidence": "低(数据缺口封顶)"},
            "1m": {"direction": "弃权", "probability": None,
                   "key_points": ["CFTC/IV缺失，不单独表态"],
                   "condition": "若12/9后VIX回落至20下方，反弹窗口确认", "confidence": "低"}
        }
    },
    "rebuttal_summary": [
        "情绪→利率：99%加息已定价，定价过的东西不会第二次砸盘；利率接受'空间有限'，invalidation写入利空出尽情形",
        "货币→利率：央行购金+321t反驳空头；利率指出尺度错配，货币接受(符合9.3硬规则)",
        "利率→情绪：反弹无仓位数据支撑；情绪承认锚缺失仅给55%弱多"
    ],
    "router_synthesis": {
        "weights_1w": {"情绪": 0.5, "利率": 0.3, "货币": 0.2},
        "weights_1m": {"利率": 0.4, "货币": 0.4, "情绪": 0.2},
        "merge_rule": "加权平均+分歧度收缩 v0(tag agent-layer-v1)",
        "adoption": {"情绪": "采纳(唯一多方+超跌事实)", "利率": "采纳(分解推理质量高)", "货币": "央行购金论据仅入1月卡(尺度匹配)"}
    }
}

with open(os.path.join(BASE, "data", "factor_state_2026-11-30.json"), encoding="utf-8") as f:
    FACTORS = json.load(f)

PREDS = [
    ("RUN-2026-11-30-001-1W", "1w", 0.49, 0.51, 3520, 3650, 3820,
     "美元动量(100分位) vs 12/9前观望",
     "震荡偏弱：美元利差驱动走强压制金价，但11月-8%后利空大幅定价，12/9前大概率窄幅拉锯",
     "①DFII10>3.00%转明确空 ②12/9加息落地且声明不鹰转多 ③美元指数跌破122空方论据失效",
     "利率主导回归中(央行购金托底)", "低"),
    ("RUN-2026-11-30-001-1M", "1m", 0.52, 0.48, 3550, 3750, 3980,
     "12/9后实际利率路径",
     "弱多：12/9利空出尽+通胀预期0分位(坍塌空间有限)+央行/ETF双支撑+衰退信号中期利多",
     "①12/9点阵图暗示连续加息→转中性偏空 ②DTWEXBGS站稳125上方→P50下调至3600",
     "利率主导回归中(央行购金托底)", "中低"),
]


def main():
    conn = sqlite3.connect(DB)
    conn.executescript(DDL)
    conn.execute(
        "INSERT INTO factor_snapshots VALUES (?,?,?) ON CONFLICT(snapshot_id) DO NOTHING",
        ("SNAP-2026-11-30-001", "2026-11-30", json.dumps(FACTORS, ensure_ascii=False)))
    for pid, h, up, down, p25, p50, p75, dom, nar, inv, reg, conf in PREDS:
        conn.execute(
            """INSERT INTO predictions
               (pred_id, run_id, created_at, horizon, anchor, spot_at_pred,
                p_up, p_down, p25, p50, p75, dominant_factor, narrative,
                invalidation, regime_tag, confidence, cards_json)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(pred_id) DO NOTHING""",
            (pid, "RUN-2026-11-30-001", "2026-11-30T09:00:00-05:00", h,
             "现货近似(手工演练;正式版以COMEX主力收盘为锚)", 3653.6,
             up, down, p25, p50, p75, dom, nar, inv, reg, conf,
             json.dumps(CARDS, ensure_ascii=False)))
    conn.commit()
    n1 = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
    n2 = conn.execute("SELECT COUNT(*) FROM factor_snapshots").fetchone()[0]
    conn.close()
    print(f"predictions={n1}, factor_snapshots={n2} -> {DB}")


if __name__ == "__main__":
    main()
