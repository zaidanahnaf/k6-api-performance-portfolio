"""
compare_reports.py - Bandingkan hasil k6 BEFORE vs AFTER -> reports/comparison.md

Input : reports/<scenario>-before.summary.json  &  reports/<scenario>-after.summary.json
Output: reports/comparison.md
Pemakaian (dari root proyek):  python scripts/compare_reports.py
"""
import json
from pathlib import Path

REPORTS = Path(__file__).resolve().parent.parent / "reports"
SCENARIOS = [("load-test", "Load Test (100 VUs)"), ("spike-test", "Spike Test (500 VUs, Flash Sale)")]

# (label, metric, field(s), lebih-kecil-lebih-baik, format)
ROWS = [
    ("Throughput (RPS)", "http_reqs", ("rate",), False, "{:.2f}"),
    ("Total requests", "http_reqs", ("count",), False, "{:.0f}"),
    ("Iterations started (incl. aborted)", "iterations", ("count",), False, "{:.0f}"),
    ("Latency avg (ms)", "http_req_duration", ("avg",), True, "{:.1f}"),
    ("Latency median (ms)", "http_req_duration", ("med",), True, "{:.1f}"),
    ("Latency p90 (ms)", "http_req_duration", ("p(90)",), True, "{:.1f}"),
    ("Latency p95 (ms)", "http_req_duration", ("p(95)",), True, "{:.1f}"),
    ("Latency p99 (ms)", "http_req_duration", ("p(99)",), True, "{:.1f}"),
    ("Latency p95, successful only (ms)", "http_req_duration{expected_response:true}", ("p(95)",), True, "{:.1f}"),
    ("Latency max (ms)", "http_req_duration", ("max",), True, "{:.1f}"),
    ("POST /login p95 (ms)", "http_req_duration{endpoint:login}", ("p(95)",), True, "{:.1f}"),
    ("GET /products p95 (ms)", "http_req_duration{endpoint:products}", ("p(95)",), True, "{:.1f}"),
    ("POST /checkout p95 (ms)", "http_req_duration{endpoint:checkout}", ("p(95)",), True, "{:.1f}"),
    ("Error rate (%)", "http_req_failed", ("rate", "value"), True, "pct"),
    ("Checks pass rate (%)", "checks", ("rate", "value"), False, "pct"),
    ("Business errors", "business_errors", ("count",), True, "{:.0f}"),
]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def metric_values(data, name):
    m = (data.get("metrics") or {}).get(name)
    if not m:
        return {}
    return m.get("values", m)  # format lama (.values) & baru (datar)


def get(data, name, fields):
    vals = metric_values(data, name)
    for f in fields:
        if isinstance(vals.get(f), (int, float)):
            return vals[f]
    return None


def gate_status(data):
    ok = True
    for m in (data.get("metrics") or {}).values():
        for res in (m.get("thresholds") or {}).values():
            passed = res.get("ok") if isinstance(res, dict) else res
            if passed is False:
                ok = False
    return "PASSED" if ok else "FAILED"


def fmt(v, f):
    if v is None:
        return "n/a"
    return f"{v * 100:.2f}" if f == "pct" else f.format(v)


def delta(b, a, lower_better):
    if b is None or a is None:
        return "n/a"
    if b == 0:
        return "-" if a == 0 else "n/a"
    pct = (a - b) / b * 100
    improved = pct < -1 if lower_better else pct > 1
    worse = pct > 1 if lower_better else pct < -1
    return f"{pct:+.1f}% {'✅' if improved else '❌' if worse else '➖'}"


def main():
    out = ["# Before vs After: Hasil Perbandingan k6", "",
           "Sumber: `reports/*-before.summary.json` vs `reports/*-after.summary.json`.",
           "Δ negatif pada latensi/error = lebih baik; Δ positif pada RPS/iterasi = lebih baik.", ""]
    for key, title in SCENARIOS:
        before = load(REPORTS / f"{key}-before.summary.json")
        after = load(REPORTS / f"{key}-after.summary.json")
        if not before or not after:
            print(f"[skip] {key}: file before/after belum lengkap")
            continue
        out += [f"## {title}", "", "| Metric | Before | After | Δ |", "|---|---:|---:|---:|"]
        out.append(f"| **Quality gate (SLA)** | {'✅' if gate_status(before) == 'PASSED' else '❌'} {gate_status(before)} "
                   f"| {'✅' if gate_status(after) == 'PASSED' else '❌'} {gate_status(after)} | |")
        for label, metric, fields, lower, f in ROWS:
            b, a = get(before, metric, fields), get(after, metric, fields)
            out.append(f"| {label} | {fmt(b, f)} | {fmt(a, f)} | {delta(b, a, lower)} |")
            if key == "spike-test":
                out += ["", "> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; "
                    "hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` "
                    "pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*."]
        out.append("")
    text = "\n".join(out)
    (REPORTS / "comparison.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()