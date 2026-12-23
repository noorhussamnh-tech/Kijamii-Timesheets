import { describe, expect, it } from "vitest";

import { behindState, MIN_DAYS } from "@/lib/domain/behind";
import type { MonthCoverage } from "@/lib/domain/coverage";

/**
 * The two decisions that make this either a joke or an irritation are the
 * floor and the treatment of today, so those are what is tested. A threshold
 * that fires on the second of the month, or that counts a day somebody is
 * about to fill in, would put the dog in front of the whole agency every
 * morning -- and the surest way to make a nudge invisible is to show it to
 * everybody all the time.
 */
const coverage = (missing: string[], logged: string[]): MonthCoverage => ({
  missing,
  logged,
  workingDaysSoFar: missing.length + logged.length,
  completion:
    missing.length + logged.length === 0 ? 1 : logged.length / (missing.length + logged.length),
});

const d = (day: number) => `2027-03-${String(day).padStart(2, "0")}`;
const on = (day: number) => new Date(2027, 2, day, 12, 0, 0);

describe("behindState", () => {
  it("says nothing when there is no month yet", () => {
    expect(behindState(null, on(10)).wellBehind).toBe(false);
  });

  it("holds off until there are enough elapsed days to mean anything", () => {
    // Everything missing, but only a handful of days have happened.
    const few = coverage([d(1), d(2), d(3)], []);
    const state = behindState(few, on(4));
    expect(state.share).toBe(1);
    expect(state.wellBehind).toBe(false);
    expect(state.elapsed).toBeLessThan(MIN_DAYS);
  });

  it("does not count today against you", () => {
    // Eight days elapsed, two blank, plus today also blank. Counting today
    // would be 3/9 = 33.3% and still under; the point is that elapsed drops
    // to 8 and today's blank is excluded from the numerator too.
    const c = coverage([d(7), d(8), d(9)], [d(1), d(2), d(3), d(4), d(5), d(6)]);
    const state = behindState(c, on(9));
    expect(state.elapsed).toBe(8);
    expect(state.missing).toBe(2);
    expect(state.wellBehind).toBe(false);
  });

  it("fires once more than a third of the elapsed days are blank", () => {
    // Nine elapsed, four blank: 44%.
    const c = coverage([d(1), d(2), d(3), d(4)], [d(5), d(6), d(7), d(8), d(9)]);
    const state = behindState(c, on(10));
    expect(state.elapsed).toBe(9);
    expect(state.missing).toBe(4);
    expect(state.wellBehind).toBe(true);
  });

  it("stays quiet at exactly a third, which is not more than a third", () => {
    // Nine elapsed, three blank: exactly 33.3%.
    const c = coverage([d(1), d(2), d(3)], [d(4), d(5), d(6), d(7), d(8), d(9)]);
    const state = behindState(c, on(10));
    expect(state.share).toBeCloseTo(1 / 3, 10);
    expect(state.wellBehind).toBe(false);
  });

  it("stays quiet for somebody who is keeping up", () => {
    const c = coverage([d(9)], [d(1), d(2), d(3), d(4), d(5), d(6), d(7), d(8)]);
    expect(behindState(c, on(10)).wellBehind).toBe(false);
  });
});
