import { describe, expect, it } from "vitest";

import { behindState, MIN_DAYS, WEEK } from "@/lib/domain/behind";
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
    // Everything missing, but only two days have actually happened.
    const few = coverage([d(1), d(2)], []);
    const state = behindState(few, on(3));
    expect(state.share).toBe(1);
    expect(state.wellBehind).toBe(false);
    expect(state.elapsed).toBeLessThan(MIN_DAYS);
  });

  it("never fires on a single missed day, at any point in the month", () => {
    // This is the property the floor exists to guarantee, so it is checked
    // across the whole month rather than at one convenient length.
    for (let elapsed = MIN_DAYS; elapsed <= 22; elapsed += 1) {
      const missing = [d(1)];
      const logged = Array.from({ length: elapsed - 1 }, (_, i) => d(i + 2));
      const state = behindState(coverage(missing, logged), on(elapsed + 1));
      expect(state.elapsed).toBe(elapsed);
      expect(state.wellBehind).toBe(false);
    }
  });

  it("bites as early as three elapsed days, with two of them blank", () => {
    const c = coverage([d(1), d(2)], [d(3)]);
    const state = behindState(c, on(4));
    expect(state.elapsed).toBe(3);
    expect(state.missing).toBe(2);
    expect(state.wellBehind).toBe(true);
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

  it("escalates to the week tier once more than a working week is blank", () => {
    const missing = Array.from({ length: WEEK + 1 }, (_, i) => d(i + 1));
    const logged = Array.from({ length: 6 }, (_, i) => d(i + 8));
    const state = behindState(coverage(missing, logged), on(20));
    expect(state.missing).toBe(WEEK + 1);
    expect(state.tier).toBe("week");
  });

  it("stays on the month tier at exactly a working week", () => {
    const missing = Array.from({ length: WEEK }, (_, i) => d(i + 1));
    const logged = Array.from({ length: 6 }, (_, i) => d(i + 8));
    const state = behindState(coverage(missing, logged), on(20));
    expect(state.missing).toBe(WEEK);
    expect(state.tier).toBe("month");
  });

  // March 2027 starts on a Monday, so the 14th is a Sunday and the week of
  // the 17th runs Sun 14 to Thu 18.
  it("reports a clear week when every elapsed day of it is filled", () => {
    const logged = [d(1), d(2), d(3), d(4), d(5), d(8), d(9), d(15), d(16)];
    const state = behindState(coverage([], logged), on(17));
    expect(state.weekClear).toBe(true);
    expect(state.tier).toBe("clear");
    expect(state.wellBehind).toBe(false);
  });

  it("is not a clear week when a day of it is blank", () => {
    const logged = [d(1), d(2), d(3), d(4), d(5), d(8), d(9), d(16)];
    const state = behindState(coverage([d(15)], logged), on(17));
    expect(state.weekClear).toBe(false);
    expect(state.tier).toBe("none");
  });

  it("never congratulates somebody who is also behind", () => {
    // This week is spotless, the rest of the month is not.
    const missing = Array.from({ length: 7 }, (_, i) => d(i + 1));
    const state = behindState(coverage(missing, [d(15), d(16)]), on(17));
    expect(state.weekClear).toBe(true);
    expect(state.tier).toBe("week");
  });

  it("never reports both tiers, so two memes cannot stack", () => {
    // Deliberately deep in both states at once.
    const missing = Array.from({ length: 9 }, (_, i) => d(i + 1));
    const logged = [d(11), d(12)];
    const state = behindState(coverage(missing, logged), on(14));
    expect(state.share).toBeGreaterThan(1 / 3);
    expect(state.missing).toBeGreaterThan(WEEK);
    expect(state.tier).toBe("week");
  });
});
