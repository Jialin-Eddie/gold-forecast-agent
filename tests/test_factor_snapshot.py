# -*- coding: utf-8 -*-
"""因子状态表计算测试（纯函数，无网络）。"""
import pandas as pd
import pytest

from gold_agent.tools.factor_snapshot import (
    build_factor_state, factor_stats, regime_from_corr, rolling_corr,
)


def _series(vals, start="2026-01-01"):
    idx = pd.bdate_range(start, periods=len(vals))
    return pd.Series(vals, index=idx, dtype=float)


def test_factor_stats_basic():
    s = _series(range(1, 101))
    st = factor_stats(s)
    assert st["value"] == 100
    assert "chg_20d" in st and st["chg_20d"] == 20
    assert "z60" in st
    assert 0.9 < st["percentile_1y"] <= 1.0


def test_factor_stats_empty():
    s = pd.Series(dtype=float)
    s.attrs["error"] = "fetch failed"
    assert factor_stats(s)["error"] == "fetch failed"


def test_build_factor_state_derived():
    series = {
        "nominal_10y": _series([4.5] * 80),
        "real_rate_10y": _series([2.0] * 80),
        "nominal_2y": _series([4.0] * 80),
    }
    state = build_factor_state(series)
    assert "breakeven_inflation" in state
    assert state["breakeven_inflation"]["value"] == pytest.approx(2.5)
    assert state["curve_10y2y"]["value"] == pytest.approx(0.5)


def test_rolling_corr_perfect_inverse():
    n = 80
    gold = _series([100 + (i % 2) * -1 + i * 0.1 for i in range(n)])
    rate = _series([2.0 + (i % 2) * 0.01 for i in range(n)])
    c = rolling_corr(gold, rate, window=60)
    assert c < -0.9


def test_regime_from_corr_thresholds():
    class T:
        corr_strong = -0.6
        corr_broken = -0.2
    assert regime_from_corr(-0.75, T) == "利率主导"
    assert regime_from_corr(-0.10, T) == "利率失效(央行购金定价)"
    assert regime_from_corr(-0.40, T) == "过渡区"
    assert "数据缺失" in regime_from_corr(float("nan"), T)
