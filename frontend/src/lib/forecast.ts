import type { Kp, KpForecast } from "./types";

export type ForecastRow = { time: string; lstm?: number; noaa?: number; p_storm?: number };

/** Join the LSTM forecast with NOAA's own forecast for the same 3-hour blocks. */
export function forecastRows(forecast: KpForecast, noaa: Kp[]): ForecastRow[] {
  const byTime = new Map(noaa.map((k) => [Date.parse(k.time), k.kp]));
  return forecast.forecast.map((p) => ({
    time: p.time,
    lstm: p.kp,
    noaa: byTime.get(Date.parse(p.time)),
    p_storm: p.p_storm,
  }));
}
