# k6 Test Report: spike-test (after)

**Overall status: ❌ FAILED** (quality gate)

| Info | Value |
|---|---|
| Scenario | `spike-test` |
| Label | `after` |
| Target | http://127.0.0.1:8000 |
| Generated (UTC) | 2026-12-13T23:10:52.046Z |
| Test duration | 185.2 s |
| Max VUs | 500 |
| Iterations | 5554 |

## Key Metrics

| Metric | Value |
|---|---|
| Total requests | 16662 |
| Throughput (RPS) | 89.95 req/s |
| Error rate (http_req_failed) | 0.00% |
| Checks pass rate | 100.00% |
| Business errors (custom counter) | 0 |

## Latency (ms)

| Scope | Avg | Med | p90 | p95 | p99 | Max |
|---|---|---|---|---|---|---|
| **All requests** | 298.70 | 275.53 | 588.46 | 760.47 | 918.86 | 1187.37 |
| POST /login | 224.21 | 225.46 | 442.05 | 482.03 | 538.35 | 646.90 |
| GET /products | 279.97 | 286.75 | 508.18 | 544.49 | 597.50 | 678.91 |
| POST /checkout | 391.92 | 386.61 | 814.81 | 876.02 | 1005.91 | 1187.37 |
| checkout_duration (custom Trend) | 391.92 | 386.61 | 814.81 | 876.02 | 1005.91 | 1187.37 |

## Threshold Results (SLA)

| Metric | Threshold | Status |
|---|---|---|
| `checks` | `rate>0.99` | ✅ PASS |
| `checkout_duration` | `p(95)<500` | ❌ FAIL |
| `http_req_duration{endpoint:products}` | `p(95)<500` | ❌ FAIL |
| `http_req_duration{endpoint:checkout}` | `p(95)<500` | ❌ FAIL |
| `business_errors` | `count<=100` | ✅ PASS |
| `http_req_duration{endpoint:login}` | `p(95)<500` | ✅ PASS |
| `http_req_failed` | `rate<0.05` | ✅ PASS |
| `http_req_duration{expected_response:true}` | `p(95)<500` | ❌ FAIL |

## Functional Checks

| Group | Check | Passes | Fails |
|---|---|---|---|
| 01_login | login: status is 200 | 5554 | 0 |
| 01_login | login: has access_token | 5554 | 0 |
| 02_search_products | products: status is 200 | 5554 | 0 |
| 02_search_products | products: items not empty | 5554 | 0 |
| 02_search_products | products: total is number | 5554 | 0 |
| 03_checkout | checkout: status is 201 | 5554 | 0 |
| 03_checkout | checkout: has order_id | 5554 | 0 |
| 03_checkout | checkout: status is PAID | 5554 | 0 |
