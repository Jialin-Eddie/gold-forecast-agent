# -*- coding: utf-8 -*-
"""Router 合成数学测试：合并、分歧收缩、regime/置信折扣（纯函数，无 LLM）。"""
import pytest

from gold_agent.agents.router import synthesize
from gold_agent.config import load_config
from gold_agent.schemas import Confidence, Direction, Horizon, RegimeTag, ViewpointCard


def _card(agent, direction, prob, conf=Confidence.MEDIUM, regime=None):
    return ViewpointCard(
        agent=agent, horizon=Horizon.W1, direction=direction, probability=prob,
        key_points=["a"], max_risk="r", invalidation_trigger="i",
        regime_tag=regime, confidence=conf)


def test_unanimous_no_shrink():
    cfg = load_config()
    cards = [_card("risk_sentiment", Direction.UP, 0.60),
             _card("macro_rate", Direction.UP, 0.55),
             _card("currency_flows", Direction.UP, 0.60)]
    m = synthesize(cards, "w1", "TEST-1", cfg, "利率主导", 1, 2, 3, "f", "n", "i", {})
    assert m.p_up == pytest.approx(0.58, abs=0.01)  # 0.6*0.5+0.55*0.3+0.6*0.2


def test_split_applies_shrink():
    cfg = load_config()
    cards = [_card("risk_sentiment", Direction.UP, 0.58),
             _card("macro_rate", Direction.DOWN, 0.52),
             _card("currency_flows", Direction.DOWN, 0.60)]
    m = synthesize(cards, "w1", "TEST-2", cfg, "利率主导", 1, 2, 3, "f", "n", "i", {})
    # 原始 0.514（多）→ 分裂收缩 0.5+(0.514-0.5)×0.85 ≈ 0.512：向 50% 收缩但仍选边
    assert 0.505 < m.p_up < 0.52


def test_no_5050_copout():
    """和稀泥禁令：合成必须选边，不能输出 0.50/0.50。"""
    cfg = load_config()
    cards = [_card("risk_sentiment", Direction.UP, 0.50),
             _card("macro_rate", Direction.DOWN, 0.50)]
    cfg.router_weights.w1 = {"risk_sentiment": 0.5, "macro_rate": 0.5, "currency_flows": 0.0}
    m = synthesize(cards, "w1", "TEST-3", cfg, "利率主导", 1, 2, 3, "f", "n", "i", {})
    assert max(m.p_up, m.p_down) > 0.5


def test_low_confidence_discount():
    cfg = load_config()
    cards = [_card("risk_sentiment", Direction.UP, 0.58, conf=Confidence.LOW),
             _card("macro_rate", Direction.UP, 0.55),
             _card("currency_flows", Direction.UP, 0.60)]
    m = synthesize(cards, "w1", "TEST-4", cfg, "利率主导", 1, 2, 3, "f", "n", "i", {})
    base = synthesize([c for c in cards if c.confidence != Confidence.LOW] +
                      [_card("risk_sentiment", Direction.UP, 0.58)],
                      "w1", "TEST-4b", cfg, "利率主导", 1, 2, 3, "f", "n", "i", {})
    # 低置信被打折后，其观点占比下降（与全中置信基线相比，p_up 应更低）
    assert m.p_up < base.p_up


def test_abstain_excluded():
    cfg = load_config()
    cards = [_card("risk_sentiment", Direction.ABSTAIN, None),
             _card("macro_rate", Direction.UP, 0.55),
             _card("currency_flows", Direction.DOWN, 0.60)]
    m = synthesize(cards, "w1", "TEST-5", cfg, "利率主导", 1, 2, 3, "f", "n", "i", {})
    assert "risk_sentiment" not in m.weights_used
