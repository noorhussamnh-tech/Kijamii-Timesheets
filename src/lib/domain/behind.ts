/**
 * Whether somebody has gaps in this month, and therefore which clip they get.
 *
 * Two states and nothing in between: anything missing at all, or a month with
 * no gaps in it. The earlier version had thresholds -- a third of the month,
 * more than a working week -- and they turned out to collide: by the 23rd of a
 * month there were sixteen elapsed working days, "more than a third" needed
 * six blanks and "more than a week" also needed six, so one tier swallowed the
 * other and one of the clips could never appear at all. Two plain states
 * cannot do that to each other.
 *
 * **Today never counts against you.** It is the day you are most likely to be
 * about to fill in -- that is what the page is for -- and counting it would
 * mean everybody is "behind" every morning before they have typed anything,
 * which is both unfair and the fastest way to make the whole thing invisible.
 *
 * For the same reason a month with no elapsed working days yet reports
 * nothing rather than a clean sweep: "every day is in" on the first morning of
 * the month is not praise, it is an empty calendar.
 */
import type { MonthCoverage } from "@/lib/domain/coverage";
import { toDateKey } from "@/lib/domain/week";

/**
 * `behind` -- at least one elapsed working day this month has nothing on it.
 * `complete` -- every elapsed working day has hours.
 * `none` -- the month has not started yet, so neither is true.
 */
export type BehindTier = "behind" | "complete" | "none";

export interface BehindState {
  /** Working days this month, excluding today, that have nothing on them. */
  missing: number;
  /** Working days this month, excluding today. */
  elapsed: number;
  /** 0 to 1. The share of those days with nothing logged. */
  share: number;
  tier: BehindTier;
}

export function behindState(coverage: MonthCoverage | null, today: Date = new Date()): BehindState {
  const none: BehindState = { missing: 0, elapsed: 0, share: 0, tier: "none" };
  if (!coverage) return none;

  const todayKey = toDateKey(today);
  const missing = coverage.missing.filter((day) => day !== todayKey).length;
  // `workingDaysSoFar` counts today when today is a working day, which it is
  // exactly when the month's own lists mention it.
  const todayCounted = coverage.missing.includes(todayKey) || coverage.logged.includes(todayKey);
  const elapsed = coverage.workingDaysSoFar - (todayCounted ? 1 : 0);

  if (elapsed <= 0) return none;

  return {
    missing,
    elapsed,
    share: missing / elapsed,
    tier: missing > 0 ? "behind" : "complete",
  };
}
