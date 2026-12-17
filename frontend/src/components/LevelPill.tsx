import { LEVEL_COLOR } from "@/lib/colors";
import type { Level } from "@/lib/format";

const ICON: Record<Level, string> = { quiet: "○", active: "◐", storm: "●", severe: "▲" };
const LABEL: Record<Level, string> = {
  quiet: "Quiet",
  active: "Active",
  storm: "Storm",
  severe: "Severe",
};

export function LevelPill({ level }: { level: Level }) {
  return (
    <span className="pill" style={{ borderColor: LEVEL_COLOR[level] }}>
      <span aria-hidden style={{ color: LEVEL_COLOR[level] }}>
        {ICON[level]}
      </span>
      {LABEL[level]}
    </span>
  );
}
