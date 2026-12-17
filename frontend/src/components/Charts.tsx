"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { INK, SERIES } from "@/lib/colors";
import { formatNumber, gScale, nzHour, nzTime } from "@/lib/format";
import type { Kp, SolarWind } from "@/lib/types";

const AXIS = { stroke: INK.grid, tick: { fill: INK.muted, fontSize: 12 } };

function TooltipBox(props: { title: string; lines: string[] }) {
  return (
    <div className="tooltip">
      <div className="tooltip-title">{props.title}</div>
      {props.lines.map((l) => (
        <div key={l}>{l}</div>
      ))}
    </div>
  );
}

type Field = "bz" | "speed";

function SolarWindChart(props: {
  data: SolarWind[];
  field: Field;
  title: string;
  unit: string;
  note: string;
  zeroLine?: boolean;
}) {
  const rows = props.data.filter((d) => d[props.field] != null);
  return (
    <section className="card chart-card">
      <h2>{props.title}</h2>
      <p className="hint">{props.note}</p>
      <div className="chart">
        <ResponsiveContainer width="100%" height={200}>
          <LineChart data={rows} margin={{ top: 8, right: 12, bottom: 0, left: -12 }}>
            <CartesianGrid stroke={INK.grid} vertical={false} />
            <XAxis dataKey="time" tickFormatter={nzHour} minTickGap={48} {...AXIS} />
            <YAxis unit="" width={48} {...AXIS} />
            {props.zeroLine && <ReferenceLine y={0} stroke={INK.muted} />}
            <Tooltip
              cursor={{ stroke: INK.muted }}
              content={({ active, payload }) => {
                const d = payload?.[0]?.payload as SolarWind | undefined;
                if (!active || !d) return null;
                return (
                  <TooltipBox
                    title={nzTime(d.time)}
                    lines={[`${formatNumber(d[props.field])} ${props.unit}`]}
                  />
                );
              }}
            />
            <Line
              type="monotone"
              dataKey={props.field}
              stroke={SERIES.primary}
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4, stroke: INK.surface, strokeWidth: 2 }}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}

export function BzChart({ data }: { data: SolarWind[] }) {
  return (
    <SolarWindChart
      data={data}
      field="bz"
      title="IMF Bz, last 24 h (nT)"
      unit="nT"
      note="Below zero (southward) for hours at a time is what drives aurora."
      zeroLine
    />
  );
}

export function SpeedChart({ data }: { data: SolarWind[] }) {
  return (
    <SolarWindChart
      data={data}
      field="speed"
      title="Solar wind speed, last 24 h (km/s)"
      unit="km/s"
      note="Jumps above ~500 km/s often mean a coronal hole stream or a CME."
    />
  );
}

export function KpChart({ data }: { data: Kp[] }) {
  return (
    <section className="card chart-card">
      <h2>Planetary Kp, 3-hour blocks</h2>
      <div className="legend" aria-label="Kp legend">
        <span className="legend-step">
          <span className="legend-swatch" style={{ background: SERIES.primary }} />
          Observed
        </span>
        <span className="legend-step">
          <span className="legend-swatch" style={{ background: SERIES.secondary }} />
          Forecast
        </span>
        <span className="legend-step">
          <span className="legend-rule" />
          G1 storm (Kp 5)
        </span>
      </div>
      <div className="chart">
        <ResponsiveContainer width="100%" height={200}>
          <BarChart
            data={data}
            margin={{ top: 8, right: 12, bottom: 0, left: -12 }}
            barCategoryGap={2}
          >
            <CartesianGrid stroke={INK.grid} vertical={false} />
            <XAxis dataKey="time" tickFormatter={nzTime} minTickGap={64} {...AXIS} />
            <YAxis domain={[0, 9]} ticks={[0, 3, 5, 7, 9]} width={48} {...AXIS} />
            <ReferenceLine y={5} stroke={INK.muted} strokeDasharray="4 4" />
            <Tooltip
              cursor={{ fill: "rgba(255,255,255,0.06)" }}
              content={({ active, payload }) => {
                const d = payload?.[0]?.payload as Kp | undefined;
                if (!active || !d) return null;
                const g = gScale(d.kp);
                return (
                  <TooltipBox
                    title={nzTime(d.time)}
                    lines={[`Kp ${formatNumber(d.kp, 2)}${g ? ` (${g})` : ""}`, d.kind]}
                  />
                );
              }}
            />
            <Bar dataKey="kp" radius={[4, 4, 0, 0]} isAnimationActive={false}>
              {data.map((d) => (
                <Cell
                  key={d.time}
                  fill={d.kind === "predicted" ? SERIES.secondary : SERIES.primary}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
