"""Offline regression suite. Run from repository root with PYTHONPATH=src."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from gold_agent.agents.router import synthesize
from gold_agent.config import load_config
from gold_agent.memory.db import init_db, insert_prediction, insert_snapshot
from gold_agent.schemas import Direction, Horizon, ViewpointCard, Confidence


def card(direction, agent="risk_sentiment", p=.7):
    return ViewpointCard(agent=agent, horizon=Horizon.W1, direction=direction,
                         probability=p, key_points=["fixture"], max_risk="r",
                         invalidation_trigger="i", confidence=Confidence.MEDIUM)


def merge(*cards, horizon="1w"):
    return synthesize(list(cards), horizon, "fixture", load_config(), "混合",
                      90, 100, 110, "f", "n", "i", {})


class Observe(unittest.TestCase):
    def test_bearish(self):
        pred = merge(card(Direction.DOWN))
        self.assertEqual((pred.p_up, pred.p_down), (.3, .7))

    def test_bullish(self):
        pred = merge(card(Direction.UP))
        self.assertEqual((pred.p_up, pred.p_down), (.7, .3))

    def test_split_bearish(self):
        pred = merge(card(Direction.DOWN), card(Direction.UP, "macro_rate", .6))
        self.assertAlmostEqual(pred.p_up, .4256)
        self.assertAlmostEqual(pred.p_up + pred.p_down, 1)

    def test_duplicate_vote(self):
        with self.assertRaises(ValueError):
            merge(card(Direction.DOWN), card(Direction.DOWN))

    def test_wrong_horizon(self):
        with self.assertRaises(ValueError):
            merge(card(Direction.UP), horizon="1m")

    def test_zero_weight_cannot_trigger_shrink(self):
        pred = merge(card(Direction.UP), card(Direction.DOWN, "unweighted"))
        self.assertEqual(pred.p_up, .7)

    def test_all_abstain(self):
        with self.assertRaises(ValueError):
            merge(card(Direction.ABSTAIN, p=None))

    def test_prediction_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "fixture.db")
            init_db(db)
            row = dict(pred_id="p1", run_id="r1", created_at="2026-01-01T00:00:00Z",
                       horizon="1w", anchor="fixture", spot_at_pred=100,
                       p_up=.3, p_down=.7, cards_json="[]")
            insert_prediction(db, row)
            conn = sqlite3.connect(db)
            try:
                conn.execute("UPDATE predictions SET outcome_value=95, outcome_correct=1")
                conn.commit()
                try:
                    insert_prediction(db, dict(row, p_up=.9, p_down=.1))
                except sqlite3.IntegrityError:
                    pass
                else:
                    self.fail("duplicate prediction accepted")
                self.assertEqual(conn.execute(
                    "SELECT p_up,outcome_value,outcome_correct FROM predictions"
                ).fetchall(), [(.3, 95, 1)])
            finally:
                conn.close()

    def test_snapshot_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "fixture.db")
            init_db(db)
            insert_snapshot(db, "s1", "t1", {"spot": 100})
            with self.assertRaises(sqlite3.IntegrityError):
                insert_snapshot(db, "s1", "t2", {"spot": 105})


if __name__ == "__main__":
    unittest.main()
