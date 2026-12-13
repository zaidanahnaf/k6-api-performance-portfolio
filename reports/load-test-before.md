# k6 Test Report: load-test (before)

**Overall status: ❌ FAILED** (quality gate)

| Info | Value |
|---|---|
| Scenario | `load-test` |
| Label | `before` |
| Target | http://127.0.0.1:8000 |
| Generated (UTC) | 2026-12-13T22:08:45.471Z |
| Test duration | 424.4 s |
| Max VUs | 100 |
| Iterations | 4358 |

## Key Metrics

| Metric | Value |
|---|---|
| Total requests | 13074 |
| Throughput (RPS) | 30.80 req/s |
| Error rate (http_req_failed) | 0.00% |
| Checks pass rate | 100.00% |
| Business errors (custom counter) | 0 |

## Latency (ms)

| Scope | Avg | Med | p90 | p95 | p99 | Max |
|---|---|---|---|---|---|---|
| **All requests** | 426.06 | 287.56 | 959.88 | 1334.94 | 2335.27 | 5286.10 |
| POST /login | 300.76 | 240.13 | 656.20 | 860.41 | 1341.62 | 3225.23 |
| GET /products | 315.92 | 246.31 | 685.91 | 914.19 | 1436.55 | 3209.26 |
| POST /checkout | 661.48 | 561.66 | 1515.87 | 1934.64 | 2903.82 | 5286.10 |
| checkout_duration (custom Trend) | 661.48 | 561.66 | 1515.87 | 1934.64 | 2903.82 | 5286.10 |

## Threshold Results (SLA)

| Metric | Threshold | Status |
|---|---|---|
| `checks` | `rate>0.99` | ✅ PASS |
| `http_req_duration` | `p(95)<200` | ❌ FAIL |
| `business_errors` | `count<=10` | ✅ PASS |
| `http_req_duration{endpoint:products}` | `p(95)<200` | ❌ FAIL |
| `http_req_failed` | `rate<0.01` | ✅ PASS |
| `http_req_duration{endpoint:login}` | `p(95)<200` | ❌ FAIL |
| `http_req_duration{endpoint:checkout}` | `p(95)<200` | ❌ FAIL |
| `checkout_duration` | `p(95)<200` | ❌ FAIL |

## Functional Checks

| Group | Check | Passes | Fails |
|---|---|---|---|
| 01_login | login: status is 200 | 4358 | 0 |
| 01_login | login: has access_token | 4358 | 0 |
| 02_search_products | products: status is 200 | 4358 | 0 |
| 02_search_products | products: items not empty | 4358 | 0 |
| 02_search_products | products: total is number | 4358 | 0 |
| 03_checkout | checkout: status is 201 | 4358 | 0 |
| 03_checkout | checkout: has order_id | 4358 | 0 |
| 03_checkout | checkout: status is PAID | 4358 | 0 |
