# -*- coding: utf-8 -*-
"""因子状态表生成（采集层，确定性代码——LLM 只读表，不许现场算数）。

输出 factor_state：每个因子读数 + 变化 + z60 + 历史分位 + 数据截至日期。
研究员读表写推理，辩论有共同事实基础（ADR-01 混合式架构的落地）。
"""
from __future__ import annotations

import pandas as pd

WINDOW_Z = 60      # z-score 窗口
WINDOW_PCTL = 252  # 一年分位窗口
WINDOW_CHG = 20    # 20 日变化


def factor_stats(s: pd.Series) -> dict:
    """单因子状态：读数/5日/20日变化/z60/一年分位/数据截至。

    数据不足一个窗口时返回可用的部分并在 stats 中标注。
    """
    s = s.dropna()
    if len(s) == 0:
        return {"error": s.attrs.get("error", "no data")}
    last = float(s.iloc[-1])
    stats: dict = {"value": last, "asof": str(s.index[-1].date())}
    if len(s) > 5:
        stats["chg_5d"] = last - float(s.iloc[-6])
    if len(s) > WINDOW_CHG:
        stats[f"chg_{WINDOW_CHG}d"] = last - float(s.iloc[-WINDOW_CHG - 1])
    tail = s.tail(WINDOW_Z)
    if len(tail) > 10 and tail.std() > 0:
        stats["z60"] = (last - tail.mean()) / tail.std()
    pctl_base = s.tail(WINDOW_PCTL)
    if len(pctl_base) > 20:
        stats["percentile_1y"] = float((pctl_base < last).mean())
    return stats


def build_factor_state(series: dict[str, pd.Series]) -> dict[str, dict]:
    """批量生成因子状态表。派生因子（盈亏平衡通胀/曲线利差）在此计算。"""
    state = {name: factor_stats(s) for name, s in series.items()}

    def diff_factor(a: str, b: str, name: str) -> None:
        if a in series and b in series:
            d = (series[a] - series[b]).dropna()
            if len(d):
                state[name] = factor_stats(d)

    # 盈亏平衡通胀 = 名义10Y − 实际10Y（宏观利率研究员强制拆解的输入，ADR-02）
    diff_factor("nominal_10y", "real_rate_10y", "breakeven_inflation")
    # 期限利差 10Y−2Y（衰退预期）
    diff_factor("nominal_10y", "nominal_2y", "curve_10y2y")
    return state


def rolling_corr(gold: pd.Series, real_rate: pd.Series, window: int = 60) -> float:
    """利率-金价滚动相关性：regime 探测核心指标（ADR-02）。

    gold 用日收益率、real_rate 用日变化（bp 级平稳序列直接 diff）。
    """
    ret = gold.pct_change()
    chg = real_rate.diff()
    df = pd.concat([ret.rename("g"), chg.rename("r")], axis=1, sort=True).dropna()
    if len(df) < window // 2:
        return float("nan")
    return float(df["g"].rolling(window).corr(df["r"]).dropna().iloc[-1])


def regime_from_corr(corr: float, thresholds) -> str:
    """regime 标签（阈值来自 config，可复盘可调）。"""
    if pd.isna(corr):
        return "unknown(数据缺失)"
    if corr <= thresholds.corr_strong:
        return "利率主导"
    if corr >= thresholds.corr_broken:
        return "利率失效(央行购金定价)"
    return "过渡区"
