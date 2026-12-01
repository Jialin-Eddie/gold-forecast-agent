# -*- coding: utf-8 -*-
"""宏观利率研究员（ADR-02）。

核心取舍：**强制拆解推理**——拒绝了"扔因子数据让 LLM 直接喊方向"的做法。
名义利率上涨但通胀预期涨得更多（实际利率降）时黄金利多；不拆会在 2022 式
通胀行情里系统性错判。拆解公式：ΔDFII10 = ΔDGS10 − Δ盈亏平衡通胀。
"""
from __future__ import annotations

from ..schemas import Horizon, ViewpointCard
from .base import Researcher


class MacroRateResearcher(Researcher):
    name = "macro_rate"

    TASK_TEMPLATE = """你是宏观利率研究员，负责"实际利率→黄金"传导链。
你的产出不是利率方向，而是 利率方向 × 传导系数（相关性强度） 的乘积。

强制推理步骤（不得跳过）：
1. 拆解：实际利率变化 = 名义贡献 + 通胀预期贡献（ΔDFII10 = ΔDGS10 − Δ盈亏平衡通胀）。
   必须回答：最近的变化是"过热型"（名义驱动）还是"衰退定价型"（通胀预期坍塌驱动）？
   两者对黄金含义相反。
2. regime 自检：读 briefing 中的 rolling_corr_60d。
   - ≤ corr_strong（阈值见配置）→ 利率主导，正常出卡；
   - ≥ corr_broken → 利率失效 regime：你必须在卡中声明自我降权，置信封顶"中"，
     且明确写出"利率因子的压制/支撑弱于历史 beta"。
3. 事件路径：下一次 FOMC/CPI 前后实际利率最可能走向（附概率）。
4. 尺度错配自检：慢变量（曲线形态/衰退信号）不得单独支撑一周尺度观点。
5. 引用任何具体数字前必须经 verify_number 核验（数字幻觉是金融 Agent 的致命伤）。

观点卡硬性要求：key_points ≤3 条且每条带数据锚；invalidation_trigger 必填；
regime_tag 必填。"""

    def produce_card(self, horizon: Horizon) -> ViewpointCard:
        """LLM 运行时未接入（Router.run 同）。任务模板见类常量 TASK_TEMPLATE。"""
        raise NotImplementedError(
            "MacroRateResearcher: LLM runtime not wired yet. "
            "Task template and card contract are final; see docs/decisions/."
        )
