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
 * 2nd.
 *
 * `MIN_DAYS` is three, which is as early as this can bite without becoming
 * silly -- and the arithmetic then guarantees the property that actually
 * matters: at three elapsed days you need **two** blank ones to exceed a
 * third, so a single missed day never triggers it, at any point in the month.
 * One missed day is a Tuesday. Two out of three is a pattern.
 */
import type { MonthCoverage } from "@/lib/domain/coverage";
import { currentWeekKey, isDateInWeek, toDateKey } from "@/lib/domain/week";

/** Elapsed working days needed before the share means anything. */
export const MIN_DAYS = 3;

/** Unfilled share above this is "behind on the month". A third, as asked for. */
export const THRESHOLD = 1 / 3;

/**
 * "More than a week unfilled" counted in working days, not calendar ones.
 *
 * The working week here runs Sunday to Thursday, so a week's worth of blanks
 * is five -- and "more than a week" is therefore six or more. Counting
 * calendar days instead would make a normal weekend look like two days of
 * backlog, which is the kind of arithmetic that gets a nudge ignored.
 */
export const WEEK = 5;

/**
 * How far behind, as one value rather than two overlapping booleans.
 *
 * Somebody six days behind is almost always also past a third of the month,
 * so these are tiers and not independent flags: without an order they would
 * both be true at once and you would get two memes stacked on top of each
 * other, which is funny precisely once. The worse state wins and the other
 * says nothing.
 */
export type BehindTier = "week" | "month" | "clear" | "none";

export interface BehindState {
  /** Working days this month, excluding today, that have nothing on them. */
  missing: number;
  /** Working days this month, excluding today. */
  elapsed: number;
  /** 0 to 1. The share of those days with nothing logged. */
  share: number;
  /** Which single state applies. Never more than one. */
  tier: BehindTier;
  /** Working days of the current week, before today, all with hours on them. */
  weekClear: boolean;
  /** Convenience for "say something at all". */
  wellBehind: boolean;
}

export function behindState(coverage: MonthCoverage | null, today: Date = new Date()): BehindState {
  const none: BehindState = {
    missing: 0,
    elapsed: 0,
    share: 0,
    tier: "none",
    weekClear: false,
    wellBehind: false,
  };
  if (!coverage) return none;

  const todayKey = toDateKey(today);
  const missing = coverage.missing.filter((day) => day !== todayKey).length;
  // `workingDaysSoFar` counts today when today is a working day, which it is
  // exactly when the month's own lists mention it.
  const todayCounted = coverage.missing.includes(todayKey) || coverage.logged.includes(todayKey);
  const elapsed = coverage.workingDaysSoFar - (todayCounted ? 1 : 0);

  if (elapsed <= 0) return none;
  const share = missing / elapsed;

  /*
   * A clean week: every working day of the current week that has already been
   * and gone has something on it.
   *
   * Today is excluded here for the same reason it is excluded everywhere else
   * in this file -- it is the day you are about to fill in, and a day that is
   * not over yet is not a gap. It does mean the praise can land on a Sunday
   * with only one day behind it, which is why it needs at least one elapsed
   * day to be true at all: "well done, nothing has happened yet" is not praise
   * worth printing.
   */
  const week = currentWeekKey(today);
  const inWeek = (day: string) => isDateInWeek(day, week) && day !== todayKey;
  const weekLogged = coverage.logged.filter(inWeek).length;
  const weekMissing = coverage.missing.filter(inWeek).length;
  const weekClear = weekLogged > 0 && weekMissing === 0;

  /*
   * One state, never two. Somebody six days behind is almost always also past
   * a third of the month, so without an order both would be true at once and
   * the page would stack memes. The worse state wins; being clear is only
   * reported when nothing is owed.
   */
  const tier: BehindTier =
    missing > WEEK
      ? "week"
      : elapsed >= MIN_DAYS && share > THRESHOLD
        ? "month"
        : weekClear
          ? "clear"
          : "none";

  return {
    missing,
    elapsed,
    share,
    tier,
    weekClear,
    wellBehind: tier === "week" || tier === "month",
  };
}
