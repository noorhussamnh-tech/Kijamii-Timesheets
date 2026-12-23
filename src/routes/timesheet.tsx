import { useEffect, useMemo, useRef, useState } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { subDays } from "date-fns";
import { AlertCircle } from "lucide-react";

import { AppShell } from "@/components/AppShell";
import { BehindMeme } from "@/components/BehindMeme";
import { Confetti } from "@/components/Confetti";
import { DailyNote } from "@/components/DailyNote";
import { DayNav } from "@/components/DayNav";
import { DayStrip } from "@/components/DayStrip";
import { FestiveGreeting } from "@/components/FestiveGreeting";
import { NewYearSparkle, isNewYearSeason } from "@/components/NewYearSparkle";
import { SaveIndicator } from "@/components/SaveIndicator";
import { StatusBadge } from "@/components/StatusBadge";
import { SubmitDialog } from "@/components/SubmitDialog";
import { SummaryBar } from "@/components/SummaryBar";
import { TimesheetGrid } from "@/components/TimesheetGrid";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/lib/auth";
import { fetchMyLoggedDays } from "@/lib/data/api";
import { monthCoverage, recentDays, type DayCoverage } from "@/lib/domain/coverage";
import { missingFields } from "@/lib/domain/validation";
import { CELEBRATION } from "@/lib/viz/palette";
import { dayLabel, toDateKey } from "@/lib/domain/week";
import { useTimesheet } from "@/lib/timesheet-store";

export const Route = createFileRoute("/timesheet")({
  head: () => ({
    meta: [
      { title: "My Week — Kijamii Timesheets" },
      {
        name: "description",
        content: "Log hours a day at a time, against the client and the work they went to.",
      },
      { property: "og:title", content: "My Week — Kijamii Timesheets" },
      {
        property: "og:description",
        content:
          "Day-by-day time entry for Kijamii teams, with saved drafts and the last 30 days to hand.",
      },
    ],
  }),
  component: MyTimesheet,
});

