# k6 Test Report: load-test (after)

**Overall status: ✅ PASSED** (quality gate)

| Info | Value |
|---|---|
| Scenario | `load-test` |
| Label | `after` |
| Target | http://127.0.0.1:8000 |
| Generated (UTC) | 2026-12-13T23:01:45.568Z |
| Test duration | 424.0 s |
| Max VUs | 100 |
| Iterations | 5238 |

## Key Metrics

| Metric | Value |
|---|---|
| Total requests | 15714 |
| Throughput (RPS) | 37.06 req/s |
| Error rate (http_req_failed) | 0.00% |
| Checks pass rate | 100.00% |
| Business errors (custom counter) | 0 |

## Latency (ms)

| Scope | Avg | Med | p90 | p95 | p99 | Max |
|---|---|---|---|---|---|---|
| **All requests** | 23.11 | 21.77 | 34.34 | 38.45 | 48.22 | 90.02 |
| POST /login | 19.61 | 17.33 | 28.47 | 33.79 | 42.28 | 62.92 |
| GET /products | 19.82 | 17.93 | 29.59 | 35.51 | 45.82 | 81.19 |
| POST /checkout | 29.89 | 28.22 | 37.86 | 42.77 | 53.08 | 90.02 |
| checkout_duration (custom Trend) | 29.89 | 28.22 | 37.86 | 42.77 | 53.08 | 90.02 |

## Threshold Results (SLA)

| Metric | Threshold | Status |
|---|---|---|
| `http_req_duration{endpoint:checkout}` | `p(95)<200` | ✅ PASS |
| `checks` | `rate>0.99` | ✅ PASS |
| `http_req_duration{endpoint:login}` | `p(95)<200` | ✅ PASS |
| `checkout_duration` | `p(95)<200` | ✅ PASS |
| `http_req_duration{expected_response:true}` | `p(95)<200` | ✅ PASS |
| `http_req_duration{endpoint:products}` | `p(95)<200` | ✅ PASS |
| `http_req_failed` | `rate<0.01` | ✅ PASS |
| `business_errors` | `count<=10` | ✅ PASS |

## Functional Checks

| Group | Check | Passes | Fails |
|---|---|---|---|
| 01_login | login: status is 200 | 5238 | 0 |
| 01_login | login: has access_token | 5238 | 0 |
| 02_search_products | products: status is 200 | 5238 | 0 |
| 02_search_products | products: items not empty | 5238 | 0 |
| 02_search_products | products: total is number | 5238 | 0 |
| 03_checkout | checkout: status is 201 | 5238 | 0 |
| 03_checkout | checkout: has order_id | 5238 | 0 |
| 03_checkout | checkout: status is PAID | 5238 | 0 |
