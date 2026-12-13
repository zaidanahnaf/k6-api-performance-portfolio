# k6 Test Report: spike-test (before)

**Overall status: ❌ FAILED** (quality gate)

| Info | Value |
|---|---|
| Scenario | `spike-test` |
| Label | `before` |
| Target | http://127.0.0.1:8000 |
| Generated (UTC) | 2026-12-13T22:46:19.290Z |
| Test duration | 184.1 s |
| Max VUs | 500 |
| Iterations | 11922 |

## Key Metrics

| Metric | Value |
|---|---|
| Total requests | 14665 |
| Throughput (RPS) | 79.66 req/s |
| Error rate (http_req_failed) | 72.16% |
| Checks pass rate | 33.97% |
| Business errors (custom counter) | 10582 |

## Latency (ms)

| Scope | Avg | Med | p90 | p95 | p99 | Max |
|---|---|---|---|---|---|---|
| **All requests** | 607.52 | 0.00 | 1607.99 | 2771.47 | 10000.11 | 10002.60 |
| POST /login | 405.20 | 0.00 | 1018.40 | 1360.70 | 10000.17 | 10002.60 |
| GET /products | 928.52 | 1097.77 | 1448.40 | 1550.99 | 1738.92 | 1973.29 |
| POST /checkout | 2061.91 | 2537.71 | 3041.89 | 3252.76 | 3516.15 | 3738.04 |
| checkout_duration (custom Trend) | 2061.91 | 2537.71 | 3041.89 | 3252.76 | 3516.15 | 3738.04 |

## Threshold Results (SLA)

| Metric | Threshold | Status |
|---|---|---|
| `http_req_duration{endpoint:products}` | `p(95)<500` | ❌ FAIL |
| `checkout_duration` | `p(95)<500` | ❌ FAIL |
| `http_req_duration{expected_response:true}` | `p(95)<500` | ❌ FAIL |
| `checks` | `rate>0.99` | ❌ FAIL |
| `business_errors` | `count<=100` | ❌ FAIL |
| `http_req_duration{endpoint:login}` | `p(95)<500` | ❌ FAIL |
| `http_req_failed` | `rate<0.05` | ❌ FAIL |
| `http_req_duration{endpoint:checkout}` | `p(95)<500` | ❌ FAIL |

## Functional Checks

| Group | Check | Passes | Fails |
|---|---|---|---|
| 01_login | login: status is 200 | 1361 | 10582 |
| 01_login | login: has access_token | 1361 | 10582 |
| 02_search_products | products: status is 200 | 1361 | 0 |
| 02_search_products | products: items not empty | 1361 | 0 |
| 02_search_products | products: total is number | 1361 | 0 |
| 03_checkout | checkout: status is 201 | 1361 | 0 |
| 03_checkout | checkout: has order_id | 1361 | 0 |
| 03_checkout | checkout: status is PAID | 1361 | 0 |
