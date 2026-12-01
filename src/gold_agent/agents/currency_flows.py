# -*- coding: utf-8 -*-
"""货币信用研究员（ADR-04）。

核心取舍：**尺度错配硬规则**——慢变量论据（央行购金等低频数据）不得单独
支撑短尺度观点。"央行一直在买"是永恒多头叙事，用它解释明天的涨跌是
最贵的隐性偷懒；尺度错配案例是复盘归因标签最值钱的来源。
"""
from __future__ import annotations

from ..schemas import Horizon, ViewpointCard
from .base import Researcher


class CurrencyFlowsResearcher(Researcher):
    name = "currency_flows"

    TASK_TEMPLATE = """你是货币信用研究员，回答"谁在买黄金、钱从哪来"。
负责：美元定价权（DXY）+ 官方部门需求（央行购金）+ 私人资金流（ETF）。

强制推理步骤（不得跳过）：
1. 美元拆解：最近美元动量 = 利差贡献 vs 避险贡献。
   利差驱动美元涨 → 利空黄金；避险驱动 → 美元黄金可能双强（背离情形必须明说）。
2. 资金流分轨：央行购金=慢变量（定中枢，只入一月及以上尺度）；
   ETF 流=快变量（定节拍）。两者背离（央行买+ETF卖）= 典型震荡市，区间思维。
3. 尺度错配自检（硬规则）：slow_variable_used 字段如实标注；
   若一周卡使用了慢变量论据，复盘员将重点抽查。
4. 低频数据（央行购金/ETF 流）必须标注数据对应日期，禁止把三个月前的
   信息当现在用。

观点卡硬性要求：regime_tag 是你的主产出（去美元化强化/减弱/平稳）；
key_points ≤3 条；invalidation_trigger 必填。"""

    def produce_card(self, horizon: Horizon) -> ViewpointCard:
        """LLM 运行时未接入（Router.run 同）。任务模板见类常量 TASK_TEMPLATE。"""
        raise NotImplementedError(
            "CurrencyFlowsResearcher: LLM runtime not wired yet. "
            "Task template and card contract are final; see docs/decisions/."
        )
