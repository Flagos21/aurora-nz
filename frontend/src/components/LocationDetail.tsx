import { RATING_COLOR } from "@/lib/colors";
import { RATING_LABEL, formatNumber, formatPercent, nzTime } from "@/lib/format";
import type { Score } from "@/lib/types";

/** Plain-language explanation of one location's score. */
export function LocationDetail({ score }: { score: Score | null }) {
  if (!score?.location) return null;
  const view = score.best_view;
  return (
    <section className="card detail" aria-live="polite">
      <h2>
        {score.location.name}
        <span className="rating-badge" style={{ borderColor: RATING_COLOR[score.rating] }}>
          {formatNumber(score.score, 0)} · {RATING_LABEL[score.rating]}
        </span>
      </h2>
      {score.location.note && <p className="hint">{score.location.note}</p>}
      <ul>
        <li>
          {view ? (
            <>
              <strong>Look south.</strong> The best visible part of the auroral oval is at{" "}
              {Math.abs(view.lat)}°S, about {formatNumber(view.distance_km, 0)} km away and{" "}
              {formatNumber(view.elevation_deg)}° above the horizon, with a {view.probability}%
              aurora probability.
            </>
          ) : (
            <>No part of the auroral oval is high enough above the southern horizon right now.</>
          )}
        </li>
        <li>
          Sun at {formatNumber(score.sun_elevation)}°:{" "}
          {score.darkness >= 1
            ? "fully dark."
            : score.darkness > 0
              ? `twilight (${formatPercent(score.darkness)} dark).`
              : "too bright."}
        </li>
        <li>
          Moon {formatPercent(score.moon_illumination)} lit,{" "}
          {score.moon_elevation > 0
            ? `${formatNumber(score.moon_elevation)}° up.`
            : "below the horizon."}
        </li>
        <li>
          Cloud cover:{" "}
          {score.cloud_cover == null ? "forecast unavailable." : `${score.cloud_cover}%.`}
        </li>
      </ul>
      <p className="hint">Scored for {nzTime(score.at)} NZ time.</p>
    </section>
  );
}
