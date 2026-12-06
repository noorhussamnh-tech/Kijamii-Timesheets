# The mastersheet

One Google Sheet, eight tabs, built from one data cut.

    # 1. run payload.sql through the Supabase MCP; the result spills to a file
    python3 extract_payload.py <spill file> > rows_live.json
    # 2. fold the typed account names in, keep the org data
    python3 regen.py
    # 3. the six original tabs, then the two account tabs
    python3 build_master.py
    python3 add_entries_tab.py
    # 4. upload as a TEMP sheet; Drive converts .xlsx to a Google Sheet
    # 5. copy each tab into the live sheet, server-side, then trash the temp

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

The Unattributed column has a related trap: a row with no market carries a
**blank** market cell, not the word "Unattributed", so its criterion is `""`.
With the word, every person reads 0.00 unattributed hours and their
attributable total silently excludes a quarter of the agency's time.