function TimesheetPage() {
  const {
    rowIssues,
    weekIssues,
    showErrors,
    saveError,
    config,
    weekKey,
    addDay,
    visibleDates,
    entries,
    loading,
  } = useTimesheet();
  const { status: authStatus } = useAuth();

  const [confirmOpen, setConfirmOpen] = useState(false);
  // Evaluated once, when the page is opened. Reading the date on every render
  // would also work and would be a lie: it would mean the sweep could appear
  // halfway through somebody's Tuesday because a clock ticked past midnight.
  const [sparkle] = useState(() => isNewYearSeason());
  // Submitting is the moment somebody actually finishes something here, so it
  // is the moment worth marking. Unlike the milestones on My Time this is not
  // rationed: sending your week is an achievement every week.
  const [justSubmitted, setJustSubmitted] = useState(0);

  /*
   * A burst for every entry, the moment it becomes a complete one.
   *
   * Completion rather than the press of "+ Row": a blank row is an intention,
   * and celebrating it would fire before anything had been logged and then
   * stay silent for the part that is actually work.
   *
   * The ids already celebrated are kept so a row that is edited afterwards --
   * or briefly emptied and filled again -- does not fire twice for the same
   * entry.
   */
  const [justLogged, setJustLogged] = useState(0);
  const celebrated = useRef<Set<string> | null>(null);

  useEffect(() => {
    // Forget everything while a week is in flight. The first snapshot after it
    // lands is history, not achievement: without this, opening a week that was
    // filled in last Tuesday would set off a burst for every row in it.
    if (loading) {
      celebrated.current = null;
      return;
    }

    const complete = entries.filter((row) => missingFields(row).length === 0).map((row) => row.id);

    if (celebrated.current === null) {
      celebrated.current = new Set(complete);
      return;
    }

    const fresh = complete.filter((id) => !celebrated.current!.has(id));
    if (fresh.length === 0) return;
    for (const id of fresh) celebrated.current.add(id);
    setJustLogged((n) => n + 1);
  }, [entries, loading]);
  const navigate = useNavigate();

  // Fetched here rather than inside each component, so the note above and the
  // strip below are one request and can never disagree with each other.
  const [loggedDays, setLoggedDays] = useState<DayCoverage[] | null>(null);
  const month = new Date();

  useEffect(() => {
    if (authStatus !== "ready") return;
    let cancelled = false;

    // Thirty days back, which is what the strip shows and what the note reads.
    void fetchMyLoggedDays(toDateKey(subDays(month, 29)), toDateKey(month))
      .then((rows) => {
        if (!cancelled) setLoggedDays(rows);
      })
      .catch(() => {
        // Neither the note nor the strip is worth taking the timesheet down for.
        if (!cancelled) setLoggedDays([]);
      });

    return () => {
      cancelled = true;
    };
    // Re-read when the week changes, so submitting a day updates both.
  }, [authStatus, weekKey]);

  const coverage = useMemo(
    () => (loggedDays ? monthCoverage(month, loggedDays, config.workDays) : null),
    [loggedDays, config.workDays],
  );

  const strip = useMemo(
    () => (loggedDays ? recentDays(loggedDays, config.workDays) : null),
    [loggedDays, config.workDays],
  );

  const issueCount = rowIssues.length + weekIssues.length;

  /*
   * Bring a flagged row onto the screen before complaining about it.
   *
   * The grid shows today plus whatever has been revealed, so a row on another
   * day of the same week is validated but invisible. Being told that three
   * rows are incomplete, while one complete row is all that can be seen, is a
   * dead end -- the fix is somewhere the page never mentions.
   */
  useEffect(() => {
    if (!showErrors) return;
    for (const date of new Set(rowIssues.map((issue) => issue.date))) {
      if (!visibleDates.includes(date)) addDay(date);
    }
  }, [showErrors, rowIssues, visibleDates, addDay]);

  return (
    <>
      {/* Once per arrival on the page, not once per render -- the initialiser
          runs on mount and never again, so autosaves and keystrokes do not
          each buy another sweep. Out of season it is false and the component
          renders nothing. */}
      {sparkle && <NewYearSparkle fire />}
      {/* The same greeting the sign-in page shows, and for the same days.
          Everybody who opens the timesheet gets it, whatever their month
          looks like -- it is a season, not a verdict, so it is deliberately
          independent of the clip below. It never blocks the page: the grid
          stays usable underneath and it closes itself when the clip ends. */}
      <FestiveGreeting />
      {justSubmitted > 0 && <Confetti key={`sent-${justSubmitted}`} fire palette={CELEBRATION} />}
      {/* Keyed by the counter so the tenth entry of the day gets its own burst
          rather than reusing a layer that has already fallen. */}
      {justLogged > 0 && <Confetti key={`row-${justLogged}`} fire palette={CELEBRATION} />}
      <div className="space-y-4 pb-2">
        <DailyNote coverage={coverage} />
        {/* Only here. Never the team page and never the admin overview --
            nobody's manager sees somebody else's dog. */}
        <BehindMeme coverage={coverage} />
        <DayNav />
        <DayStrip days={strip} />

        {saveError && (
          <p className="flex items-start gap-2 rounded-lg border border-destructive/30 bg-destructive/5 px-3 py-2 text-[12px] font-medium text-destructive">
            <AlertCircle className="mt-0.5 size-3.5 shrink-0" /> {saveError}
          </p>
        )}

        {showErrors && issueCount > 0 && (
          <div className="rounded-lg border border-destructive/30 bg-destructive/5 p-3">
            <p className="flex items-center gap-2 text-[13px] font-semibold text-destructive">
              <AlertCircle className="size-4" />
              {issueCount} item{issueCount > 1 ? "s" : ""} need attention before submitting
            </p>
            <ul className="mt-1.5 space-y-1 pl-6 text-[12px] text-destructive/90">
              {weekIssues.map((issue) => (
                <li key={`${issue.code}-${issue.date ?? ""}`} className="list-disc">
                  {issue.message}
                </li>
              ))}
              {/* Named by day rather than numbered. "Row 2" counted problems,
                  not rows on the page, so it pointed at nothing. */}
              {rowIssues.slice(0, 5).map((issue) => (
                <li key={issue.entryId} className="list-disc">
                  <button
                    type="button"
                    onClick={() => addDay(issue.date)}
                    className="text-left underline underline-offset-2 hover:no-underline"
                  >
                    <span className="font-semibold">{dayLabel(issue.date)}</span> — {issue.message}
                  </button>
                </li>
              ))}
              {rowIssues.length > 5 && (
                <li className="list-disc">
                  and {rowIssues.length - 5} more row{rowIssues.length - 5 === 1 ? "" : "s"}.
                </li>
              )}
            </ul>
          </div>
        )}

        <div className="flex flex-wrap items-center gap-2">
          <span className="ml-auto text-[11px] text-muted-foreground">
            <span className="text-brand">*</span> Required · Hours in 0.25 steps · Up to 16h per day
          </span>
        </div>

        <TimesheetGrid />
      </div>

      <SummaryBar onSubmit={() => setConfirmOpen(true)} />
      <SubmitDialog
        open={confirmOpen}
        onOpenChange={setConfirmOpen}
        onConfirmed={(outcome) => {
          // Leaving for the confirmation page is only right when there is
          // nothing left to do here. With rows still waiting, walking the
          // person away from the timesheet is the last thing that helps --
          // they stay, the burst still fires for what they did send, and the
          // waiting rows are outlined behind it.
          if (outcome.held === 0) {
            void navigate({ to: "/submitted" });
            return;
          }
          if (outcome.filed > 0) setJustSubmitted((n) => n + 1);
        }}
      />
    </>
  );
}

function MyTimesheet() {
  return (
    <AppShell
      title="My Week"
      actions={
        <div className="hidden items-center gap-2 sm:flex">
          <TimesheetStatus />
        </div>
      }
    >
      <TimesheetPage />
    </AppShell>
  );
}

function TimesheetStatus() {
  const { status } = useTimesheet();
  return (
    <>
      <StatusBadge status={status} />
      <SaveIndicator />
    </>
  );
}
