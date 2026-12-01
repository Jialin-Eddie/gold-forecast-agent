# -*- coding: utf-8 -*-
"""风险情绪研究员（ADR-05）。

核心取舍：**contrarian 锚定**——它的价值在反共识，但它的风险是变成
"永远喊回调"。方向概率必须锚定确定性分位规则（CFTC 分位），
LLM 只能解读规则输出，规则缺失时禁止裸逆向；连续三次"规则说反转、
LLM 否决且错"进反思层重罚。contrarian 必须是有数据锚的逆向。
"""
from __future__ import annotations

from ..schemas import Horizon, ViewpointCard
from .base import Researcher


class RiskSentimentResearcher(Researcher):
    name = "risk_sentiment"

    TASK_TEMPLATE = """你是风险情绪研究员，判断"仓位与恐慌度的透支程度"——
明天/一周尺度的主导研究员。你更像交易员而非研究员。

强制推理步骤（不得跳过）：
1. contrarian 锚定（规则先行）：
   - 读 CFTC 管理基金净多的 3 年分位（briefing 给出）；
   - ≥ 配置阈值 cot_crowded_long → 规则输出"多头拥挤"（反向看空）；
   - ≤ cot_crowded_short → "空头拥挤"（反向看多）；中间 → "不拥挤，无反向信号"；
   - 分位数据缺失 → 禁止输出逆向观点，置信封顶"低"，data_gap_declared 注明。
2. 期权面：GVZ 分位与斜率（恐慌在积累还是释放）；
3. 事件脉冲：日历 + GPR 突变 + 新闻流突发分；
4. contrarian_signal 全字段留档：分位读数/规则输出/LLM 是否越权否决及理由。

观点卡硬性要求：本观点对一周尺度权重最高、对一个月仅作风险提示；
confidence 受锚完整性封顶；invalidation_trigger 必填。"""

    def produce_card(self, horizon: Horizon) -> ViewpointCard:
        """LLM 运行时未接入（Router.run 同）。任务模板见类常量 TASK_TEMPLATE。"""
        raise NotImplementedError(
            "RiskSentimentResearcher: LLM runtime not wired yet. "
            "Task template and card contract are final; see docs/decisions/."
        )
