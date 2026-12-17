import { RATING_COLOR } from "@/lib/colors";
import { RATING_LABEL, formatNumber, formatPercent } from "@/lib/format";
import type { Score } from "@/lib/types";

const FACTORS: { key: "geomagnetic" | "darkness" | "moon" | "cloud"; label: string }[] = [
  { key: "geomagnetic", label: "Aurora" },
  { key: "darkness", label: "Dark" },
  { key: "moon", label: "Moon" },
  { key: "cloud", label: "Clear" },
];

export function LocationList(props: {
  scores: Score[] | null;
  selected: string | null;
  onSelect: (slug: string) => void;
}) {
  return (
    <section className="card locations" aria-label="Visibility by location">
      <h2>Visibility score by location</h2>
      <p className="hint">0–100. Each factor runs from 0 to 100% and the score is their product.</p>
      <table>
        <thead>
          <tr>
            <th scope="col">Place</th>
            <th scope="col" className="num">
              Score
            </th>
            {FACTORS.map((f) => (
              <th key={f.key} scope="col" className="num factor-col">
                {f.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {(props.scores ?? []).map((s) => {
            const slug = s.location!.slug;
            return (
              <tr
                key={slug}
                className={slug === props.selected ? "selected" : undefined}
                onClick={() => props.onSelect(slug)}
                tabIndex={0}
                onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && props.onSelect(slug)}
                aria-selected={slug === props.selected}
              >
                <th scope="row">
                  <span className="dot" style={{ background: RATING_COLOR[s.rating] }} />
                  {s.location!.name}
                </th>
                <td className="num">
                  <strong>{formatNumber(s.score, 0)}</strong>
                  <span className="rating">{RATING_LABEL[s.rating]}</span>
                </td>
                {FACTORS.map((f) => (
                  <td key={f.key} className="num factor-col">
                    <FactorBar value={s[f.key]} />
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
      {!props.scores && <p className="hint">Loading scores…</p>}
    </section>
  );
}

function FactorBar({ value }: { value: number }) {
  return (
    <span className="factor" title={formatPercent(value)}>
      <span className="factor-track">
        <span className="factor-fill" style={{ width: `${value * 100}%` }} />
      </span>
      <span className="factor-text">{formatPercent(value)}</span>
    </span>
  );
}
