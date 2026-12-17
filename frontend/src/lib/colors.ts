// Colours for the dark theme, from the validated dataviz palette (dark steps on #191919).
// Map and chart code reads these; CSS uses the matching custom properties in globals.css.

import type { Rating } from "./types";
import type { Level } from "./format";

export const SERIES = {
  primary: "#338ced", // categorical slot 1 (blue)
  secondary: "#e76624", // categorical slot 2 (orange)
};

export const INK = {
  text: "#efefef",
  muted: "#9c9c9c",
  grid: "#2e2e2e",
  surface: "#191919",
};

/** Sequential "aurora green" ramp for OVATION probability (%), dim to bright on dark. */
export const AURORA_RAMP: [number, string][] = [
  [1, "#0f3d1c"],
  [5, "#136b2a"],
  [10, "#0aac23"],
  [30, "#3fd65a"],
  [50, "#8af09a"],
  [80, "#d4ffd9"],
];

/** Ordinal steps for the visibility rating; "unlikely" is the neutral gray. */
export const RATING_COLOR: Record<Rating, string> = {
  unlikely: "#5c5c5c",
  possible: "#1f8a36",
  good: "#3fd65a",
  excellent: "#a6f5b1",
};

/** Status palette, used with an icon and a label, never alone. */
export const LEVEL_COLOR: Record<Level, string> = {
  quiet: "#5c5c5c",
  active: "#fbb315",
  storm: "#f18a59",
  severe: "#dc3c3d",
};
