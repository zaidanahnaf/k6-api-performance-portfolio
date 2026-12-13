/**
 * Spike Test: simulasi Flash Sale. Lonjakan tiba-tiba dari 20 ke 500 VUs dalam 10 detik.
 * Durasi total sekitar 3 menit. Butuh 500 user unik (sesuai users.json).
 */
import { userJourney } from "../utils/user-journey.js";
import { buildSummary } from "../utils/summary-report.js";
import {
  SLA,
  SUMMARY_TREND_STATS,
  buildThresholds,
} from "../config/thresholds.js";

export const options = {
  scenarios: {
    flash_sale: {
      executor: "ramping-vus",
      startVUs: 0,
      stages: [
        { duration: "30s", target: 20 }, // baseline normal
        { duration: "10s", target: 500 }, // SPIKE: lonjakan tiba-tiba
        { duration: "1m", target: 500 }, // bertahan di puncak
        { duration: "10s", target: 20 }, // turun cepat
        { duration: "1m", target: 20 }, // fase recovery: apakah sistem pulih?
        { duration: "10s", target: 0 },
      ],
      gracefulRampDown: "10s",
      gracefulStop: "10s",
    },
  },
  thresholds: buildThresholds(SLA.spike), // SLA lebih longgar: p95<500ms, error<5%
  summaryTrendStats: SUMMARY_TREND_STATS,
};

export default function () {
  userJourney({ thinkMin: 1, thinkMax: 3 });
}

export function handleSummary(data) {
  return buildSummary(data, "spike-test");
}
