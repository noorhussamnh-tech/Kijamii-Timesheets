# The mastersheet

One Google Sheet, eight tabs, built from one data cut.

    # 1. run payload.sql through the Supabase MCP; the result spills to a file
    python3 extract_payload.py <spill file> > rows_live.json
    # 2. fold the typed account names in, keep the org data
    python3 regen.py
    # 3. the six original tabs, then the two account tabs
    python3 build_master.py
    python3 add_account_tabs.py
    # 4. upload; Drive converts .xlsx to a Google Sheet

Use `/usr/local/bin/python3.13` -- it is the only interpreter here with openpyxl.

## Why the payload comes back as a file

`payload.sql` returns a single JSON array, so the result is too large to read
inline and gets written to a file. That is deliberate. Reading 400 rows of hours
back by hand invites a lost digit, and these figures go to the General Manager.
Parsing the file instead means the numbers are never retyped. Every build asserts
the folded total equals the live total before it writes anything.

## The two account tabs

**Entries by account** is one flat table, every person against every account by
month, with what was typed in the Other box kept beside the account it resolved
to. Filter it; do not restructure it.

**Account x person** is the matrix, built from SUMIFS over that table with the
month in `B3`. One build answers every month, and adding a month needs no
rebuild.

A tab per account was the other option. It would have meant 60 tabs today and a
rebuild every time a pitch landed.

## Accounts, not spellings

Rows whose client is the Other placeholder are resolved through
`../accounts/`: nine spellings of Arla become one account of 516 hours, and a
typed name that is already in the dropdown joins the real client. Markets
gap-fill only -- a market the person logged is never overwritten, and the
attribution in `markets.tsv` fills a blank.

`Days logged` on Master data is the largest of the folded rows, not their sum:
spellings of one account by one person in one month overlap on dates, so the
true count sits between the two and the larger is the safer claim.
