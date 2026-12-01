# -*- coding: utf-8 -*-
"""配置加载：所有阈值、权重、数据源集中在此，代码只读配置。

设计原则（ADR-01/ADR-10）：权重与阈值是"可复盘对象"，必须外置——
每月复盘要检查"权重分配 vs 事后谁对"，改配置不改代码才留得住审计轨迹。
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import yaml

DEFAULT_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.yaml")


@dataclass
class RouterWeights:
    """冷启动尺度权重（tag agent-layer-v1 封存）。

    regime 匹配度修正发生在运行时（router.py），不写入本配置。
    """

    w1: dict[str, float] = field(default_factory=lambda: {"risk_sentiment": 0.5, "macro_rate": 0.3, "currency_flows": 0.2})
    m1: dict[str, float] = field(default_factory=lambda: {"macro_rate": 0.4, "currency_flows": 0.4, "risk_sentiment": 0.2})


@dataclass
class RegimeThresholds:
    corr_strong: float = -0.6        # 利率-金价滚动60日相关 ≤ 此值：利率主导
    corr_broken: float = -0.2        # ≥ 此值(绝对值更小)：利率失效
    cot_crowded_long: float = 90.0   # CFTC 3年分位 ≥ 此值：多头拥挤(反向)
    cot_crowded_short: float = 10.0  # ≤ 此值：空头拥挤(反向)


@dataclass
class Config:
    router_weights: RouterWeights = field(default_factory=RouterWeights)
    regime: RegimeThresholds = field(default_factory=RegimeThresholds)
    merge_shrink_factor: float = 0.85   # 概率合并规则 v0：方向分裂时向50%收缩的幅度
    low_confidence_discount: float = 0.7  # 置信"低"的卡片权重折扣
    fred_series: dict = field(default_factory=dict)
    data_sources: dict = field(default_factory=dict)


def load_config(path: str = DEFAULT_CONFIG_PATH) -> Config:
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    cfg = Config()
    rw = raw.get("router_weights", {})
    for horizon_key, attr in (("w1", "w1"), ("m1", "m1")):
        if horizon_key in rw:
            setattr(cfg.router_weights, attr, rw[horizon_key])
    if "regime" in raw:
        for k, v in raw["regime"].items():
            if hasattr(cfg.regime, k):
                setattr(cfg.regime, k, v)
    cfg.merge_shrink_factor = raw.get("merge_shrink_factor", cfg.merge_shrink_factor)
    cfg.low_confidence_discount = raw.get("low_confidence_discount", cfg.low_confidence_discount)
    cfg.fred_series = raw.get("fred_series", {})
    cfg.data_sources = raw.get("data_sources", {})
    return cfg
