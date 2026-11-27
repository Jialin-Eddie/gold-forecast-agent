# -*- coding: utf-8 -*-
"""黄金 Agent 免费数据源连通性探测脚本。
逐一尝试抓取各免费权威源的真实数据，落样本到 data/raw/，输出探测报告 data/probe_report.json。
"""
import json
import os
import sys
import time
import urllib.request
import urllib.error

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "data", "raw")
os.makedirs(RAW, exist_ok=True)

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) gold-agent-probe/0.1"}


def probe(name, url, save_as, timeout=8, retries=1):
    """抓取一个 URL，样本落盘，返回结果 dict。"""
    result = {"name": name, "url": url, "ok": False}
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read()
                result["http_status"] = resp.status
                result["bytes"] = len(body)
                # 内容真实性粗检：不能是空、不能是纯错误页
                text = body[:2000].decode("utf-8", errors="replace")
                if len(body) < 100 or "404" in text[:200] and len(body) < 2000:
                    raise ValueError(f"suspicious small body ({len(body)} bytes)")
                if save_as:
                    path = os.path.join(RAW, save_as)
                    with open(path, "wb") as f:
                        f.write(body)
                    result["sample_saved"] = os.path.relpath(path, BASE)
                result["ok"] = True
                result["head"] = text[:300].replace("\r", " ")
                return result
        except Exception as e:  # noqa: BLE001
            last_err = f"{type(e).__name__}: {e}"
            time.sleep(1.5 * (attempt + 1))
    result["error"] = last_err
    return result


SOURCES = [
    # ---- FRED（fredgraph.csv 免 key）----
    ("FRED/DFII10 10Y TIPS实际利率", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFII10", "fred_DFII10.csv"),
    ("FRED/DTWEXBGS 名义广义美元指数", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTWEXBGS", "fred_DTWEXBGS.csv"),
    ("FRED/VIXCLS 标普VIX", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS", "fred_VIXCLS.csv"),
    ("FRED/T5YIFR 5y5y通胀预期", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=T5YIFR", "fred_T5YIFR.csv"),
    ("FRED/DGS10 名义10Y", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10", "fred_DGS10.csv"),
    ("FRED/WALCL 联储资产负债表", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL", "fred_WALCL.csv"),
    # ---- 美国财政部 ----
    ("财政部/日度收益率曲线2026", "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_yield_curve&field_tdr_date_value=2026&page&_format=csv", "treasury_yield_2026.csv"),
    # ---- CFTC COT ----
    ("CFTC/COT disaggregated全品种", "https://www.cftc.gov/dea/newcot/f_disagg.txt", "cftc_disagg.txt"),
    ("CFTC/COT legacy期货", "https://www.cftc.gov/dea/newcot/deafut.txt", "cftc_legacy.txt"),
    # ---- 金价：LBMA已下架FRED后的备选 ----
    ("LBMA官网价格页", "https://www.lbma.org.uk/prices-and-data/precious-metal-prices", None),
    ("Stooq/XAUUSD日线", "https://stooq.com/q/d/l/?s=xauusd&i=d", "stooq_xauusd.csv"),
    ("NasdaqDataLink/LBMA-GOLD", "https://data.nasdaq.com/api/v3/datasets/LBMA/GOLD.csv", "ndl_LBMA_GOLD.csv"),
    # ---- 世界黄金协会 ----
    ("WGC Goldhub ETF流页面", "https://www.gold.org/goldhub/data/gold-etfs-holdings-and-flows", None),
    # ---- SPDR GLD 官方持仓 ----
    ("SPDR/GLD历史持仓CSV", "https://www.spdrgoldshares.com/assets/dynamic/GLD/GLD_US_archive_EN.csv", "spdr_gld_archive.csv"),
    # ---- 世界央行购金：IMF IFS ----
    ("IMF/IFS SDMX(美国黄金储备)", "https://www.imf.org/external/datamapper/api/v1/GXWDG_USD@GOLD", None),
    # ---- 地缘风险指数 ----
    ("GPR日度指数xls", "https://www.matteoiacoviello.com/gpr_files/data_gpr_daily.xls", "gpr_daily.xls"),
    # ---- BIS 有效汇率 ----
    ("BIS/EER API", "https://stats.bis.org/api/v2/data/dataflow/BIS/WS_EER/1.0/D.N.B.US?startPeriod=2026-10&format=csv", None),
    # ---- 上期所沪金日度行情 ----
    ("SHFE/日度行情20261126", "https://www.shfe.com.cn/data/dailydata/kx/kx20261126.dat", "shfe_kx_20261126.dat"),
    # ---- CME 黄金结算价与量（product 437=GC）----
    ("CME/GC结算价", "https://www.cmegroup.com/CmeWS/mvc/Settlements/Futures/Settle/437/FUT?tradeDate=11/25/2026&pageSize=500", "cme_gc_settle.json"),
    # ---- 世界银行 Pink Sheet（月度大宗商品，含金）----
    ("世行/PinkSheet月度xlsx", "https://thedocs.worldbank.org/en/doc/5d903e848db1d1b83e0ec8f744e55570-0350012021/related/CMO-Historical-Data-Monthly.xlsx", "wb_pinksheet_monthly.xlsx"),
]


def main():
    report = []
    for name, url, save in SOURCES:
        print(f"[probe] {name} ...", flush=True)
        r = probe(name, url, save)
        mark = "OK " if r["ok"] else "FAIL"
        print(f"  {mark} {r.get('http_status', r.get('error', ''))}", flush=True)
        report.append(r)
        # 增量保存，中途被杀也能保留结果
        with open(os.path.join(BASE, "data", "probe_report.json"), "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    out = os.path.join(BASE, "data", "probe_report.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    ok = sum(1 for r in report if r["ok"])
    print(f"\n=== {ok}/{len(report)} 个源可达，报告已写入 {out} ===")
    for r in report:
        if not r["ok"]:
            print(f"  FAIL: {r['name']} -> {r.get('error', '')[:120]}")


if __name__ == "__main__":
    sys.exit(main())
