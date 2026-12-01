# -*- coding: utf-8 -*-
"""契约层：观点卡与预测的 schema 定义。

观点卡是全系统的"通用货币"——辩论、合成、复盘都只消费卡片，
transcript 只作审计材料（ADR-06）。本模块是 docs/api-contract-draft.md
的先行实现。
"""
from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Direction(str, Enum):
    UP = "多"
    DOWN = "空"
    NEUTRAL = "中性"
    ABSTAIN = "弃权"


class Horizon(str, Enum):
    W1 = "1w"
    M1 = "1m"
    M6 = "6m"
    Y1 = "1y"


class RegimeTag(str, Enum):
    RATE_DOMINANT = "利率主导"
    RATE_BROKEN = "利率失效(央行购金定价)"
    MIXED = "混合"


class Confidence(str, Enum):
    HIGH = "高"
    MEDIUM = "中"
    LOW = "低"


class ContrarianSignal(BaseModel):
    """风险情绪研究员专属：contrarian 锚定留痕（ADR-05）。

    锚缺失时禁止裸逆向——rule_output 为空则 LLM 不得输出逆向观点。
    """

    cot_percentile_3y: Optional[float] = None
    rule_output: Optional[str] = None          # 确定性规则的输出（拥挤度标签/无信号）
    gvz_state: Optional[str] = None
    llm_override: bool = False                  # LLM 是否越权否决规则（留待复盘审计）
    llm_override_reason: Optional[str] = None


class ViewpointCard(BaseModel):
    """观点卡：研究员一次任务的结构化产出。

    强制字段 rationale ≤3 条、invalidation_trigger 必填——
    没有改判条件的观点不允许进入合成（ADR-06 和稀泥禁令的配套）。
    """

    agent: str
    horizon: Horizon
    direction: Direction
    probability: Optional[float] = Field(None, ge=0.0, le=1.0)  # 方向概率；弃权为 None
    key_points: list[str] = Field(default_factory=list, max_length=3)
    max_risk: str = ""
    invalidation_trigger: str = Field(min_length=1)  # 必填：无改判条件的观点禁止进入合成
    regime_tag: Optional[RegimeTag] = None
    confidence: Confidence = Confidence.MEDIUM
    contrarian_signal: Optional[ContrarianSignal] = None
    # 尺度错配硬规则（ADR-04）留痕：本卡是否使用了慢变量论据
    slow_variable_used: bool = False
    data_gap_declared: list[str] = Field(default_factory=list)


class MergedPrediction(BaseModel):
    """Router 合成输出：落库即冻结，事后不可改写（ADR-07）。"""

    run_id: str
    horizon: Horizon
    p_up: float
    p_down: float
    p25: float
    p50: float
    p75: float
    dominant_factor: str
    narrative: str
    invalidation: str
    regime_tag: str
    confidence: Confidence
    weights_used: dict[str, float]           # 实际使用的权重（regime 修正后）
    adoption: dict[str, str]                 # 每位研究员的采纳/否决理由（强制留痕）
