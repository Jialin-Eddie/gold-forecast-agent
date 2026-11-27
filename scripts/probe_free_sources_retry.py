# -*- coding: utf-8 -*-
"""第二遍探测：用 curl 子进程重试第一遍失败的源（urllib 在本机网络环境下不可靠）。
修正个别 URL 后重试，增量合并进 data/probe_report.json。
"""
import json
import os
import subprocess

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "data", "raw")
os.makedirs(RAW, exist_ok=True)

RETRIES = [
    # FRED 全序列（curl 已验证 200）
    ("FRED/DFII10 10Y TIPS实际利率", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFII10", "fred_DFII10.csv"),
    ("FRED/DTWEXBGS 名义广义美元指数", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTWEXBGS", "fred_DTWEXBGS.csv"),
    ("FRED/VIXCLS 标普VIX", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS", "fred_VIXCLS.csv"),
    ("FRED/T5YIFR 5y5y通胀预期", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=T5YIFR", "fred_T5YIFR.csv"),
    ("FRED/DGS10 名义10Y", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10", "fred_DGS10.csv"),
    ("FRED/WALCL 联储资产负债表", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL", "fred_WALCL.csv"),
    ("FRED/BAMLH0A0HYM2 高收益OAS", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAMLH0A0HYM2", "fred_HY_OAS.csv"),
    ("FRED/DTWEXEMEGS 新兴市场美元", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTWEXEMEGS", "fred_DTWEXEMEGS.csv"),
    # 财政部（加浏览器头重试）
    ("财政部/日度收益率曲线2026", "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_yield_curve&field_tdr_date_value=2026&page&_format=csv", "treasury_yield_2026.csv"),
    # CFTC（重试，SSL EOF 可能是偶发）
    ("CFTC/COT disaggregated全品种", "https://www.cftc.gov/dea/newcot/f_disagg.txt", "cftc_disagg.txt"),
    ("CFTC/COT legacy期货", "https://www.cftc.gov/dea/newcot/deafut.txt", "cftc_legacy.txt"),
    # GPR：修正文件名（官网实际文件名）
    ("GPR日度指数xls", "https://www.matteoiacoviello.com/gpr_files/data_gpr_daily.xls", "gpr_daily.xls"),
    ("GPR月度指数xls", "https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls", "gpr_monthly.xls"),
    # 世行 PinkSheet（SSL 问题用 -k）
    ("世行/PinkSheet月度xlsx", "https://thedocs.worldbank.org/en/doc/5d903e848db1d1b83e0ec8f744e55570-0350012021/related/CMO-Historical-Data-Monthly.xlsx", "wb_pinksheet_monthly.xlsx"),
    # IMF datamapper（curl+UA 重试 403）
    ("IMF/Datamapper黄金储备", "https://www.imf.org/external/datamapper/api/v1/GXWDG_USD@GOLD", None),
    # SHFE：换历史数据路径 + referer
    ("SHFE/日度行情新路径", "https://www.shfe.com.cn/data/tradedata/future/dailydata/kx/kx20261126.dat", "shfe_kx_20261126.dat"),
    # CME：带 referer 重试 403
    ("CME/GC结算价", "https://www.cmegroup.com/CmeWS/mvc/Settlements/Futures/Settle/437/FUT?tradeDate=11/25/2026&pageSize=500", "cme_gc_settle.json"),
]


def curl_probe(name, url, save_as):
    out_path = os.path.join(RAW, save_as) if save_as else os.devnull
    cmd = [
        "curl", "-sS", "-L", "--max-time", "20", "-A",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) gold-agent-probe/0.1",
        "-e", "https://www.google.com/",
        "-o", out_path, "-w", "%{http_code}|%{size_download}", url,
    ]
    if "thedocs.worldbank.org" in url:
        cmd.insert(1, "-k")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=40)
    status, size = (r.stdout.strip().split("|") + ["0"])[:2]
    ok = status.startswith("2") and int(size) > 200
    result = {"name": name, "url": url, "ok": ok, "http_status": status, "bytes": int(size)}
    if ok:
        if save_as:
            result["sample_saved"] = os.path.relpath(out_path, BASE)
        with open(out_path, "rb") as f:
            result["head"] = f.read(300).decode("utf-8", errors="replace").replace("\r", " ").replace("\n", " ")
    else:
        result["error"] = (r.stderr or f"HTTP {status}, {size} bytes")[:200]
    return result


def main():
    report_path = os.path.join(BASE, "data", "probe_report.json")
    report = json.load(open(report_path, encoding="utf-8"))
    by_name = {r["name"]: r for r in report}

    for name, url, save in RETRIES:
        print(f"[retry] {name} ...", flush=True)
        r = curl_probe(name, url, save)
        by_name[name] = r
        print(f"  {'OK ' if r['ok'] else 'FAIL'} {r.get('http_status')} {r.get('bytes')}B", flush=True)

    merged = list(by_name.values())
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    ok = sum(1 for r in merged if r["ok"])
    print(f"\n=== 累计 {ok}/{len(merged)} 个源可达 ===")


if __name__ == "__main__":
    main()
