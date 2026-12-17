"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { INK, SERIES } from "@/lib/colors";
import { formatNumber, formatPercent, nzTime } from "@/lib/format";
import { forecastRows, type ForecastRow as Row } from "@/lib/forecast";
import type { Kp, KpForecast } from "@/lib/types";

export function ForecastChart(props: {
  forecast: KpForecast | null;
  noaa: Kp[];
  error: string | null;
}) {
  const { forecast } = props;
  return (
    <section className="card chart-card">
      <h2>Kp forecast, next 24 h (LSTM model)</h2>
      {!forecast ? (
        <p className="hint">
          {props.error
            ? "The forecast service is not connected right now."
            : "Loading the forecast…"}
        </p>
      ) : (
        <>
          <p className="forecast-summary">
            {forecast.summary.aurora_message}. Peak Kp {formatNumber(forecast.summary.peak_kp, 1)}{" "}
            around {nzTime(forecast.summary.peak_time)}, storm chance up to{" "}
            {formatPercent(forecast.summary.max_storm_probability)}.
          </p>
          <div className="legend" aria-label="Forecast legend">
            <span className="legend-step">
              <span className="legend-line" style={{ background: SERIES.primary }} />
              LSTM model
            </span>
            <span className="legend-step">
              <span className="legend-line" style={{ background: SERIES.secondary }} />
              NOAA forecast
            </span>
          </div>
          <div className="chart">
            <ResponsiveContainer width="100%" height={200}>
              <LineChart
                data={forecastRows(forecast, props.noaa)}
                margin={{ top: 8, right: 12, bottom: 0, left: -12 }}
              >
                <CartesianGrid stroke={INK.grid} vertical={false} />
                <XAxis
                  dataKey="time"
                  tickFormatter={nzTime}
                  minTickGap={64}
                  stroke={INK.grid}
                  tick={{ fill: INK.muted, fontSize: 12 }}
                />
                <YAxis
                  domain={[0, 9]}
                  ticks={[0, 3, 5, 7, 9]}
                  width={48}
                  stroke={INK.grid}
                  tick={{ fill: INK.muted, fontSize: 12 }}
                />
                <ReferenceLine y={5} stroke={INK.muted} strokeDasharray="4 4" />
                <Tooltip
                  cursor={{ stroke: INK.muted }}
                  content={({ active, payload }) => {
                    const d = payload?.[0]?.payload as Row | undefined;
                    if (!active || !d) return null;
                    return (
                      <div className="tooltip">
                        <div className="tooltip-title">{nzTime(d.time)}</div>
                        <div>LSTM: Kp {formatNumber(d.lstm, 2)}</div>
                        <div>NOAA: Kp {formatNumber(d.noaa, 2)}</div>
                        <div>Storm chance: {formatPercent(d.p_storm ?? 0)}</div>
                      </div>
                    );
                  }}
                />
                {(["lstm", "noaa"] as const).map((key) => (
                  <Line
                    key={key}
                    dataKey={key}
                    type="monotone"
                    stroke={key === "lstm" ? SERIES.primary : SERIES.secondary}
                    strokeWidth={2}
                    dot={{
                      r: 3,
                      strokeWidth: 0,
                      fill: key === "lstm" ? SERIES.primary : SERIES.secondary,
                    }}
                    activeDot={{ r: 5, stroke: INK.surface, strokeWidth: 2 }}
                    connectNulls
                    isAnimationActive={false}
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
          <p className="hint">
            Model: {forecast.model}, last observed Kp {formatNumber(forecast.last_observed.kp, 2)}{" "}
            at {nzTime(forecast.last_observed.time)}. Dashed line: G1 storm (Kp 5).{" "}
            <a href="https://github.com/Flagos21/kp-forecast">How the model works</a>.
          </p>
        </>
      )}
    </section>
  );
}
