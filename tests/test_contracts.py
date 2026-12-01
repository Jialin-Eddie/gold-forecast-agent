# -*- coding: utf-8 -*-
"""契约与复盘闸门测试（纯函数）。"""
import pytest

from gold_agent.agents.reviewer import ATTRIBUTION_TAGS, Reviewer
from gold_agent.schemas import Confidence, Direction, Horizon, ViewpointCard


def test_card_requires_invalidation():
    with pytest.raises(Exception):
        ViewpointCard(agent="x", horizon=Horizon.W1, direction=Direction.UP,
                      probability=0.6, invalidation_trigger="")  # pydantic 非空校验


def test_card_key_points_cap():
    with pytest.raises(Exception):
        ViewpointCard(agent="x", horizon=Horizon.W1, direction=Direction.UP,
                      probability=0.6, invalidation_trigger="i",
                      key_points=["1", "2", "3", "4"])  # 超过3条拒绝入库


def test_reviewer_enums_and_scene_tags(tmp_path):
    r = Reviewer(str(tmp_path / "t.db"))
    with pytest.raises(ValueError):
        r.propose_reflection("瞎编的tag", "lesson", ["scene"], "P1")
    with pytest.raises(ValueError):
        r.propose_reflection("判断错", "没有场景标签的万能废话", [], "P1")
    p = r.propose_reflection("尺度错配", "慢变量不得单独支撑短尺度", ["央行购金", "1w"], "P1")
    with pytest.raises(PermissionError):
        r.write_reflection(p)  # 未人工确认禁止写入
    rid = r.write_reflection(Reviewer.confirm_reflection(p))
    assert rid.startswith("REF-")
    assert "尺度错配" in ATTRIBUTION_TAGS
