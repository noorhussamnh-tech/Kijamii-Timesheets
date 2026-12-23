import { describe, expect, it } from "vitest";

import { isNewYearSeason } from "@/components/NewYearSparkle";

/**
 * The window is the whole safety mechanism. A seasonal flourish that fails
 * open runs for ever and somebody has to notice it in March; one that fails
 * closed simply never appears, and nobody finds out until the new year has
 * been and gone. Both failures are silent, so they are worth a test.
 *
 * Dates are constructed with the local-time constructor rather than parsed
 * from an ISO string, because `new Date("2026-12-24")` is parsed as UTC and
 * would land on the 23rd in the Americas -- which is exactly the off-by-one
 * this test exists to catch.
 */
const on = (year: number, month1: number, day: number) => new Date(year, month1 - 1, day, 12, 0, 0);

describe("isNewYearSeason", () => {
  it("is on across the turn of the year", () => {
    expect(isNewYearSeason(on(2026, 12, 23))).toBe(true);
    expect(isNewYearSeason(on(2026, 12, 24))).toBe(true);
    expect(isNewYearSeason(on(2026, 12, 31))).toBe(true);
    expect(isNewYearSeason(on(2027, 1, 1))).toBe(true);
    expect(isNewYearSeason(on(2027, 1, 6))).toBe(true);
  });

  it("is off on the days either side of the window", () => {
    expect(isNewYearSeason(on(2026, 12, 22))).toBe(false);
    expect(isNewYearSeason(on(2027, 1, 7))).toBe(false);
  });

  it("is off for the rest of the year", () => {
    for (const month of [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]) {
      expect(isNewYearSeason(on(2027, month, 15))).toBe(false);
    }
    // Mid-December is not the new year either.
    expect(isNewYearSeason(on(2027, 12, 1))).toBe(false);
  });
});
