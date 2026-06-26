#!/usr/bin/env python3
"""HTTP performance run for python-trading-bot; writes stats to Excel."""

from __future__ import annotations

import argparse
import json
import os
import statistics
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Tuple

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


@dataclass
class Sample:
    scenario: str
    endpoint: str
    method: str
    concurrency: int
    iteration: int
    status_code: int
    latency_ms: float
    ok: bool
    error: str = ""
    bytes_read: int = 0


def percentile(sorted_vals: List[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    if f == c:
        return sorted_vals[f]
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def one_request(
    url: str,
    method: str,
    body: Optional[bytes],
    headers: dict,
    timeout: float,
) -> Tuple[int, float, int, str]:
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
            elapsed = (time.perf_counter() - t0) * 1000.0
            return int(resp.status), elapsed, len(data), ""
    except urllib.error.HTTPError as e:
        try:
            data = e.read()
            nbytes = len(data)
        except Exception:
            nbytes = 0
        elapsed = (time.perf_counter() - t0) * 1000.0
        return int(e.code), elapsed, nbytes, f"HTTPError {e.code}"
    except Exception as e:
        elapsed = (time.perf_counter() - t0) * 1000.0
        return 0, elapsed, 0, type(e).__name__ + ": " + str(e)[:120]


def run_scenario(
    name: str,
    base_url: str,
    path: str,
    method: str,
    body: Optional[bytes],
    headers: dict,
    requests_n: int,
    concurrency: int,
    timeout: float,
) -> List[Sample]:
    url = base_url.rstrip("/") + path
    samples: List[Sample] = []

    def worker(i: int) -> Sample:
        status, latency_ms, nbytes, err = one_request(url, method, body, headers, timeout)
        # Treat 2xx/3xx and known app responses (204, 500 IP gate, 501 method) as "completed"
        ok = status in (200, 201, 204, 301, 302, 500, 501)
        return Sample(
            scenario=name,
            endpoint=path,
            method=method,
            concurrency=concurrency,
            iteration=i,
            status_code=status,
            latency_ms=latency_ms,
            ok=ok and not err.startswith("URLError") and status != 0,
            error=err,
            bytes_read=nbytes,
        )

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = [pool.submit(worker, i + 1) for i in range(requests_n)]
        for fut in as_completed(futures):
            samples.append(fut.result())

    samples.sort(key=lambda s: s.iteration)
    return samples


def summarize(samples: List[Sample]) -> dict:
    lat = sorted(s.latency_ms for s in samples)
    oks = [s for s in samples if s.ok]
    errs = [s for s in samples if not s.ok]
    total_bytes = sum(s.bytes_read for s in samples)
    wall = max((s.latency_ms for s in samples), default=0)  # underestimate; use scenario wall below
    status_counts = {}
    for s in samples:
        status_counts[str(s.status_code)] = status_counts.get(str(s.status_code), 0) + 1
    return {
        "scenario": samples[0].scenario if samples else "",
        "endpoint": samples[0].endpoint if samples else "",
        "method": samples[0].method if samples else "",
        "concurrency": samples[0].concurrency if samples else 0,
        "requests": len(samples),
        "success": len(oks),
        "errors": len(errs),
        "success_rate_pct": (len(oks) / len(samples) * 100.0) if samples else 0.0,
        "latency_min_ms": lat[0] if lat else 0.0,
        "latency_mean_ms": statistics.fmean(lat) if lat else 0.0,
        "latency_median_ms": statistics.median(lat) if lat else 0.0,
        "latency_p95_ms": percentile(lat, 95),
        "latency_p99_ms": percentile(lat, 99),
        "latency_max_ms": lat[-1] if lat else 0.0,
        "latency_stdev_ms": statistics.stdev(lat) if len(lat) > 1 else 0.0,
        "total_bytes": total_bytes,
        "status_counts_json": json.dumps(status_counts, sort_keys=True),
    }


def style_header(ws, row: int, cols: int):
    fill = PatternFill("solid", fgColor="1F4E79")
    font = Font(name="Arial", bold=True, color="FFFFFF", size=11)
    thin = Border(
        left=Side(style="thin", color="B0B0B0"),
        right=Side(style="thin", color="B0B0B0"),
        top=Side(style="thin", color="B0B0B0"),
        bottom=Side(style="thin", color="B0B0B0"),
    )
    for c in range(1, cols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin


def autosize(ws, min_w=10, max_w=42):
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        width = min_w
        for cell in col:
            if cell.value is None:
                continue
            width = max(width, min(max_w, len(str(cell.value)) + 2))
        ws.column_dimensions[letter].width = width


def write_excel(
    path: Path,
    meta: dict,
    summaries: List[dict],
    samples: List[Sample],
    scenario_walls: dict,
):
    wb = Workbook()
    font = Font(name="Arial", size=10)
    title_font = Font(name="Arial", size=14, bold=True, color="1F4E79")
    section_font = Font(name="Arial", size=11, bold=True)
    blue_font = Font(name="Arial", size=10, color="0000FF")
    thin = Border(
        left=Side(style="thin", color="D0D0D0"),
        right=Side(style="thin", color="D0D0D0"),
        top=Side(style="thin", color="D0D0D0"),
        bottom=Side(style="thin", color="D0D0D0"),
    )
    yellow = PatternFill("solid", fgColor="FFF2CC")
    light = PatternFill("solid", fgColor="D6EAF8")

    # --- Summary sheet ---
    ws = wb.active
    ws.title = "Summary"
    ws["A1"] = "Python Trading Bot — Performance Run"
    ws["A1"].font = title_font
    ws.merge_cells("A1:F1")

    meta_rows = [
        ("Run timestamp (UTC)", meta["timestamp_utc"]),
        ("Base URL", meta["base_url"]),
        ("Target image / host", meta["target"]),
        ("Total requests (all scenarios)", meta["total_requests"]),
        ("Warmup requests", meta["warmup"]),
        ("Timeout (s)", meta["timeout"]),
        ("Client", meta["client"]),
        ("Notes", meta["notes"]),
    ]
    ws["A3"] = "Run metadata"
    ws["A3"].font = section_font
    for i, (k, v) in enumerate(meta_rows, start=4):
        ws.cell(row=i, column=1, value=k).font = Font(name="Arial", bold=True, size=10)
        cell = ws.cell(row=i, column=2, value=v)
        cell.font = blue_font
        cell.fill = yellow

    headers = [
        "Scenario",
        "Endpoint",
        "Method",
        "Concurrency",
        "Requests",
        "Success",
        "Errors",
        "Success rate %",
        "Wall time s",
        "Throughput req/s",
        "Min ms",
        "Mean ms",
        "Median ms",
        "P95 ms",
        "P99 ms",
        "Max ms",
        "Stdev ms",
        "Total bytes",
        "Status counts",
    ]
    start = 14
    ws.cell(row=start - 1, column=1, value="Scenario aggregates (formulas derive rates from counts)").font = section_font
    for col, h in enumerate(headers, start=1):
        ws.cell(row=start, column=col, value=h)
    style_header(ws, start, len(headers))

    for r, s in enumerate(summaries, start=start + 1):
        wall = scenario_walls.get(s["scenario"], 0.0)
        row_vals = [
            s["scenario"],
            s["endpoint"],
            s["method"],
            s["concurrency"],
            s["requests"],
            s["success"],
            s["errors"],
            None,  # formula success rate
            wall,
            None,  # formula throughput
            s["latency_min_ms"],
            s["latency_mean_ms"],
            s["latency_median_ms"],
            s["latency_p95_ms"],
            s["latency_p99_ms"],
            s["latency_max_ms"],
            s["latency_stdev_ms"],
            s["total_bytes"],
            s["status_counts_json"],
        ]
        for c, val in enumerate(row_vals, start=1):
            cell = ws.cell(row=r, column=c, value=val)
            cell.font = font
            cell.border = thin
            if c in (11, 12, 13, 14, 15, 16, 17):
                cell.number_format = "0.00"
            if c == 9:
                cell.number_format = "0.000"
            if c == 18:
                cell.number_format = "#,##0"
        # Success rate = Success / Requests
        ws.cell(row=r, column=8, value=f"=IF(E{r}=0,0,F{r}/E{r})")
        ws.cell(row=r, column=8).number_format = "0.0%"
        ws.cell(row=r, column=8).font = font
        ws.cell(row=r, column=8).border = thin
        # Throughput = Requests / Wall time
        ws.cell(row=r, column=10, value=f"=IF(I{r}=0,0,E{r}/I{r})")
        ws.cell(row=r, column=10).number_format = "0.00"
        ws.cell(row=r, column=10).font = font
        ws.cell(row=r, column=10).border = thin

    end_row = start + len(summaries)
    # Totals row with formulas
    tot = end_row + 1
    ws.cell(row=tot, column=1, value="TOTAL / OVERALL").font = Font(name="Arial", bold=True, size=10)
    ws.cell(row=tot, column=5, value=f"=SUM(E{start+1}:E{end_row})").font = Font(name="Arial", bold=True)
    ws.cell(row=tot, column=6, value=f"=SUM(F{start+1}:F{end_row})").font = Font(name="Arial", bold=True)
    ws.cell(row=tot, column=7, value=f"=SUM(G{start+1}:G{end_row})").font = Font(name="Arial", bold=True)
    ws.cell(row=tot, column=8, value=f"=IF(E{tot}=0,0,F{tot}/E{tot})")
    ws.cell(row=tot, column=8).number_format = "0.0%"
    for c in range(1, 20):
        ws.cell(row=tot, column=c).fill = light
        ws.cell(row=tot, column=c).border = thin

    # Latency chart data block
    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.title = "Latency percentiles by scenario (ms)"
    chart.y_axis.title = "Milliseconds"
    chart.x_axis.title = "Scenario"
    data_ref = Reference(ws, min_col=12, max_col=15, min_row=start, max_row=end_row)
    cats = Reference(ws, min_col=1, min_row=start + 1, max_row=end_row)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats)
    chart.shape = 4
    chart.width = 18
    chart.height = 10
    ws.add_chart(chart, "A" + str(tot + 3))

    thr_chart = BarChart()
    thr_chart.type = "col"
    thr_chart.title = "Throughput (req/s) — after formula recalc"
    thr_chart.y_axis.title = "req/s"
    # Use mean latency inverse isn't throughput; chart wall-based throughput after recalc
    # We'll add a helper column snapshot of computed throughput as values for chart stability
    # Place computed throughput values in column V for chart (values, not only formulas)
    ws.cell(row=start, column=22, value="Throughput chart (req/s)")
    for r, s in enumerate(summaries, start=start + 1):
        wall = scenario_walls.get(s["scenario"], 0.0)
        tput = (s["requests"] / wall) if wall > 0 else 0.0
        ws.cell(row=r, column=22, value=tput).number_format = "0.00"
    tref = Reference(ws, min_col=22, min_row=start, max_row=end_row)
    thr_chart.add_data(tref, titles_from_data=True)
    thr_chart.set_categories(cats)
    thr_chart.width = 14
    thr_chart.height = 10
    ws.add_chart(thr_chart, "J" + str(tot + 3))

    autosize(ws)
    ws.freeze_panes = "A15"
    ws.row_dimensions[start].height = 30

    # --- Raw samples ---
    raw = wb.create_sheet("Raw Samples")
    raw_headers = [
        "Scenario",
        "Endpoint",
        "Method",
        "Concurrency",
        "Iteration",
        "Status",
        "Latency ms",
        "OK",
        "Bytes",
        "Error",
    ]
    for c, h in enumerate(raw_headers, start=1):
        raw.cell(row=1, column=c, value=h)
    style_header(raw, 1, len(raw_headers))
    for i, s in enumerate(samples, start=2):
        vals = [
            s.scenario,
            s.endpoint,
            s.method,
            s.concurrency,
            s.iteration,
            s.status_code,
            s.latency_ms,
            1 if s.ok else 0,
            s.bytes_read,
            s.error,
        ]
        for c, v in enumerate(vals, start=1):
            cell = raw.cell(row=i, column=c, value=v)
            cell.font = font
            cell.border = thin
            if c == 7:
                cell.number_format = "0.000"
    last_raw = 1 + len(samples)
    # Per-scenario pivot-ish stats with formulas on filtered ranges is hard; add overall stats block
    stats_row = last_raw + 3
    raw.cell(row=stats_row, column=1, value="All-sample latency stats (formulas)").font = section_font
    raw.cell(row=stats_row + 1, column=1, value="Count")
    raw.cell(row=stats_row + 1, column=2, value=f"=COUNTA(G2:G{last_raw})")
    raw.cell(row=stats_row + 2, column=1, value="Mean ms")
    raw.cell(row=stats_row + 2, column=2, value=f"=AVERAGE(G2:G{last_raw})")
    raw.cell(row=stats_row + 2, column=2).number_format = "0.00"
    raw.cell(row=stats_row + 3, column=1, value="Median ms")
    raw.cell(row=stats_row + 3, column=2, value=f"=MEDIAN(G2:G{last_raw})")
    raw.cell(row=stats_row + 3, column=2).number_format = "0.00"
    raw.cell(row=stats_row + 4, column=1, value="Min ms")
    raw.cell(row=stats_row + 4, column=2, value=f"=MIN(G2:G{last_raw})")
    raw.cell(row=stats_row + 4, column=2).number_format = "0.00"
    raw.cell(row=stats_row + 5, column=1, value="Max ms")
    raw.cell(row=stats_row + 5, column=2, value=f"=MAX(G2:G{last_raw})")
    raw.cell(row=stats_row + 5, column=2).number_format = "0.00"
    raw.cell(row=stats_row + 6, column=1, value="Stdev ms")
    raw.cell(row=stats_row + 6, column=2, value=f"=STDEV.S(G2:G{last_raw})")
    raw.cell(row=stats_row + 6, column=2).number_format = "0.00"
    raw.cell(row=stats_row + 7, column=1, value="Success count")
    raw.cell(row=stats_row + 7, column=2, value=f"=SUM(H2:H{last_raw})")
    autosize(raw)
    raw.freeze_panes = "A2"

    # Line chart of first scenario latencies if enough points
    line = LineChart()
    line.title = "Latency per request (all samples, ms)"
    line.style = 10
    line.y_axis.title = "ms"
    line.x_axis.title = "Sample index"
    # Cap chart series to avoid huge charts — use first 500 points via reference still ok
    max_chart_row = min(last_raw, 501)
    lref = Reference(raw, min_col=7, min_row=1, max_row=max_chart_row)
    line.add_data(lref, titles_from_data=True)
    line.width = 18
    line.height = 10
    raw.add_chart(line, "L2")

    # --- Environment sheet ---
    env = wb.create_sheet("Environment")
    env["A1"] = "Environment & methodology"
    env["A1"].font = title_font
    lines = [
        ("Application", "Django trading bot (gunicorn in Docker)"),
        ("Primary health endpoint", "GET /admin/login/"),
        ("Webhook endpoint", "POST /api/alert (non-TradingView IP typically returns 500 — still timed)"),
        ("Success definition", "HTTP status in {200,201,204,301,302,500,501} and transport completed"),
        ("Latency", "Client-side wall clock per request (ms), includes network + app"),
        ("Throughput", "Scenario request count / scenario wall-clock seconds"),
        ("Concurrency model", "ThreadPoolExecutor client-side concurrent requests"),
        ("Database mode", "SQLite fallback inside container when DB_USER unset"),
        ("Warmup", "Sequential requests discarded before timed scenarios"),
        ("Excel formulas", "Success rate and throughput on Summary; aggregate stats on Raw Samples"),
    ]
    env["A3"] = "Key"
    env["B3"] = "Value"
    style_header(env, 3, 2)
    for i, (k, v) in enumerate(lines, start=4):
        env.cell(row=i, column=1, value=k).font = Font(name="Arial", bold=True, size=10)
        env.cell(row=i, column=2, value=v).font = font
    autosize(env)

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def main():
    parser = argparse.ArgumentParser(description="Perf run → Excel")
    parser.add_argument("--base-url", default=os.getenv("PERF_BASE_URL", "http://127.0.0.1:18080"))
    parser.add_argument("--output", default="perf/perf_results.xlsx")
    parser.add_argument("--warmup", type=int, default=5)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--target-label", default="docker:python-trading-bot:local")
    args = parser.parse_args()

    base = args.base_url
    headers_get = {"User-Agent": "python-trading-bot-perf/1.0", "Accept": "text/html,*/*"}
    alert_body = json.dumps(
        {
            "type": "LONG",
            "close_price": 65000.5,
            "high_price": 65100.0,
            "low_price": 64800.0,
            "open_price": 64900.0,
        }
    ).encode("utf-8")
    headers_post = {
        "User-Agent": "python-trading-bot-perf/1.0",
        "Content-Type": "application/json",
        "Accept": "application/json,*/*",
    }

    # Warmup
    for _ in range(args.warmup):
        one_request(base.rstrip("/") + "/admin/login/", "GET", None, headers_get, args.timeout)

    scenarios = [
        ("admin_login_c1_n50", "/admin/login/", "GET", None, headers_get, 50, 1),
        ("admin_login_c5_n100", "/admin/login/", "GET", None, headers_get, 100, 5),
        ("admin_login_c10_n200", "/admin/login/", "GET", None, headers_get, 200, 10),
        ("admin_login_c20_n200", "/admin/login/", "GET", None, headers_get, 200, 20),
        ("api_alert_c1_n30", "/api/alert", "POST", alert_body, headers_post, 30, 1),
        ("api_alert_c5_n50", "/api/alert", "POST", alert_body, headers_post, 50, 5),
        ("static_admin_css_c5_n50", "/static/admin/css/base.css", "GET", None, headers_get, 50, 5),
    ]

    all_samples: List[Sample] = []
    summaries: List[dict] = []
    walls = {}

    for name, path, method, body, headers, n, conc in scenarios:
        print(f"Running {name} ...", flush=True)
        t0 = time.perf_counter()
        samples = run_scenario(name, base, path, method, body, headers, n, conc, args.timeout)
        wall = time.perf_counter() - t0
        walls[name] = wall
        all_samples.extend(samples)
        summaries.append(summarize(samples))
        s = summaries[-1]
        print(
            f"  wall={wall:.2f}s mean={s['latency_mean_ms']:.1f}ms "
            f"p95={s['latency_p95_ms']:.1f}ms ok={s['success']}/{s['requests']}",
            flush=True,
        )

    meta = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "base_url": base,
        "target": args.target_label,
        "total_requests": len(all_samples),
        "warmup": args.warmup,
        "timeout": args.timeout,
        "client": "scripts/perf_run.py (urllib + ThreadPoolExecutor)",
        "notes": "POST /api/alert from non-TradingView IP returns 500 by design; counted as completed transport.",
    }

    out = Path(args.output)
    write_excel(out, meta, summaries, all_samples, walls)
    print(f"Wrote {out.resolve()}", flush=True)

    # Also dump JSON sidecar for CI
    sidecar = out.with_suffix(".json")
    sidecar.write_text(
        json.dumps({"meta": meta, "summaries": summaries, "walls": walls}, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {sidecar.resolve()}", flush=True)


if __name__ == "__main__":
    main()
