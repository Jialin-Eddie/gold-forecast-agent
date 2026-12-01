# -*- coding: utf-8 -*-
"""金价数据通道：iFinD MCP（GLD.O 日线）+ gold-api.com（现货实时）。

iFinD 插件经 agent-gw 脚本调用（本机已验证）：
- GLD.O 一年日线 ✓（COMEX GC.CMX 账号无权限，GLD≈1/10oz 代理）
- 插件仅 7 个股票类 API，无期货持仓/期权数据（见 docs/data-sources.md）
"""
from __future__ import annotations

import json
import os
import subprocess

import pandas as pd

_IFIND_SCRIPT = os.path.join(
    os.path.expanduser("~"), "AppData", "Roaming", "kimi-desktop", "daimon-share",
    "daimon", "runtime", "kimi-code", "home", "plugins", "managed", "ifind",
    "scripts", "ifind_tool.py",
)
GOLDAPI_URL = "https://api.gold-api.com/price/XAU"


def fetch_gld_daily(start_date: str, end_date: str, file_path: str) -> pd.Series:
    """经 iFinD MCP 拉 GLD 日线，返回 close 序列（索引为日期）。"""
    if not os.path.exists(_IFIND_SCRIPT):
        raise RuntimeError(f"iFinD script not found: {_IFIND_SCRIPT}")
    r = subprocess.run(
        ["python", _IFIND_SCRIPT, "call", "--api-name", "ifind_get_price",
         "--params-json", json.dumps({"ticker": "GLD.O", "start_date": start_date,
                                      "end_date": end_date, "file_path": file_path})],
        capture_output=True, text=True, timeout=180,
    )
    if not os.path.exists(file_path):
        raise RuntimeError(f"iFinD GLD.O failed: {(r.stdout + r.stderr)[:300]}")
    df = pd.read_csv(file_path)
    df["date"] = pd.to_datetime(df["time"], format="%Y%m%d")
    return df.set_index("date")["close"].sort_index()


def fetch_spot(timeout: int = 15) -> dict:
    """gold-api.com 免 key 现货价（手工演练阶段的现价通道）。"""
    out = subprocess.run(["curl", "-sS", "--max-time", str(timeout), GOLDAPI_URL],
                         capture_output=True, timeout=timeout + 10)
    if out.returncode != 0:
        raise RuntimeError(f"gold-api failed: {out.stderr.decode(errors='replace')[:200]}")
    return json.loads(out.stdout.decode("utf-8", errors="replace"))
