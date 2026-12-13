/**
 * thresholds.js - Definisi SLA / Quality Gate terpusat.
 * Jika salah satu threshold terlewati, k6 keluar dengan exit code 99
 * (pipeline CI otomatis gagal).
 */

// Profil SLA per jenis tes.
// Spike memakai SLA "degraded mode" yang lebih longgar, wajar untuk Flash Sale.
export const SLA = {
  smoke: { p95Ms: 200, errorRate: 0.01, maxBusinessErrors: 0 },
  load: { p95Ms: 200, errorRate: 0.01, maxBusinessErrors: 10 },
  spike: { p95Ms: 500, errorRate: 0.05, maxBusinessErrors: 100 },
};

// k6 default tidak menyertakan p(99) di summary, jadi harus diminta eksplisit.
export const SUMMARY_TREND_STATS = [
  "avg",
  "min",
  "med",
  "max",
  "p(90)",
  "p(95)",
  "p(99)",
];

export function buildThresholds(sla) {
  const latency = [`p(95)<${sla.p95Ms}`];
  return {
    // --- SLA global ---
    "http_req_duration{expected_response:true}": latency,
    http_req_failed: [`rate<${sla.errorRate}`],
    checks: ["rate>0.99"], // validasi fungsional: >99% check harus lolos

    // --- SLA per endpoint (memakai tag `endpoint` dari user-journey.js) ---
    "http_req_duration{endpoint:login}": latency,
    "http_req_duration{endpoint:products}": latency,
    "http_req_duration{endpoint:checkout}": latency,

    // --- Custom metrics ---
    checkout_duration: latency,
    business_errors: [`count<=${sla.maxBusinessErrors}`],
  };
}
