/**
 * summary-report.js - Custom handleSummary(): ekspor ringkasan metrik ke Markdown.
 *
 * Output:
 *   reports/<scenario>-<label>.md            laporan Markdown (di-commit sebagai bukti portofolio)
 *   reports/<scenario>-<label>.summary.json  data summary lengkap (di-ignore Git)
 *
 * Label diatur lewat: k6 run -e REPORT_LABEL=before ...  (default: "local")
 */

const ENDPOINT_ROWS = [
  { label: "POST /login", key: "http_req_duration{endpoint:login}" },
  { label: "GET /products", key: "http_req_duration{endpoint:products}" },
  { label: "POST /checkout", key: "http_req_duration{endpoint:checkout}" },
];

// Kompatibel dengan format lama (metric.values.x) dan baru (metric.x)
function vals(metric) {
  if (!metric) return null;
  return metric.values ? metric.values : metric;
}

function num(v) {
  return typeof v === "number" && isFinite(v) ? v : null;
}

function fmt(v, digits) {
  const n = num(v);
  return n === null ? "n/a" : n.toFixed(digits === undefined ? 2 : digits);
}

function pct(v) {
  const n = num(v);
  return n === null ? "n/a" : (n * 100).toFixed(2) + "%";
}

function trendRow(name, metric) {
  const v = vals(metric);
  if (!v) return `| ${name} | n/a | n/a | n/a | n/a | n/a | n/a |`;
  return `| ${name} | ${fmt(v.avg)} | ${fmt(v.med)} | ${fmt(v["p(90)"])} | ${fmt(v["p(95)"])} | ${fmt(v["p(99)"])} | ${fmt(v.max)} |`;
}

function collectThresholds(metrics) {
  const rows = [];
  Object.keys(metrics).forEach((name) => {
    const th = metrics[name].thresholds;
    if (!th) return;
    Object.keys(th).forEach((expr) => {
      const r = th[expr];
      const ok = r && typeof r === "object" ? r.ok : null;
      rows.push({ metric: name, expr: expr, ok: ok });
    });
  });
  return rows;
}

function collectChecks(group, parentPath, out) {
  if (!group) return;
  const path = group.name
    ? parentPath
      ? parentPath + " / " + group.name
      : group.name
    : parentPath;
  const checks = Array.isArray(group.checks)
    ? group.checks
    : Object.values(group.checks || {});
  checks.forEach((c) =>
    out.push({
      group: path || "(root)",
      name: c.name,
      passes: c.passes,
      fails: c.fails,
    }),
  );
  const groups = Array.isArray(group.groups)
    ? group.groups
    : Object.values(group.groups || {});
  groups.forEach((g) => collectChecks(g, path, out));
}

export function buildSummary(data, scenario) {
  const label = String(__ENV.REPORT_LABEL || "local").replace(
    /[^A-Za-z0-9_-]/g,
    "-",
  );
  const target = __ENV.BASE_URL || "http://127.0.0.1:8000";
  const m = data.metrics || {};

  const reqs = vals(m.http_reqs) || {};
  const failed = vals(m.http_req_failed) || {};
  const checksM = vals(m.checks) || {};
  const iters = vals(m.iterations) || {};
  const vusMax = vals(m.vus_max) || {};
  const bizErr = vals(m.business_errors) || {};

  const thresholds = collectThresholds(m);
  const allPassed = thresholds.every((t) => t.ok !== false);
  const durationSec =
    data.state && data.state.testRunDurationMs
      ? data.state.testRunDurationMs / 1000
      : null;

  const L = [];
  L.push(`# k6 Test Report: ${scenario} (${label})`);
  L.push("");
  L.push(
    `**Overall status: ${allPassed ? "✅ PASSED" : "❌ FAILED"}** (quality gate)`,
  );
  L.push("");
  L.push("| Info | Value |");
  L.push("|---|---|");
  L.push(`| Scenario | \`${scenario}\` |`);
  L.push(`| Label | \`${label}\` |`);
  L.push(`| Target | ${target} |`);
  L.push(`| Generated (UTC) | ${new Date().toISOString()} |`);
  L.push(`| Test duration | ${fmt(durationSec, 1)} s |`);
  L.push(
    `| Max VUs | ${fmt(vusMax.max !== undefined ? vusMax.max : vusMax.value, 0)} |`,
  );
  L.push(`| Iterations | ${fmt(iters.count, 0)} |`);
  L.push("");

  L.push("## Key Metrics");
  L.push("");
  L.push("| Metric | Value |");
  L.push("|---|---|");
  L.push(`| Total requests | ${fmt(reqs.count, 0)} |`);
  L.push(`| Throughput (RPS) | ${fmt(reqs.rate)} req/s |`);
  L.push(
    `| Error rate (http_req_failed) | ${pct(failed.rate !== undefined ? failed.rate : failed.value)} |`,
  );
  L.push(
    `| Checks pass rate | ${pct(checksM.rate !== undefined ? checksM.rate : checksM.value)} |`,
  );
  L.push(`| Business errors (custom counter) | ${fmt(bizErr.count, 0)} |`);
  L.push("");

  L.push("## Latency (ms)");
  L.push("");
  L.push("| Scope | Avg | Med | p90 | p95 | p99 | Max |");
  L.push("|---|---|---|---|---|---|---|");
  L.push(trendRow("**All requests**", m.http_req_duration));
  ENDPOINT_ROWS.forEach((e) => {
    if (m[e.key]) L.push(trendRow(e.label, m[e.key]));
  });
  if (m.checkout_duration)
    L.push(trendRow("checkout_duration (custom Trend)", m.checkout_duration));
  L.push("");

  L.push("## Threshold Results (SLA)");
  L.push("");
  L.push("| Metric | Threshold | Status |");
  L.push("|---|---|---|");
  thresholds.forEach((t) => {
    const status =
      t.ok === true ? "✅ PASS" : t.ok === false ? "❌ FAIL" : "❔ n/a";
    L.push(`| \`${t.metric}\` | \`${t.expr}\` | ${status} |`);
  });
  L.push("");

  const checks = [];
  collectChecks(data.root_group, "", checks);
  if (checks.length > 0) {
    L.push("## Functional Checks");
    L.push("");
    L.push("| Group | Check | Passes | Fails |");
    L.push("|---|---|---|---|");
    checks.forEach((c) =>
      L.push(`| ${c.group} | ${c.name} | ${c.passes} | ${c.fails} |`),
    );
    L.push("");
  }

  const md = L.join("\n");
  const base = `reports/${scenario}-${label}`;
  const out = { stdout: "\n" + md + "\n" };
  out[`${base}.md`] = md;
  out[`${base}.summary.json`] = JSON.stringify(data, null, 2);
  return out;
}
