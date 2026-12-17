import { describe, expect, it } from "vitest";
import { bzDirection, bzLevel, formatNumber, gScale, kpLevel, minutesAgo, nzTime } from "./format";

describe("gScale", () => {
  it("maps Kp to NOAA storm levels", () => {
    expect(gScale(3.67)).toBeNull();
    expect(gScale(5)).toBe("G1");
    expect(gScale(7.33)).toBe("G3");
    expect(gScale(9)).toBe("G5");
  });
});

describe("levels", () => {
  it("rates Kp for NZ latitudes", () => {
    expect(kpLevel(2.33)).toBe("quiet");
    expect(kpLevel(4)).toBe("active");
    expect(kpLevel(6)).toBe("storm");
  });

  it("treats only southward Bz as favourable", () => {
    expect(bzLevel(8)).toBe("quiet");
    expect(bzLevel(-6)).toBe("active");
    expect(bzLevel(-20)).toBe("severe");
    expect(bzDirection(-1)).toBe("southward");
  });
});

describe("formatting", () => {
  it("formats missing values as a dash", () => {
    expect(formatNumber(null)).toBe("–");
    expect(formatNumber(3.456, 2)).toBe("3.46");
  });

  it("shows times in New Zealand", () => {
    // 12:30 UTC on 16 Dec is 1:30 am NZDT on 17 Dec.
    expect(nzTime("2026-12-16T12:30:00Z")).toMatch(/Thu.*1:30/);
  });

  it("counts minutes since a timestamp", () => {
    expect(minutesAgo("2026-12-16T12:00:00Z", new Date("2026-12-16T12:05:00Z"))).toBe(5);
  });
});
