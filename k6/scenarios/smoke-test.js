/**
 * Smoke Test: validasi fungsional dasar (2 VUs, 30 detik).
 * Dijalankan otomatis di CI pada setiap push/PR.
 */
import { userJourney } from "../utils/user-journey.js";
import { buildSummary } from "../utils/summary-report.js";
import {
  SLA,
  SUMMARY_TREND_STATS,
  buildThresholds,
} from "../config/thresholds.js";

export const options = {
  vus: 2,
  duration: "30s",
  thresholds: buildThresholds(SLA.smoke),
  summaryTrendStats: SUMMARY_TREND_STATS,
};

export default function () {
  userJourney({ thinkMin: 0.5, thinkMax: 1.5 });
}

export function handleSummary(data) {
  return buildSummary(data, "smoke-test");
}
