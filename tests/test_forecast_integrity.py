"""Exercise less visible ledger writers without touching a real forecast."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import runpy
import sqlite3
from types import SimpleNamespace

from gold_agent import cli
from gold_agent.memory.db import init_db, insert_snapshot


ROOT = Path(__file__).parents[1]


def test_reseeding_preserves_outcomes_and_snapshot(tmp_path, monkeypatch):
    seed = runpy.run_path(str(ROOT / "scripts" / "init_db.py"))["main"]
    path = str(tmp_path / "manual.db")
    monkeypatch.setitem(seed.__globals__, "DB", path)
    seed()
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("UPDATE predictions SET outcome_value=90, outcome_correct=1, "
                   "outcome_label='below', attribution='example', lesson='keep', "
                   "filled_at='2026-01-08'")
        db.execute("UPDATE factor_snapshots SET factors_json='{}'")
        before = db.execute("SELECT * FROM predictions ORDER BY pred_id").fetchall()
    assert len(before) == 2
    seed()
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT * FROM predictions ORDER BY pred_id").fetchall() == before
        assert db.execute("SELECT factors_json FROM factor_snapshots").fetchall() == [("{}",)]


def test_same_day_fetch_keeps_legacy_and_new_keys(tmp_path, monkeypatch):
    path = str(tmp_path / "snap.db")
    init_db(path)
    insert_snapshot(path, "SNAP-2026-01-01", "2026-01-01", {"spot": 100})
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    times = iter([now, now + timedelta(microseconds=1)])

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return next(times).astimezone(tz)

    monkeypatch.setattr(cli.dt, "datetime", Clock)
    monkeypatch.setattr(cli.fred_mod, "fetch_many", lambda _: {})
    monkeypatch.setattr(cli, "fetch_spot", lambda: {"price": 90, "updatedAt": "fixture"})
    cli.cmd_fetch(SimpleNamespace(db=path))
    cli.cmd_fetch(SimpleNamespace(db=path))
    with closing(sqlite3.connect(path)) as db:
        rows = db.execute("SELECT snapshot_id, asof FROM factor_snapshots ORDER BY asof").fetchall()
    assert rows == [
        ("SNAP-2026-01-01", "2026-01-01"),
        ("SNAP-2026-01-01T00:00:00.000000+00:00", "2026-01-01T00:00:00.000000+00:00"),
        ("SNAP-2026-01-01T00:00:00.000001+00:00", "2026-01-01T00:00:00.000001+00:00"),
    ]


def test_router_grid():
    replay = runpy.run_path(str(ROOT / "scripts" / "replay_router.py"))["replay"]
    rows = list(replay())
    assert len(rows) == 54
    assert sum(target is None for _, _, target, _ in rows) == 2
    for horizon, votes, target, observed in rows:
        assert target == observed, (horizon, votes)
