/**
 * Load Test: simulasi trafik harian normal, ramp-up bertahap ke 100 VUs.
 * Durasi total sekitar 7 menit.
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
    daily_traffic: {
      executor: "ramping-vus",
      startVUs: 0,
      stages: [
        { duration: "1m", target: 50 }, // pagi: trafik mulai naik
        { duration: "2m", target: 100 }, // naik ke jam sibuk
        { duration: "3m", target: 100 }, // steady state di jam sibuk
        { duration: "1m", target: 0 }, // trafik turun
      ],
      gracefulRampDown: "15s",
      gracefulStop: "15s",
    },
  },
  thresholds: buildThresholds(SLA.load),
  summaryTrendStats: SUMMARY_TREND_STATS,
};

export default function () {
  userJourney({ thinkMin: 1, thinkMax: 3 });
}

export function handleSummary(data) {
  return buildSummary(data, "load-test");
}
