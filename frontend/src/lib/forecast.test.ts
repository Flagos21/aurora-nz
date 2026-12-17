import { describe, expect, it } from "vitest";
import { forecastRows } from "./forecast";
import type { KpForecast } from "./types";

const forecast: KpForecast = {
  issued_at: "2026-12-17T02:34:02Z",
  model: "lstm",
  last_observed: { time: "2026-12-16T21:00:00Z", kp: 1.67 },
  forecast: [
    { time: "2026-12-17T00:00:00Z", kp: 1.38, p_storm: 0 },
    { time: "2026-12-17T03:00:00Z", kp: 1.48, p_storm: 0.01 },
  ],
  summary: {
    peak_kp: 1.48,
    peak_time: "2026-12-17T03:00:00Z",
    max_storm_probability: 0.01,
    aurora_level: "unlikely",
    aurora_message: "Unlikely to be visible from New Zealand",
  },
};

describe("forecastRows", () => {
  it("joins NOAA's forecast on the same 3-hour block, whatever the time format", () => {
    const rows = forecastRows(forecast, [
      { time: "2026-12-17T03:00:00+00:00", kp: 2.67, kind: "predicted", noaa_scale: null },
    ]);
    expect(rows).toEqual([
      { time: "2026-12-17T00:00:00Z", lstm: 1.38, noaa: undefined, p_storm: 0 },
      { time: "2026-12-17T03:00:00Z", lstm: 1.48, noaa: 2.67, p_storm: 0.01 },
    ]);
  });
});
