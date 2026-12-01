# -*- coding: utf-8 -*-
"""CFTC 持仓经第三方镜像抓取（cftc.gov 官网被墙，ADR-09）。

镜像数据为 CFTC 公有领域数据。已实测三方镜像（metalcharts / cotdata /
aurumgamma）数字一致。要点：CFTC 周二持仓、周五发布——"可得时间"必须
随数据落库（防前视偏差的基石，ADR-03）。
"""
from __future__ import annotations

import re
import subprocess

# 各镜像页面的管理基金净多数字模式（best-effort：镜像改版需维护）
_PATTERNS = [
    re.compile(r"net long\s*[+\-]?([\d,]+)\s*contracts", re.I),
    re.compile(r"Managed Money[^+\-]*[+\-]?([\d,]+)\s*(?:contracts)?", re.I),
    re.compile(r"net\s*[+\-]?([\d,]+)", re.I),
]


def fetch_cot_mirror(url: str, timeout: int = 20) -> dict:
    """抓取单个镜像页，返回 {managed_money_net, raw_snippet}。"""
    out = subprocess.run(
        ["curl", "-sS", "-L", "--max-time", str(timeout), "-A",
         "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", url],
        capture_output=True, timeout=timeout + 10,
    )
    if out.returncode != 0:
        raise RuntimeError(f"mirror fetch failed: {out.stderr.decode(errors='replace')[:200]}")
    text = out.stdout.decode("utf-8", errors="replace")
    for pat in _PATTERNS:
        m = pat.search(text)
        if m:
            return {"managed_money_net": int(m.group(1).replace(",", "")),
                    "source_url": url, "raw_snippet": text[max(0, m.start() - 80):m.end() + 40]}
    raise RuntimeError(f"mirror {url}: managed-money figure not found (page layout changed?)")
