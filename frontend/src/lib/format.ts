import type { Rating } from "./types";

/** NOAA geomagnetic storm scale from Kp (G1 at Kp 5 ... G5 at Kp 9). */
export function gScale(kp: number): string | null {
  if (kp >= 9) return "G5";
  if (kp >= 8) return "G4";
  if (kp >= 7) return "G3";
  if (kp >= 6) return "G2";
  if (kp >= 5) return "G1";
  return null;
}

export type Level = "quiet" | "active" | "storm" | "severe";

/** How favourable the geomagnetic field is for aurora at New Zealand latitudes. */
export function kpLevel(kp: number): Level {
  if (kp >= 7) return "severe";
  if (kp >= 5) return "storm";
  if (kp >= 4) return "active";
  return "quiet";
}

/** A sustained southward (negative) Bz lets solar wind energy into the magnetosphere. */
export function bzLevel(bz: number): Level {
  if (bz <= -15) return "severe";
  if (bz <= -10) return "storm";
  if (bz <= -5) return "active";
  return "quiet";
}

export function bzDirection(bz: number): string {
  if (bz < 0) return "southward";
  if (bz > 0) return "northward";
  return "neutral";
}

/** Fast solar wind usually means a coronal hole stream or a CME arrival. */
export function speedLevel(speed: number): Level {
  if (speed >= 700) return "severe";
  if (speed >= 550) return "storm";
  if (speed >= 450) return "active";
  return "quiet";
}

export const RATING_LABEL: Record<Rating, string> = {
  unlikely: "Unlikely",
  possible: "Possible",
  good: "Good",
  excellent: "Excellent",
};

export function formatNumber(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return value.toFixed(digits);
}

export function formatPercent(fraction: number): string {
  return `${Math.round(fraction * 100)}%`;
}

const NZ_TIME = new Intl.DateTimeFormat("en-NZ", {
  timeZone: "Pacific/Auckland",
  weekday: "short",
  hour: "numeric",
  minute: "2-digit",
});

const NZ_HOUR = new Intl.DateTimeFormat("en-NZ", {
  timeZone: "Pacific/Auckland",
  hour: "numeric",
  minute: "2-digit",
});

/** "Thu 1:30 am" in New Zealand time. */
export function nzTime(iso: string): string {
  return NZ_TIME.format(new Date(iso));
}

export function nzHour(iso: string): string {
  return NZ_HOUR.format(new Date(iso));
}

export function minutesAgo(iso: string, now: Date = new Date()): number {
  return Math.max(0, Math.round((now.getTime() - new Date(iso).getTime()) / 60000));
}
