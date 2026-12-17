"use client";

import dynamic from "next/dynamic";
import { useCallback, useState } from "react";

import { usePolling } from "@/lib/api";
import { nzTime } from "@/lib/format";
import type { Kp, KpForecast, Now, Ovation, Score, SolarWind } from "@/lib/types";

import { BzChart, KpChart, SpeedChart } from "./Charts";
import { ForecastChart } from "./ForecastChart";
import { LocationDetail } from "./LocationDetail";
import { LocationList } from "./LocationList";
import { StatTiles } from "./StatTiles";

// MapLibre touches `window` on import, so it only renders in the browser.
const AuroraMap = dynamic(() => import("./AuroraMap"), {
  ssr: false,
  loading: () => <section className="card map-card map-loading">Loading map…</section>,
});

export function Dashboard() {
  const now = usePolling<Now>("now");
  const scores = usePolling<Score[]>("score/locations");
  const ovation = usePolling<Ovation>("ovation?lon_min=120&lon_max=220", 5 * 60_000);
  const wind = usePolling<SolarWind[]>("solar-wind?hours=24");
  const kp = usePolling<Kp[]>("kp?days=3", 15 * 60_000);
  const lstm = usePolling<KpForecast>("forecast", 15 * 60_000);
  const [selected, setSelected] = useState<string | null>("invercargill");
  const onSelect = useCallback((slug: string) => setSelected(slug), []);

  const error = now.error ?? scores.error;
  const chosen = scores.data?.find((s) => s.location?.slug === selected) ?? null;
  const best = scores.data?.reduce<Score | null>((a, b) => (!a || b.score > a.score ? b : a), null);

  return (
    <main className="page">
      <header className="header">
        <div>
          <h1>Aurora NZ</h1>
          <p className="subtitle">
            Can you see the aurora australis from New Zealand right now? Live space weather from
            NOAA, turned into a visibility score for each place.
          </p>
        </div>
        <div className="header-status">
          {best && (
            <p>
              Best right now: <strong>{best.location?.name}</strong> ({Math.round(best.score)}/100)
            </p>
          )}
          {now.data?.ovation_observation_time && (
            <p className="hint">Updated {nzTime(now.data.ovation_observation_time)} NZ time</p>
          )}
        </div>
      </header>

      {error && (
        <p className="error" role="alert">
          Could not reach the Aurora API ({error}). Retrying every minute.
        </p>
      )}

      <StatTiles now={now.data} />

      <div className="main-grid">
        <AuroraMap
          ovation={ovation.data}
          scores={scores.data}
          selected={selected}
          onSelect={onSelect}
        />
        <div className="side">
          <LocationList scores={scores.data} selected={selected} onSelect={onSelect} />
          <LocationDetail score={chosen} />
        </div>
      </div>

      <div className="charts">
        <BzChart data={wind.data ?? []} />
        <SpeedChart data={wind.data ?? []} />
        <KpChart data={kp.data ?? []} />
        <ForecastChart forecast={lstm.data} noaa={kp.data ?? []} error={lstm.error} />
      </div>

      <footer className="footer">
        <p>
          Data: <a href="https://www.swpc.noaa.gov/">NOAA Space Weather Prediction Center</a>{" "}
          (real-time solar wind, planetary Kp, OVATION Prime) and{" "}
          <a href="https://open-meteo.com/">Open-Meteo</a> (cloud cover). Score = aurora in view ×
          darkness × moon × clear sky.{" "}
          <a href="https://github.com/Flagos21/aurora-nz">Source on GitHub</a>.
        </p>
      </footer>
    </main>
  );
}
