# The mastersheet

One Google Sheet, eight tabs, built from one data cut.

    # 1. run payload.sql through the Supabase MCP; the result spills to a file
    python3 extract_payload.py <spill file> > rows_live.json
    # 2. and entries.sql the same way -- a SECOND query, at entry grain
    python3 extract_payload.py <spill file> > entries_live.json
    # 3. and roster.sql -- a THIRD, the roster from the database
    python3 extract_payload.py <spill file> > roster_live.json
    # 4. fold the typed account names in, keep the org data
    python3 regen.py
    # 5. the six original tabs, then the account and report tabs
    python3 build_master.py
    python3 add_entries_tab.py
    # 6. upload as a TEMP sheet; Drive converts .xlsx to a Google Sheet
    # 7. copy each tab into the live sheet, server-side, then trash the temp

Step 2 is easy to miss and `add_entries_tab.py` is the only thing that reads
its output, so the build gets five tabs in and then stops. There are three
queries, not one.

## Anybody who logged an hour is on the roster

"Dedication vs plan" and "Not logging" are built from the roster lists, not
from the hours. Until 27 December those lists came only from the committed
`org.json`, a snapshot of the OPS employee list taken by hand -- so somebody
who joined after that snapshot was absent from both tabs while their hours sat
in Entries, Master data, Account x person and By account. The "All people" row
did not match the database and nobody reading those two tabs could see them at
all. That morning it was Maryem Tamer, Noureldine Turky, Muhammed Magdi and
Maya Galal: 30.50 hours, invisible on the two tabs the GM and the COO read.

`roster.sql` asks the database who everybody is, and `regen.py` adds anyone
with hours who is not already in `org.json`. org.json still wins wherever it
carries a value -- its team labels and reporting lines are curated -- and the
database only fills what is missing.

Only people **with hours** are added. The database says around 139 people are
expected to log; `org.json` carries the 27 of the pilot. Pulling in all of them
would quietly turn the chase list into a company-wide one, which is Noor's call
rather than a side effect of closing a reporting gap. `regen.py` prints a
`note:` line counting the difference so the gap stays visible.

`regen.py` now also asserts that every email with hours appears on the roster,
and fails the build if not. That is the check that was missing: the refresh
happily wrote a workbook whose "All people" row was 30.50 hours short.

## One human, one name

The Manager column is typed by People & Culture against a person's legal name;
the Person column is the name the timesheet shows. So the same colleague
appears twice over -- "Ramy Kamel Mohamed Taher Omar" manages eight people and
"Ramy Kamel Omar" logs the hours. Two managers also arrived under two spellings
of their own legal name, which made one manager with two reports look like two
managers with one each. Forty-three manager strings stood for thirty-nine
people.

`names.py` resolves a typed name against the roster. These are transliterations
from Arabic, where one name has several defensible spellings -- Abd Elwahab and
Abdelwahab, Hussein and Hussien, Mohamed and Mohammed -- so it normalises the
transliteration before comparing, and compares by tokens as well as by whole
strings, because the middle of a full name is so often dropped.

It refuses to guess: a match must clear a threshold, beat the runner-up by a
margin, and agree on the first name. That is what keeps Sara Ibrahim and Sarah
Ghaleb, the two Rahmas, and Marina Youssef and Marina Wagih apart. Anything it
cannot settle keeps the name People & Culture typed and is printed, so a real
gap is visible rather than filed under whoever it resembles.

Two managers stay as typed because they are not on the roster at all. Both are
leavers. That is the correct answer, not a bug.

The one inconsistency still in the workbook is the **Team** column, which mixes
pilot labels named after a lead ("Ramy Kamel", "Marina", "Nadia") with real
team names ("AMCC KSA", "AMCC REG UAE"). Those pilot labels come from
`org.json` and are curated, so they are left alone; unifying them is a decision
about what that column is for, not a spelling fix.

## "Report entries" is for the artifact, and nothing else

The weekly report read its "Timesheet entries" source straight out of Entries.
On 27 December that stopped loading: the tab had reached 2,906 rows and the
fetch came back at 483 KB, past what the platform hands to a page, so none of
it arrived and the volume-over-time chart went blank. Master data, at 64 KB,
still loaded -- which puts the limit between the two. Repeating the call does
not help; the input has to get smaller.

