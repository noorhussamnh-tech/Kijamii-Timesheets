/**
 * Whether somebody is far enough behind this month to be shown the dog.
 *
 * "More than a third of the month unfilled" needs two things pinning down
 * before it means anything, and both of them decide whether this is a joke or
 * an irritation.
 *
 * **A third of what.** Not of the whole month: on the 2nd of January everybody
 * has 95% of the month unfilled, because the month has not happened yet. It is
 * a third of the working days that have actually been and gone.
 *
 * **Today does not count against you.** It is the day you are most likely to
 * be about to fill in -- that is what this page is for -- and counting it
 * would mean the dog appears every morning before anybody has had a chance to
 * type anything, which is both unfair and the fastest way to make it
 * invisible.
 *
 * There is also a floor. Without one, the second working day of the month with
 * nothing on it is "100% unfilled" and the whole agency gets the dog on the
 * 2nd. `MIN_DAYS` is a week and a bit of real evidence, which is the point at
 * which being behind is a pattern rather than a Tuesday.
 */
import type { MonthCoverage } from "@/lib/domain/coverage";
import { toDateKey } from "@/lib/domain/week";

/** Elapsed working days needed before the share means anything. */
export const MIN_DAYS = 6;

/** Unfilled share above this is "well behind". A third, as asked for. */
export const THRESHOLD = 1 / 3;

export interface BehindState {
  /** Working days this month, excluding today, that have nothing on them. */
  missing: number;
  /** Working days this month, excluding today. */
  elapsed: number;
  /** 0 to 1. The share of those days with nothing logged. */
  share: number;
  /** Far enough behind, over enough days, to be worth saying something about. */
  wellBehind: boolean;
}

export function behindState(coverage: MonthCoverage | null, today: Date = new Date()): BehindState {
  const none: BehindState = { missing: 0, elapsed: 0, share: 0, wellBehind: false };
  if (!coverage) return none;

  const todayKey = toDateKey(today);
  const missing = coverage.missing.filter((day) => day !== todayKey).length;
  // `workingDaysSoFar` counts today when today is a working day, which it is
  // exactly when the month's own lists mention it.
  const todayCounted = coverage.missing.includes(todayKey) || coverage.logged.includes(todayKey);
  const elapsed = coverage.workingDaysSoFar - (todayCounted ? 1 : 0);

  if (elapsed <= 0) return none;
  const share = missing / elapsed;
  return { missing, elapsed, share, wellBehind: elapsed >= MIN_DAYS && share > THRESHOLD };
}
