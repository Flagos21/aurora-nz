import {
  bzDirection,
  bzLevel,
  formatNumber,
  gScale,
  kpLevel,
  minutesAgo,
  nzTime,
  speedLevel,
} from "@/lib/format";
import type { Now } from "@/lib/types";
import { LevelPill } from "./LevelPill";

export function StatTiles({ now }: { now: Now | null }) {
  const wind = now?.solar_wind;
  const kp = now?.kp_latest;
  const next = now?.kp_max_next_24h;

  return (
    <section className="tiles" aria-label="Current space weather">
      <Tile
        label="Kp index now"
        value={formatNumber(kp?.kp, 2)}
        detail={kp ? `${kp.kind} · ${nzTime(kp.time)}` : "waiting for data"}
        pill={kp ? <LevelPill level={kpLevel(kp.kp)} /> : null}
        extra={kp && gScale(kp.kp)}
      />
      <Tile
        label="Max Kp next 24 h"
        value={formatNumber(next?.kp, 2)}
        detail={next ? `around ${nzTime(next.time)}` : "–"}
        pill={next ? <LevelPill level={kpLevel(next.kp)} /> : null}
        extra={next && gScale(next.kp)}
      />
      <Tile
        label="IMF Bz"
        value={formatNumber(wind?.bz)}
        unit="nT"
        detail={wind?.bz != null ? bzDirection(wind.bz) : "–"}
        pill={wind?.bz != null ? <LevelPill level={bzLevel(wind.bz)} /> : null}
      />
      <Tile
        label="Solar wind speed"
        value={formatNumber(wind?.speed, 0)}
        unit="km/s"
        detail={wind ? `${formatNumber(wind.density)} p/cm³ density` : "–"}
        pill={wind?.speed != null ? <LevelPill level={speedLevel(wind.speed)} /> : null}
      />
      <Tile
        label="Data age"
        value={wind ? String(minutesAgo(wind.time)) : "–"}
        unit="min"
        detail={wind?.source ? `L1 spacecraft: ${wind.source}` : "–"}
      />
    </section>
  );
}

function Tile(props: {
  label: string;
  value: string;
  unit?: string;
  detail: string;
  pill?: React.ReactNode;
  extra?: string | null;
}) {
  return (
    <div className="card tile">
      <div className="tile-label">{props.label}</div>
      <div className="tile-value">
        {props.value}
        {props.unit && <span className="tile-unit">{props.unit}</span>}
        {props.extra && <span className="tile-extra">{props.extra}</span>}
      </div>
      <div className="tile-detail">
        {props.pill}
        <span>{props.detail}</span>
      </div>
    </div>
  );
}
