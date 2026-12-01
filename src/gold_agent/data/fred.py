# -*- coding: utf-8 -*-
"""FRED 抓取器（采集层，零 LLM——ADR-03）。

已实测的反爬怪癖（docs/data-sources.md）：fredgraph.csv 不能带任何自定义
User-Agent，否则连接被重置。Python requests 默认 UA 会中招，故统一用 curl 子进程。
"""
from __future__ import annotations

import subprocess
import pandas as pd

FREDGRAPH = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"


def fetch_series(series_id: str, timeout: int = 30) -> pd.Series:
    """拉取单个 FRED 序列，返回以日期为索引的 float Series。"""
    out = subprocess.run(
        ["curl", "-sS", "-L", "--max-time", str(timeout), "-o", "-", FREDGRAPH.format(sid=series_id)],
        capture_output=True, timeout=timeout + 10,
    )
    if out.returncode != 0 or not out.stdout:
        raise RuntimeError(f"FRED {series_id} fetch failed: {out.stderr.decode(errors='replace')[:200]}")
    from io import StringIO
    df = pd.read_csv(StringIO(out.stdout.decode("utf-8", errors="replace")))
    if series_id not in df.columns:
        raise RuntimeError(f"FRED {series_id}: unexpected columns {list(df.columns)}")
    df = df[df[series_id] != "."].dropna()
    s = df.set_index(pd.to_datetime(df["observation_date"]))[series_id].astype(float)
    s.name = series_id
    return s


def fetch_many(series_map: dict[str, str], timeout: int = 30) -> dict[str, pd.Series]:
    """按 {名称: 序列ID} 批量拉取。采集层逐源隔离失败：单个源失败不影响其他。"""
    out: dict[str, pd.Series] = {}
    for name, sid in series_map.items():
        try:
            out[name] = fetch_series(sid, timeout=timeout)
        except Exception as e:  # noqa: BLE001 —— 采集层职责是"验数+报警"，不静默吞
            out[name] = pd.Series(dtype=float, name=sid)
            out[name].attrs["error"] = str(e)
    return out
