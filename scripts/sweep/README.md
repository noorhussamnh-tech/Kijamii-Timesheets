# The daily sweep

Runs every morning at 09:46 Cairo, seven days a week, as the first step of the
`Timesheet sweep + adoption report` routine. It runs before the report is built,
in the same session, so anything it fixes is already fixed by the time the page
and the mail are made from the data.

Seven days is deliberate. The working week is Sunday to Thursday, but 214 h of
weekend work has been logged since launch and a fault introduced on a Thursday
evening should not wait until Sunday to be found. What changes at the weekend is
only who hears about it: Friday and Saturday are silent unless the sweep raises
an alarm or fixes something, because an adoption report on a day nobody worked
is noise, and noise is how a daily mail stops being read.

    checks.sql   -- one query over the live database, returns a JSON array of findings
    sweep.py     -- cross-checks the report's own payload, reads leave.json, writes the mail

## Why it exists

A scan on 26 November 2026 found four faults that had been running unnoticed,
two of them for over a month:

| What was wrong | How long | Cost |
|---|---|---|
| Two people logging below a lead were outside the cohort rule | since launch | 343 h in no view at all |
| Khaled Khafagy marked on leave while logging | 4 weeks | a working person and his capacity dropped from every headline |
| Weekend hours filtered out of three windows | since launch | 214 h present in one block, absent from three |
| Month-to-date and month-over-month summing the same month differently | 3 days | the page contradicted itself by 100 h |

None of them announced itself. Every one would have been caught on day one by a
query that took under a second to run. That is the whole argument for this
directory.

## What it looks for

`checks.sql` carries the data checks, each tagged `alarm` or `watch`:

- **alarm** — somebody's work is invisible to the report, or the data cannot be
  true: a person logging outside the cohort, an email shared by two people, an
  entry in the future, more than 24 h in a day, a client reference pointing at
  nothing, a submitted row with no submission time, the backfill window closed.
- **watch** — nothing is broken, the data is just unfinished: drafts against a
  closed month, rows saved without hours, entries that cannot be submitted for
  want of a project type, hours booked to a placeholder instead of a client,
  blank Entity in the OPS list.

`sweep.py` adds the checks that can only be made against the built report, and
these are the ones that would have caught the fourth fault above:

- the month-to-date panes and the month-over-month row must sum the same month
  to the same number, and assume the same capacity;
- the months cannot hold more hours than exist in total;
- the like-for-like window must have the same number of elapsed working days as
  the month it is compared against;
- everybody in the cohort has a name, a team and a non-zero capacity.

It also re-reads `leave.json` and flags anybody on it who has logged in the last
ten days. That one is tagged `fix`: the routine is expected to correct it and
commit, not to report it and move on.

## Who hears about what

Nothing this directory produces is ever seen by anyone but Noor. The daily mail
to her and her two colleagues is a single line and a link to the page; it
carries no figures and no mention of a check, an alarm or a fix, because it is a
business report from her to her team and not a status report about the tooling.

When the sweep finds anything at all, the group mail is not sent and the page is
not published. A private mail goes to Noor alone with the detail, and the report
waits until the data is right. A late report costs a day. A report that explains
its own faults to her colleagues costs her more than that, which is the lesson
of 30 November: a check asserted that the like-for-like window must have as many
working days as the current month, November had 22 and October only ever had 21,
and the mail went out to all three of them with NEEDS ATTENTION in the subject
over a fault that did not exist.

So a check that can fire on correct behaviour is not a safe check. Three of them
could, and the drill in this directory now covers eight cases: the three that
misfired, the genuine split that prompted the sweep in the first place, and the
boundaries either side of each.

## What it will not do

It reads. It never writes to the application database, never runs a migration,
and never submits anybody's draft for them. The only thing it may change is
`leave.json`, and only to take off somebody who is demonstrably at their desk.

## Keeping it honest

The cohort rule in `checks.sql` is a copy of the one in
`../adoption-report/query.sql`. If that rule changes, change it in both — a
stale copy here will confidently report that the report is wrong when it is the
sweep that is out of date.
