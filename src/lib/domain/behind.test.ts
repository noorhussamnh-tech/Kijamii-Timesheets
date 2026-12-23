import { describe, expect, it } from "vitest";

import { behindState } from "@/lib/domain/behind";
import type { MonthCoverage } from "@/lib/domain/coverage";

/**
 * Two things decide whether this is a joke or an irritation: that today is
 * never counted against you, and that the two states can never both be true.
 * So those are what is tested.
 *
 * Counting today would mean everybody is "behind" every morning before they
 * have typed anything -- on the page whose whole purpose is typing it in --
 * and the surest way to make a nudge invisible is to show it to everybody all
 * the time. The old version of this file tested thresholds that no longer
 * exist; they were removed because they collided (see the module's own notes).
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
    expect(behindState(null, on(10)).tier).toBe("none");
  });

  it("says nothing before any working day has elapsed", () => {
    // The first morning of the month: today is the only day on the list, and
    // today never counts. "Every day is in" here would be praise for an empty
    // calendar.
    const state = behindState(coverage([d(1)], []), on(1));
    expect(state.elapsed).toBe(0);
    expect(state.tier).toBe("none");
  });

  it("fires on a single missed day", () => {
    const c = coverage([d(1)], [d(2), d(3), d(4), d(5), d(8)]);
    const state = behindState(c, on(9));
    expect(state.missing).toBe(1);
    expect(state.tier).toBe("behind");
  });

  it("fires the same way when most of the month is blank", () => {
    const missing = Array.from({ length: 9 }, (_, i) => d(i + 1));
    const state = behindState(coverage(missing, [d(11), d(12)]), on(14));
    expect(state.missing).toBe(9);
    expect(state.tier).toBe("behind");
  });

  it("does not count today against you", () => {
    // Nine days on the lists, today among them and blank. Today drops out of
    // both the count and the total, so a spotless record stays spotless.
    const c = coverage([d(9)], [d(1), d(2), d(3), d(4), d(5), d(6), d(7), d(8)]);
    const state = behindState(c, on(9));
    expect(state.elapsed).toBe(8);
    expect(state.missing).toBe(0);
    expect(state.tier).toBe("complete");
  });

  it("still counts yesterday against you when today is blank too", () => {
    const c = coverage([d(8), d(9)], [d(1), d(2), d(3), d(4), d(5), d(6), d(7)]);
    const state = behindState(c, on(9));
    expect(state.elapsed).toBe(8);
    expect(state.missing).toBe(1);
    expect(state.tier).toBe("behind");
  });

  it("congratulates a month with no gaps in it", () => {
    const logged = Array.from({ length: 9 }, (_, i) => d(i + 1));
    const state = behindState(coverage([], logged), on(10));
    expect(state.missing).toBe(0);
    expect(state.share).toBe(0);
    expect(state.tier).toBe("complete");
  });

  it("never reports both states, so two clips cannot stack", () => {
    // Every shape of month: one state or neither, never two.
    for (let elapsed = 0; elapsed <= 22; elapsed += 1) {
      for (let blanks = 0; blanks <= elapsed; blanks += 1) {
        const missing = Array.from({ length: blanks }, (_, i) => d(i + 1));
        const logged = Array.from({ length: elapsed - blanks }, (_, i) => d(i + blanks + 1));
        const { tier } = behindState(coverage(missing, logged), on(elapsed + 1));
        expect(["behind", "complete", "none"]).toContain(tier);
        if (elapsed === 0) expect(tier).toBe("none");
        else expect(tier).toBe(blanks > 0 ? "behind" : "complete");
      }
    }
  });
});