So `add_entries_tab.py` writes a ninth tab cut to what the report's own code
reads. Of the thirteen columns on Entries it touches seven -- Date, Month,
Person, Market, Status, Hours and "Account came from" -- and every calculation
that reads the source is a recent-window one, so the tab carries 45 days.
982 rows, about 83 KB.

Entries itself is untouched: every row, every column, still what people pivot,
and the cover's Excel export still carries the lot.

Two things to know if you change it. The column names must stay identical to
Entries, because the report addresses them by name and reads this tab with no
edit to its page. And the month filter on the report is built from Master data,
which carries every month -- so picking a month older than the window leaves
the four entries-based sections empty while the rest still show figures. Those
four are all recency views (fourteen days, this week against last, days since
last logged, the latest month's quality split), so the window has to cover a
fortnight that straddles the turn of a month; 45 days does, with room spare.
The build asserts the slice stays under 200 KB and tells you to shorten
`WINDOW_DAYS` if it ever does not.

## Noor is not in the report

Both queries exclude `noor.hussam@kijamii.com`. Her standing instruction, and
it covers every month -- the ones already logged, this one, and whatever she
logs later -- so it lives in the build rather than as a tidy-up of the sheet,
which the next refresh would silently undo.

It filters the REPORT only. Nothing is deleted: her entries stay in
`ts_entries`, she keeps filling her own timesheet, and the app still shows them
to her. The mastersheet and everything downstream of it leave her out.

The filter takes effect on the next refresh. Until one runs, the live sheet
still carries whatever it was last built with.

## What is committed and what is rebuilt

Only `org.json` is committed: the durable org data from the OPS list --
reporting lines, planned dedication, function, entity, sub-unit -- which does
not move intraday. Everything else here is a data cut and is ignored by git.

`regen.py` writes `data.json`, so a fresh container does not have one. It falls
back to `org.json` when `data.json` is absent, which is the only reason the
scheduled refresh can run at all: its first attempt died on a missing
`data.json` before reaching the sheet.

When somebody joins the pilot, or a reporting line changes, edit `org.json`.
Editing `data.json` works until the next refresh overwrites it.

Use `/usr/local/bin/python3.13` -- it is the only interpreter here with openpyxl.

## Why the payload comes back as a file

`payload.sql` returns a single JSON array, so the result is too large to read
inline and gets written to a file. That is deliberate. Reading 400 rows of hours
back by hand invites a lost digit, and these figures go to the General Manager.
Parsing the file instead means the numbers are never retyped. Every build asserts
the folded total equals the live total before it writes anything.

## The Entries tab is built to be pivoted

It is one tidy table at date grain: headers on row 1, data from row 2, one value
per cell, nothing merged, no title above the headers. That last part is not
cosmetic -- a pivot table cannot read a sheet with a preamble, and it cannot
read a cross-tab at all.

The first version of this was a cross-tab: accounts down, people across, SUMIFS
in every cell, headers rotated ninety degrees. It looked like an answer and was
a dead end -- you cannot pivot a pivot, slice it another way, or add a dimension
to it. It was replaced with flat rows, and the slicing left to whoever opens it.

Date, week starting and month are each their own column so grouping by any of
them needs no formula. The working week starts on Sunday, so `Week starting`
does too. What someone typed into the Other box is kept beside the account it
resolved to, so a mapping can always be checked against the raw string.

Do not add a title row to this tab.

## Account x person is back, built differently

Deleting it was the wrong fix. It was unusable because it was a cross-tab of
SUMIFS with headers rotated ninety degrees and a control cell driving every
figure -- not because a person-by-account view is a bad thing to want.

It is now plain values, headers on row 1, names written straight across, and
the month is a **column** rather than a setting. Filter column A for
"All months" or for one month. That reads as a matrix, filters like a table,
and a pivot can still consume it -- so it does not have to be chosen over the
Entries tab.

Every build asserts the matrix totals equal the live total before writing.

## Accounts, not spellings

Rows whose client is the Other placeholder are resolved through
`../accounts/`: nine spellings of Arla become one account of 516 hours, and a
typed name that is already in the dropdown joins the real client. Markets
gap-fill only -- a market the person logged is never overwritten, and the
attribution in `markets.tsv` fills a blank.

`Days logged` on Master data is the largest of the folded rows, not their sum:
spellings of one account by one person in one month overlap on dates, so the
true count sits between the two and the larger is the safer claim.

## Figures in the Read me

They compute from the data. They were hardcoded once and had drifted within the
day -- a tab telling the General Manager that 19% of hours lack a market while
the real figure was 26% is worse than no tab.

## The link must never change

The live sheet is

    1aZyYJCwkrnlp7WjAGhKpHjVbsvYY6rhrtEiR_f0XpVA

and that id is the deliverable as much as the numbers are. It is what the
General Manager has open. Do not upload a replacement and hand over a new
link -- that happened three times in one afternoon and was rightly called out.

The Drive connector cannot write into an existing sheet's content, only its
metadata, which is what made this look impossible. The Google Sheets connector
can. With it on, the flow is:

1. upload the built .xlsx as a throwaway Google Sheet,
2. `copy_sheet_to_another_spreadsheet` each tab into the live sheet -- this is
   server-side, so no cell values pass through the model and 1,985 rows cost
   nothing,
3. one `update_spreadsheet` batch to delete the old tabs, strip "Copy of " from
   the new ones, set their order, and reset the file title,
4. trash the throwaway.

Deleting the old tabs and renaming the copies must be in a SINGLE batch: the
names collide otherwise, and a batch applies all-or-nothing.

Writing the cells directly with `update_values` is the obvious alternative and
is the wrong one here: the Entries tab alone is ~26,000 cells, which would have
to be emitted as tool input.

## But replacing the tabs changes every tab id

The file id survives this flow. The **tab** ids do not: deleting a tab and
renaming a copy into its place mints a new `gid`, every refresh.

That breaks every deep link into the sheet. The weekly report artifact carries
nine `#gid=` links -- one per chart, plus Open Master sheet -- and all nine
pointed at deleted tabs within a day of being written. The sheet looked
perfect; the links opened nothing.

So after any refresh, the artifact's dataset `link` fields and the `gid=` hrefs
in its page HTML have to be remapped to the new ids. A refresh that skips this
leaves a report whose figures are right and whose every click is dead.

The real fix is not to replace the tabs at all: copy the built tabs in, then
`copyPaste` their ranges into the **existing** tabs and delete the copies. The
originals keep their ids and nothing downstream has to be remapped. That is
not what this flow does yet.

## Cross-tab formulas must be bounded

Never write `'Master data'!$J:$J` in a formula. Excel accepts the whole-column
form, but converting the .xlsx to a Google Sheet turns it into a reference
Sheets then refuses — `SUMIFS` returns `#N/A` with "Argument must be a range".
Written as `'Master data'!$J$2:$J$1000` it works in both.

This is not cosmetic. It silently emptied **Dedication vs plan** and
**By account** — the two tabs the General Manager would actually open — leaving
`#N/A` in every hours column while the rest of the workbook looked perfect.
The build does not catch it, because the file is correct until Drive converts
it. After any upload, read one cell from each of those tabs and check it is a
number.

### The same `#N/A` has a second cause, and bounding does not fix it

A copied tab brings its cached values with it. When a tab is copied into the
live sheet while the tab it references is still the *old* one about to be
deleted, its formulas cache `#N/A` — "Argument must be a range" — and keep
showing it afterwards, even though the formula text is correct and bounded.

The two look identical in the sheet, so tell them apart before fixing: write
`=SUM('Master data'!$J$2:$J$1000)` into a spare cell. If it returns the total,
the ranges are fine and the error is stale; if it errors too, the ranges are
the problem.

A stale cache clears when the formula is rewritten. A `findReplace` across
formulas that makes a real change to every one of them -- `$1000` to `$999`,
say, which still covers the data -- does it in one pass. Then read both tabs
back again.

The Unattributed column has a related trap: a row with no market carries a
**blank** market cell, not the word "Unattributed", so its criterion is `""`.
With the word, every person reads 0.00 unattributed hours and their
attributable total silently excludes a quarter of the agency's time.
