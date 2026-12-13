# Before vs After: Hasil Perbandingan k6

Sumber: `reports/*-before.summary.json` vs `reports/*-after.summary.json`.
Δ negatif pada latensi/error = lebih baik; Δ positif pada RPS/iterasi = lebih baik.

## Load Test (100 VUs)

| Metric | Before | After | Δ |
|---|---:|---:|---:|
| **Quality gate (SLA)** | ❌ FAILED | ✅ PASSED | |
| Throughput (RPS) | 30.80 | 37.06 | +20.3% ✅ |
| Total requests | 13074 | 15714 | +20.2% ✅ |
| Iterations started (incl. aborted) | 4358 | 5238 | +20.2% ✅ |
| Latency avg (ms) | 426.1 | 23.1 | -94.6% ✅ |
| Latency median (ms) | 287.6 | 21.8 | -92.4% ✅ |
| Latency p90 (ms) | 959.9 | 34.3 | -96.4% ✅ |
| Latency p95 (ms) | 1334.9 | 38.4 | -97.1% ✅ |
| Latency p99 (ms) | 2335.3 | 48.2 | -97.9% ✅ |
| Latency p95, successful only (ms) | 1334.9 | 38.4 | -97.1% ✅ |
| Latency max (ms) | 5286.1 | 90.0 | -98.3% ✅ |
| POST /login p95 (ms) | 860.4 | 33.8 | -96.1% ✅ |
| GET /products p95 (ms) | 914.2 | 35.5 | -96.1% ✅ |
| POST /checkout p95 (ms) | 1934.6 | 42.8 | -97.8% ✅ |
| Error rate (%) | 0.00 | 0.00 | - |
| Checks pass rate (%) | 100.00 | 100.00 | +0.0% ➖ |
| Business errors | 0 | 0 | - |

## Spike Test (500 VUs, Flash Sale)

| Metric | Before | After | Δ |
|---|---:|---:|---:|
| **Quality gate (SLA)** | ❌ FAILED | ❌ FAILED | |
| Throughput (RPS) | 79.66 | 89.95 | +12.9% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| Total requests | 14665 | 16662 | +13.6% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| Iterations started (incl. aborted) | 11922 | 5554 | -53.4% ❌ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| Latency avg (ms) | 607.5 | 298.7 | -50.8% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| Latency median (ms) | 0.0 | 275.5 | n/a |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| Latency p90 (ms) | 1608.0 | 588.5 | -63.4% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| Latency p95 (ms) | 2771.5 | 760.5 | -72.6% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| Latency p99 (ms) | 10000.1 | 918.9 | -90.8% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| Latency p95, successful only (ms) | 2970.1 | 760.5 | -74.4% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| Latency max (ms) | 10002.6 | 1187.4 | -88.1% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| POST /login p95 (ms) | 1360.7 | 482.0 | -64.6% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| GET /products p95 (ms) | 1551.0 | 544.5 | -64.9% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| POST /checkout p95 (ms) | 3252.8 | 876.0 | -73.1% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| Error rate (%) | 72.16 | 0.00 | -100.0% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| Checks pass rate (%) | 33.97 | 100.00 | +194.4% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
| Business errors | 10582 | 0 | -100.0% ✅ |

> **Catatan:** pada *before*, 10.582 dari 11.943 percobaan login gagal sehingga iterasi berhenti lebih awal; hanya 1.361 perjalanan penuh yang selesai (after: 5.554). Latensi 'All requests', median, dan p95 `/login` pada *before* tercemar request gagal berdurasi 0 ms, jadi gunakan baris *successful only*.
