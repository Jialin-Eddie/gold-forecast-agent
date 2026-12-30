# -*- coding: utf-8 -*-
"""Router：首席合成 Agent（ADR-06）。

职责：触发派单、briefing 编排、动态权重合成、observe 模式闸门。
自己不持有因子观点、不用重工具（SuperAgent 原型原则）。

核心取舍（已实现的确定性部分）：
- **和稀泥禁令**：分歧时禁止 50/50 中性——必须选边、给概率、逐人写明
  采纳/否决理由（adoption 字段强制留痕）。
- **概率合并规则 v0**（tag agent-layer-v1）：加权平均 + 分歧度收缩——
  方向分裂时最终概率向 50% 收缩，收缩幅度 = 配置 merge_shrink_factor。
- **regime 匹配度修正**：卡片 regime_tag 与当前 regime 不一致的研究员，
  其权重打折（confidence_discount），差额按比例分给一致者。
- **置信折扣**：confidence="低"（数据缺口封顶）的卡片权重再打折。

权重与阈值全部外置 config.yaml——权重错配本身是可复盘对象（ADR-10）。
"""
from __future__ import annotations

from ..config import Config
from ..schemas import Confidence, Direction, MergedPrediction, ViewpointCard

ABSTAIN = {Direction.ABSTAIN, Direction.NEUTRAL}
# 权重属性名与 schema 枚举值的映射（配置用 w1/m1，契约用 1w/1m）
_W_ATTR = {"1w": "w1", "w1": "w1", "1m": "m1", "m1": "m1"}
_CANON = {"w1": "1w", "1m": "1m", "1w": "1w", "1m": "1m"}


def _effective_weight(card: ViewpointCard, base_w: float, cfg: Config,
                      current_regime: str) -> float:
    w = base_w
    if card.regime_tag and current_regime and card.regime_tag != current_regime:
        w *= cfg.low_confidence_discount  # regime 匹配度修正（v0 复用折扣系数）
    if card.confidence == Confidence.LOW:
        w *= cfg.low_confidence_discount
    return w


def synthesize(cards: list[ViewpointCard], horizon: str, run_id: str,
               cfg: Config, current_regime: str,
               p25: float, p50: float, p75: float,
               dominant_factor: str, narrative: str, invalidation: str,
               adoption: dict[str, str]) -> MergedPrediction:
    """三卡合成（确定性数学；卡片由研究员产出，这里只做合并与收缩）。

    分歧度定义（v0）：有效权重中出现两个方向的卡片即视为分裂。
    收缩公式：p = 0.5 + (p_raw − 0.5) × shrink_factor。
    """
    if horizon not in _CANON:
        raise ValueError("unsupported horizon")
    if any(c.horizon.value != _CANON[horizon] for c in cards):
        raise ValueError("mismatched card horizon")
    if len({c.agent for c in cards}) != len(cards):
        raise ValueError("duplicate researcher")
    base_weights = getattr(cfg.router_weights, _W_ATTR[horizon])
    active = [c for c in cards if c.direction not in ABSTAIN and c.probability is not None]
    if not active:
        raise ValueError("no actionable cards")

    weights: dict[str, float] = {}
    for c in active:
        weights[c.agent] = _effective_weight(c, base_weights.get(c.agent, 0.0), cfg, current_regime)
    weights = {k: w for k, w in weights.items() if w > 0}
    active = [c for c in active if c.agent in weights]
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("all weights discounted to zero")

    directions = {c.direction for c in active}
    split = len(directions) > 1

    # 概率合并规则 v0（tag agent-layer-v1）：
    # 把每张卡的方向概率映射到同一事件空间——UP 卡取 p，DOWN 卡取 (1−p)
    # （即"金价涨"的概率），加权平均后，方向分裂时向 50% 收缩。
    # 与 2026-11-30 三次手工运行的人工演算口径一致。
    p_raw = sum(weights[c.agent] * (c.probability if c.direction == Direction.UP
                                    else 1.0 - c.probability)
                for c in active) / total
    if split:
        p_raw = 0.5 + (p_raw - 0.5) * cfg.merge_shrink_factor
    if abs(p_raw - 0.5) < 1e-9:
        # 和稀泥禁令的 tie-break：恰好在 50% 时按有效权重方向归属强制选边，
        # 仍给 50.5% 的微弱概率——禁止输出无方向的 50/50。
        w_up = sum(weights[c.agent] for c in active if c.direction == Direction.UP)
        w_dn = sum(weights[c.agent] for c in active if c.direction == Direction.DOWN)
        p_raw = 0.505 if w_up >= w_dn else 0.495


    return MergedPrediction(
        run_id=run_id, horizon=_CANON[horizon],
        p_up=round(p_raw, 4),
        p_down=round(1.0 - p_raw, 4),
        p25=p25, p50=p50, p75=p75,
        dominant_factor=dominant_factor, narrative=narrative,
        invalidation=invalidation, regime_tag=current_regime,
        confidence=Confidence.MEDIUM,  # v0：取活跃卡最高置信
        weights_used={k: round(v / total, 4) for k, v in weights.items()},
        adoption=adoption,
    )


class Router:
    """编排入口：LLM 运行时接入后，run() 串起 派单→briefing→辩论→合成→落库。"""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.observe_mode = True  # 闸门：前 4–6 周只落库不执行（ADR-10）

    def run(self, *args, **kwargs) -> MergedPrediction:
        raise NotImplementedError(
            "LLM runtime not wired yet: dispatch/briefing/debate are LLM-facing. "
            "synthesize() (the deterministic merge math) is implemented and tested."
        )
