<div align="center">

# k6 API Performance Testing Portfolio

**Menemukan, membuktikan, dan memperbaiki bottleneck pada REST API E-Commerce, 100% lewat CLI.**

[![k6 Smoke Test](https://github.com/zaidanahnaf/k6-api-performance-portfolio/actions/workflows/k6-ci.yml/badge.svg)](https://github.com/zaidanahnaf/k6-api-performance-portfolio/actions/workflows/k6-ci.yml)
![k6](https://img.shields.io/badge/Grafana-k6-7D64FF?logo=k6&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)

</div>

---

## Daftar Isi

1. [Executive Summary](#1-executive-summary)
2. [Arsitektur & Tech Stack](#2-arsitektur--tech-stack)
3. [Strategi Pengujian](#3-strategi-pengujian)
4. [Cara Menjalankan](#4-cara-menjalankan)
5. [Studi Kasus: Before vs After](#5-studi-kasus-before-vs-after)
6. [Root Cause Analysis](#6-root-cause-analysis)
7. [Metodologi & Keterbatasan](#7-metodologi--keterbatasan)
8. [Future Work](#8-future-work)
9. [Struktur Proyek](#9-struktur-proyek)

---

## 1. Executive Summary

Proyek ini mensimulasikan siklus kerja Performance Engineer secara utuh:

> **Ukur** → **Temukan bottleneck** → **Buktikan akar masalah** → **Perbaiki** → **Ukur ulang** → **Laporkan secara jujur**

Target tes adalah REST API E-Commerce (Python FastAPI + SQLite, 20.000 produk, 500 user) yang **sengaja dibuat lambat**. Seluruh eksekusi memakai k6 CLI murni, tanpa Docker, Grafana, atau InfluxDB. Laporan hasil tes dihasilkan otomatis ke Markdown lewat `handleSummary()`.

### Hasil utama

| Skenario        | Metrik                                            |     Before |         After |                     Perubahan |
| --------------- | ------------------------------------------------- | ---------: | ------------: | ----------------------------: |
| Load (100 VUs)  | p95 latency                                       | 1.334,9 ms |   **38,4 ms** | **−97,1%** (~35× lebih cepat) |
| Load (100 VUs)  | p95 `/checkout`                                   | 1.934,6 ms |   **42,8 ms** |                        −97,8% |
| Load (100 VUs)  | Quality gate (SLA)                                |  ❌ FAILED | ✅ **PASSED** |                               |
| Spike (500 VUs) | Error rate                                        |     72,16% |     **0,00%** |                      −72 poin |
| Spike (500 VUs) | Login gagal                                       |      88,6% |        **0%** |                               |
| Spike (500 VUs) | Perjalanan user penuh (login → search → checkout) |      1.361 |     **5.554** |                      **4,1×** |
| Spike (500 VUs) | p95 latency (respons sukses)                      | 2.970,1 ms |  **760,5 ms** |                        −74,4% |
| Spike (500 VUs) | Threshold gagal                                   |   8 dari 8 |      4 dari 8 |                       membaik |

### Temuan

1. **Beban normal:** p95 turun dari 1,3 detik menjadi 38 ms dan quality gate berubah dari gagal menjadi lolos, tanpa mengubah perilaku fungsional API.
2. **Flash Sale (500 VUs):** versi awal gagal secara _ketersediaan_. 88,6% percobaan login gagal (koneksi ditolak atau timeout). Versi optimasi melayani semua request tanpa satu pun kegagalan.
3. **Batas yang tersisa:** versi optimasi **belum memenuhi SLA latensi spike** (p95 < 500 ms) pada hardware uji. Analisis penyebabnya ada di [bagian 7](#7-metodologi--keterbatasan).

---

## 2. Arsitektur & Tech Stack

| Layer        | Teknologi                                                                |
| ------------ | ------------------------------------------------------------------------ |
| Load testing | Grafana k6 (CLI), `SharedArray`, custom metrics, `handleSummary()`       |
| Target API   | Python 3.12, FastAPI, Uvicorn (1 worker), SQLite, JWT (PyJWT)            |
| CI           | GitHub Actions (smoke test sebagai quality gate pada setiap push dan PR) |
| Tooling      | Skrip Python untuk query plan dan perbandingan hasil otomatis            |

```mermaid
flowchart LR
    K6["k6 CLI<br/>(Virtual Users)"] -->|HTTP| API["FastAPI + Uvicorn<br/>(1 worker)"]
    API --> DB[("SQLite<br/>20.000 products<br/>500 users")]
    K6 -->|handleSummary| R["reports/*.md<br/>reports/*.summary.json"]
    R --> C["compare_reports.py"]
    C --> CMP["reports/comparison.md"]
```

### User journey yang disimulasikan

```mermaid
sequenceDiagram
    participant U as Virtual User
    participant A as API
    U->>A: POST /login (ambil JWT)
    A-->>U: access_token
    U->>A: GET /products?category&q&sort&page
    A-->>U: daftar produk
    U->>A: POST /checkout (1-3 produk, Bearer token)
    A-->>U: order_id, status PAID
```

### Dua versi API

|                    | `main.py` (Before)                        | `main_optimized.py` (After)                                    |
| ------------------ | ----------------------------------------- | -------------------------------------------------------------- |
| Tujuan             | Bottleneck realistis yang sengaja ditanam | Perbaikan atas bottleneck tersebut                             |
| Endpoint & kontrak | Identik                                   | Identik (kecuali `description` tidak dikirim pada list produk) |
| Konfigurasi        | Uvicorn 1 worker                          | Uvicorn 1 worker (apple-to-apple)                              |

---

## 3. Strategi Pengujian

| Tes       | Profil beban                                                      | Tujuan                                       | SLA                      |
| --------- | ----------------------------------------------------------------- | -------------------------------------------- | ------------------------ |
| **Smoke** | 2 VUs, 30 detik                                                   | Validasi fungsional; berjalan otomatis di CI | p95 < 200 ms, error < 1% |
| **Load**  | Ramp-up 0 → 50 → 100 VUs, ±7 menit                                | Trafik harian normal                         | p95 < 200 ms, error < 1% |
| **Spike** | 20 → 500 VUs dalam 10 detik, bertahan 1 menit, lalu fase recovery | Flash Sale ekstrem                           | p95 < 500 ms, error < 5% |

### Standar kualitas kode k6

| Praktik             | Penerapan                                                                                                     |
| ------------------- | ------------------------------------------------------------------------------------------------------------- |
| Data-driven testing | `SharedArray` memuat 500 kredensial sekali untuk semua VU (hemat memori)                                      |
| Validasi fungsional | `check()` pada setiap langkah (status, token, isi respons)                                                    |
| Quality gate        | `thresholds` global dan per endpoint (tag `endpoint`); k6 keluar dengan **exit code 99** jika SLA dilanggar   |
| Custom metrics      | `Trend` (`checkout_duration`) dan `Counter` (`business_errors`)                                               |
| Pelaporan otomatis  | `handleSummary()` menulis Markdown (RPS, Avg, Med, p90, p95, p99, error rate, status threshold) ke `reports/` |
| Kode DRY            | User journey, thresholds, dan reporter dipakai bersama oleh semua skenario                                    |

---

## 4. Cara Menjalankan

**Prasyarat:** Python 3.10+, [k6](https://grafana.com/docs/k6/latest/set-up/install-k6/), Git.

```bash
# 1. Setup
python -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt

# 2. Seed data (20.000 produk + 500 user; juga menulis k6/data/users.json)
python backend/seed.py
```

**Jalankan API** (pilih salah satu, dari folder `backend/`):

```bash
cd backend
uvicorn main:app           --host 127.0.0.1 --port 8000 --workers 1   # Before (bottleneck)
uvicorn main_optimized:app --host 127.0.0.1 --port 8000 --workers 1   # After (optimasi)
```

**Jalankan tes** (terminal lain, dari root proyek):

```bash
k6 run k6/scenarios/smoke-test.js
k6 run -e REPORT_LABEL=before k6/scenarios/load-test.js
k6 run -e REPORT_LABEL=before k6/scenarios/spike-test.js
```

**Bandingkan hasil:**

```bash
python scripts/explain_plan.py reports/explain-plan-before.txt
python scripts/compare_reports.py     # menghasilkan reports/comparison.md
```

> **Tip reproduksibilitas:** jalankan `python backend/seed.py` sebelum **setiap** run agar data dan stok identik. Hentikan server sebelum seed ulang.

---

## 5. Studi Kasus: Before vs After

**Lingkungan uji:** Intel Core i5-8350U (4 core / 8 thread, 1,7 GHz base), 16 GB RAM, Windows 11 Pro. k6 dan API berjalan di **mesin yang sama**. Uvicorn memakai 1 worker.

### 5.1 Load Test (100 VUs)

| Metric                    |      Before |     After |          Δ |
| ------------------------- | ----------: | --------: | ---------: |
| **Quality gate (SLA)**    |   ❌ FAILED | ✅ PASSED |            |
| Latency avg (ms)          |       426,1 |      23,1 |     −94,6% |
| Latency median (ms)       |       287,6 |      21,8 |     −92,4% |
| Latency p90 (ms)          |       959,9 |      34,3 |     −96,4% |
| **Latency p95 (ms)**      | **1.334,9** |  **38,4** | **−97,1%** |
| Latency p99 (ms)          |     2.335,3 |      48,2 |     −97,9% |
| Latency max (ms)          |     5.286,1 |      90,0 |     −98,3% |
| `POST /login` p95 (ms)    |       860,4 |      33,8 |     −96,1% |
| `GET /products` p95 (ms)  |       914,2 |      35,5 |     −96,1% |
| `POST /checkout` p95 (ms) |     1.934,6 |      42,8 |     −97,8% |
| Error rate                |       0,00% |     0,00% |       sama |
| Checks pass rate          |        100% |      100% |       sama |
| Iterasi selesai           |       4.358 |     5.238 |     +20,2% |

**Pembacaan:** pada beban normal, versi awal tidak error tetapi lambat, dan semua endpoint melambat bersamaan. Itu ciri event loop yang jenuh. Setelah optimasi, latensi turun lebih dari 90% di seluruh endpoint dan distribusinya sangat rapat (max hanya 90 ms).

> Kenaikan RPS (30,8 → 37,1) tidak dijadikan klaim utama. Pada load test, RPS dibatasi _think time_ antar langkah, dan VU yang tidak menunggu respons lambat otomatis menyelesaikan lebih banyak iterasi.

### 5.2 Spike Test (500 VUs, simulasi Flash Sale)

| Metric                            |                         Before |                     After |        Δ |
| --------------------------------- | -----------------------------: | ------------------------: | -------: |
| **Quality gate (SLA)**            |      ❌ FAILED (8/8 threshold) | ❌ FAILED (4/8 threshold) |  membaik |
| **Error rate**                    |                         72,16% |                 **0,00%** | −72 poin |
| **Checks pass rate**              |                         33,97% |                  **100%** | +66 poin |
| Business errors                   |                         10.582 |                     **0** |    −100% |
| Percobaan login gagal             | 10.582 dari 11.943 (**88,6%**) |          **0 dari 5.554** |          |
| Perjalanan user penuh yang sukses |                          1.361 |                 **5.554** | **4,1×** |
| Latency p95, respons sukses (ms)  |                        2.970,1 |                     760,5 |   −74,4% |
| `GET /products` p95 (ms)          |                        1.551,0 |                     544,5 |   −64,9% |
| `POST /checkout` p95 (ms)         |                        3.252,8 |                     876,0 |   −73,1% |
| `POST /login` p95 (ms)            |     tidak dapat dibandingkan\* |         482,0 (lolos SLA) |          |

\* _Pada Before, kegagalan koneksi tercatat berdurasi 0 ms sehingga persentil login tercemar. Klaim yang valid untuk login adalah **88,6% gagal → 0% gagal**._

**Threshold pada Spike (After):**

| Threshold                                                |    Status     |
| -------------------------------------------------------- | :-----------: |
| `checks` rate > 0,99                                     |      ✅       |
| `http_req_failed` rate < 0,05                            |      ✅       |
| `business_errors` count ≤ 100                            |      ✅       |
| `http_req_duration{endpoint:login}` p95 < 500 ms         |      ✅       |
| `http_req_duration{endpoint:products}` p95 < 500 ms      | ❌ (544,5 ms) |
| `http_req_duration{endpoint:checkout}` p95 < 500 ms      | ❌ (876,0 ms) |
| `checkout_duration` p95 < 500 ms                         | ❌ (876,0 ms) |
| `http_req_duration{expected_response:true}` p95 < 500 ms | ❌ (760,5 ms) |

**Pembacaan:** versi awal gagal secara **ketersediaan**: sebagian besar pengguna bahkan tidak bisa login. Versi optimasi memulihkan ketersediaan sepenuhnya (0% error) dan memangkas latensi 65-74%, tetapi **belum memenuhi SLA latensi** p95 < 500 ms pada hardware uji.

### 5.3 Bukti Akar Masalah: Query Plan SQLite

**Before** ([`explain-plan-before.txt`](reports/explain-plan-before.txt)): tanpa index.

```text
Indexes : NONE
[COUNT(*)]            SCAN products
[LIST sort=price_asc] SCAN products
                      USE TEMP B-TREE FOR ORDER BY
[LIST sort=newest]    SCAN products
```

**After** ([`explain-plan-after.txt`](reports/explain-plan-after.txt)): memakai index.

```text
Indexes : ['idx_products_price', 'idx_products_category_id', 'idx_products_category_price']
[COUNT(*)]            SEARCH products USING INDEX idx_products_category_id (category=?)
[LIST sort=price_asc] SEARCH products USING INDEX idx_products_category_price (category=?)
[LIST sort=newest]    SEARCH products USING INDEX idx_products_category_id (category=?)
```

### 5.4 Laporan Lengkap

| Skenario     | Before                                                 | After                                                |
| ------------ | ------------------------------------------------------ | ---------------------------------------------------- |
| Load         | [`load-test-before.md`](reports/load-test-before.md)   | [`load-test-after.md`](reports/load-test-after.md)   |
| Spike        | [`spike-test-before.md`](reports/spike-test-before.md) | [`spike-test-after.md`](reports/spike-test-after.md) |
| Perbandingan | [`comparison.md`](reports/comparison.md)               |                                                      |

---

## 6. Root Cause Analysis

Bottleneck ditanam sengaja di `main.py` (ditandai komentar `BOTTLENECK #n`) dan diperbaiki di `main_optimized.py` (ditandai `FIX #n`).

| #   | Gejala (dari k6)                                                                  | Akar masalah                                                                                                         | Bukti                                                                                    | Perbaikan                                                                                                | Hasil                                  |
| --- | --------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- | -------------------------------------- |
| 1   | Login: 88,6% gagal saat spike; p95 860 ms saat load; semua endpoint ikut melambat | Hashing **PBKDF2** (CPU-bound) berjalan sinkron di dalam `async def`, **memblokir event loop**                       | Latensi seluruh endpoint naik bersamaan; kegagalan terkonsentrasi di login               | Pindahkan hashing ke worker thread (`asyncio.to_thread`)                                                 | Load p95 33,8 ms; spike 0% login gagal |
| 2   | `/products` p95 914 ms (load), 1.551 ms (spike)                                   | **Full table scan 2× per request** (COUNT + SELECT), tanpa index, `SELECT *` (over-fetching), `ORDER BY` tanpa index | [`explain-plan-before.txt`](reports/explain-plan-before.txt): `SCAN` + `USE TEMP B-TREE` | Composite index `(category, price)` dan `(category, id)`, `ANALYZE`, hapus kolom `description` dari list | Load 35,5 ms; spike 544,5 ms           |
| 3   | `/checkout` paling lambat: p95 1.935 ms (load), 3.253 ms (spike)                  | `time.sleep` (simulasi payment gateway) **memblokir event loop** + **N+1 query**                                     | Checkout konsisten terlambat di kedua tes                                                | `await asyncio.sleep`, satu query `IN (...)`, penulisan dalam satu transaksi atomik                      | Load 42,8 ms; spike 876 ms             |
| 4   | Overhead dasar tinggi pada setiap request                                         | Koneksi SQLite baru dibuat dan ditutup di setiap request                                                             | Tinjauan kode                                                                            | Koneksi thread-local yang di-reuse, mode WAL, `synchronous=NORMAL`                                       | Berkontribusi pada hasil di atas       |

> **Catatan metodologi:** keempat perbaikan diterapkan sekaligus, sehingga kontribusi masing-masing **tidak diisolasi**. Atribusi di atas berdasarkan pola gejala, tinjauan kode, dan query plan, dan merupakan hipotesis yang konsisten dengan data, bukan bukti kausal terpisah.

---

## 7. Metodologi & Keterbatasan

### Praktik untuk menjaga keadilan perbandingan

- Konfigurasi Uvicorn identik (1 worker), hardware dan skenario identik.
- Database di-seed ulang sebelum setiap run (data dan stok awal sama; seed deterministik).
- Indikator hardware dicek sebelum tes (CPU idle, aplikasi berat ditutup, charger terpasang).

### Validasi hasil tes (data yang dibuang)

Run spike _before_ pertama **dibuang** karena skrip k6 memiliki celah: saat login gagal, VU langsung mengulang tanpa jeda sehingga menghasilkan ±355.000 iterasi (beban buatan, bukan 500 user realistis). Skrip diperbaiki (think time setelah login gagal), dan latensi global diukur hanya pada respons sukses (`http_req_duration{expected_response:true}`). Data final diambil setelah perbaikan.

### Keterbatasan

| Keterbatasan                                                 | Dampak                                                                                                                                                                        |
| ------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| k6 dan API berbagi CPU laptop 4 core                         | Angka absolut bergantung hardware; yang bermakna adalah perbandingan relatif                                                                                                  |
| Setiap skenario dijalankan **sekali** per versi              | Belum ada pengulangan statistik atau interval kepercayaan                                                                                                                     |
| Spike After belum lolos SLA latensi                          | Sisa latensi kemungkinan dari PBKDF2 yang tetap CPU-bound, penulisan SQLite yang serial, `LIKE '%q%'` yang masih memindai ±2.000 baris per kategori, dan beban k6 itu sendiri |
| Kegagalan koneksi tercatat berdurasi 0 ms                    | Persentil Before pada spike dibaca lewat metrik respons sukses                                                                                                                |
| Penyebab pasti penolakan koneksi pada Before tidak diisolasi | Dugaan: event loop jenuh dan antrean koneksi meluap; belum diverifikasi terpisah                                                                                              |
| Payment gateway disimulasikan (20 ms)                        | Bukan integrasi nyata                                                                                                                                                         |
| Pencarian `LIKE '%q%'` tidak dapat memakai B-tree index      | Index kategori hanya mempersempit area scan, bukan menghilangkannya                                                                                                           |

---

## 8. Future Work

- [ ] Ganti pencarian teks dengan **SQLite FTS5** atau Elasticsearch.
- [ ] Migrasi ke **PostgreSQL** dengan connection pool; uji skalabilitas horizontal (multi-worker).
- [ ] **Isolasi kontribusi tiap perbaikan** (ablation: terapkan satu fix per run).
- [ ] Ulangi tiap skenario beberapa kali dan laporkan median dengan rentang variasi.
- [ ] Pisahkan generator beban dan target ke mesin berbeda untuk menghilangkan perebutan CPU.
- [ ] Tambah **stress test** (mencari titik patah) dan **soak test** (kebocoran memori).
- [ ] Jalankan smoke test CI terhadap kedua versi API (matrix) dan simpan tren antar commit.

---

## 9. Struktur Proyek

```text
k6-api-performance-portfolio/
├── backend/
│   ├── main.py                 # FastAPI: versi awal dengan bottleneck
│   ├── main_optimized.py       # FastAPI: versi setelah optimasi
│   ├── seed.py                 # Generate 20.000 produk & 500 user
│   └── requirements.txt
├── k6/
│   ├── config/thresholds.js    # Definisi SLA / quality gate
│   ├── data/users.json         # Data user untuk SharedArray
│   ├── scenarios/              # smoke-test.js · load-test.js · spike-test.js
│   └── utils/
│       ├── user-journey.js     # Alur Login → Search → Checkout + custom metrics
│       └── summary-report.js   # handleSummary() → laporan Markdown
├── scripts/
│   ├── explain_plan.py         # Bukti query plan SQLite
│   └── compare_reports.py      # Tabel Before vs After otomatis
├── reports/                    # Hasil eksekusi k6 (.md) & comparison.md
├── .github/workflows/k6-ci.yml # Smoke test otomatis di push/PR
└── README.md
```

---

<div align="center">

Dibuat oleh **[zaidanahnaf](https://github.com/zaidanahnaf)** sebagai portofolio QA / Performance Engineering.

</div>
