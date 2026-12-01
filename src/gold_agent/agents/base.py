# -*- coding: utf-8 -*-
"""研究员基类：任务模板（含各自的强制推理步骤）+ 观点卡产出接口。

LLM 运行时未接入前，produce_card 抛 NotImplementedError——
模板与契约先行，这是"骨架可以"的诚实呈现。
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..schemas import Horizon, ViewpointCard


class Researcher(ABC):
    """研究员三纪律（ADR-02/04/05 的模板层固化）：

    1. 强制推理步骤写在 TASK_TEMPLATE，LLM 不得跳过；
    2. 数据缺口必须声明（data_gap_declared），不得编造；
    3. 观点卡无 invalidation_trigger 不得产出。
    """

    name: str = "base"
    TASK_TEMPLATE: str = ""

    def __init__(self, factor_state: dict, lessons: list | None = None):
        self.factor_state = factor_state
        self.lessons = lessons or []  # 反思层按 regime+因子组合检索注入（ADR-08）

    def briefing(self, horizon: Horizon) -> str:
        """按因子裁剪的 briefing（Router 编排后注入；此处为基类默认实现）。"""
        return f"[{self.name}] horizon={horizon.value}\n" + "\n".join(
            f"- {k}: {v}" for k, v in self.factor_state.items()
        ) + f"\n相关教训: {self.lessons}"

    @abstractmethod
    def produce_card(self, horizon: Horizon) -> ViewpointCard:
        """LLM 推理入口。运行时接入后：模板+briefing -> LLM -> 结构化观点卡。"""
        raise NotImplementedError(
            f"{self.name}: LLM runtime not wired yet. "
            "Task template and card contract are final; see docs/decisions/."
        )
