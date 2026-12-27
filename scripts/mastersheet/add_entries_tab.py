#!/usr/bin/env python3
"""Add the Entries tab: one tidy table, at date grain, built to be pivoted.

Headers on row 1, data from row 2, one value per cell, nothing merged, no
preamble. A pivot table cannot read a sheet with a title above the headers, and
it cannot read a cross-tab at all -- so this is deliberately flat and dull, and
the slicing is left to whoever opens it.

Date, week and month are all present as their own columns so grouping by any of
them needs no formula.
"""
import json, sys, collections, datetime as dt
sys.path.insert(0, "/home/user/Kijamii-Timesheets/scripts/accounts")
import canon
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

MAP = json.load(open("/home/user/Kijamii-Timesheets/scripts/accounts/accounts.json"))
OTHER = "Other (please fill in)"
rows = json.load(open("entries_live.json"))

HEAD = Font(name="Arial", size=10, bold=True, color="FFFFFF")
INK = Font(name="Arial", size=10)
FILLH = PatternFill("solid", fgColor="1D1D1F")

def resolve(client, other, market):
    if client != OTHER:
        return client, market, "Dropdown"
    t = (other or "").strip()
    if not t:
        return "Not named (Other box blank)", market, "Typed, blank"
    if canon.INTERNAL.search(t):
        return "Internal / non-client", market, "Typed, internal"
    key = canon.match(t, MAP)
    if key:
        a = MAP["accounts"][key]
        return a["name"], market or a.get("market"), "Typed, mapped"
    return t, market, "Typed, UNMAPPED"

wb = load_workbook("Kijamii timesheet mastersheet.xlsx")
for dead in ("Entries by account", "Account x person"):
    if dead in wb.sheetnames:
        del wb[dead]
ws = wb.create_sheet("Entries")

cols = [("Date", 11), ("Week starting", 13), ("Month", 9), ("Person", 24),
        ("Email", 30), ("Account", 24), ("Market", 9), ("Project type", 16),
        ("Work type", 11), ("Status", 11), ("Hours", 9),
        ("Account came from", 17), ("As typed", 22)]
for i, (name, width) in enumerate(cols, 1):
    ws.column_dimensions[get_column_letter(i)].width = width
    c = ws.cell(row=1, column=i, value=name)
    c.font, c.fill = HEAD, FILLH
    c.alignment = Alignment(horizontal="left")

total = 0.0
for i, r in enumerate(rows, 2):
    acct, mkt, src = resolve(r["c"], r.get("o"), r.get("mk"))
    d = dt.date.fromisoformat(r["d"])
    # The working week runs Sunday to Thursday, so weeks start on Sunday.
    wk = d - dt.timedelta(days=(d.weekday() + 1) % 7)
    h = float(r["h"])
    total += h
    vals = [d, wk, r["d"][:7], r["p"], r["em"], acct, mkt or "Unattributed",
            r.get("pt") or "", r.get("wt") or "", r.get("st") or "", h,
            src, (r.get("o") or "")]
    for col, v in enumerate(vals, 1):
        c = ws.cell(row=i, column=col, value=v)
        c.font = INK
        if col in (1, 2):
            c.number_format = "yyyy-mm-dd"
        elif col == 11:
            c.number_format = "0.00"

ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(cols)), len(rows) + 1)
ws.freeze_panes = "A2"

order = ["Read me", "Entries", "Master data", "Dedication vs plan",
         "By account", "Not logging", "Data quality", "Recent entries"]
wb._sheets = [wb[n] for n in order if n in wb.sheetnames] + \
             [s for s in wb._sheets if s.title not in order]
wb.save("Kijamii timesheet mastersheet.xlsx")
print("tabs: %s" % " | ".join(wb.sheetnames))
print("Entries: %d rows, %.2f hours, headers on row 1" % (len(rows), total))
assert abs(total - sum(float(r["h"]) for r in rows)) < 0.005

# ===================================================== Account x person
# Brought back, built differently. The first version was a cross-tab of SUMIFS
# with headers rotated ninety degrees and a control cell driving every figure.
# This one is plain values with headers on row 1, and the month is a column
# rather than a setting -- so it reads as a matrix, filters like a table, and
# a pivot can still consume it.
import collections

wb = load_workbook("Kijamii timesheet mastersheet.xlsx")
if "Account x person" in wb.sheetnames:
    del wb["Account x person"]
ws = wb.create_sheet("Account x person")

cell = collections.defaultdict(float)     # (month, account, person) -> hours
tot_ap = collections.defaultdict(float)   # (month, account) -> hours
months_seen = collections.defaultdict(set)
for r in rows:
    acct, mkt, src = resolve(r["c"], r.get("o"), r.get("mk"))
    mo, who, h = r["d"][:7], r["p"], float(r["h"])
    for key in (mo, "All months"):
        cell[(key, acct, who)] += h
        tot_ap[(key, acct)] += h
        months_seen[acct].add(key)

people = sorted({r["p"] for r in rows})
rank = collections.defaultdict(float)
for (mo, acct), h in tot_ap.items():
    if mo == "All months":
        rank[acct] = h
accounts = sorted(rank, key=lambda a: -rank[a])
months = ["All months"] + sorted({r["d"][:7] for r in rows})

hdr = ["Month", "Account", "Total"] + people
for i, name in enumerate(hdr, 1):
    c = ws.cell(row=1, column=i, value=name)
    c.font, c.fill = HEAD, FILLH
    c.alignment = Alignment(horizontal="left", vertical="bottom", wrap_text=True)
    ws.column_dimensions[get_column_letter(i)].width = (11 if i == 1 else
                                                        26 if i == 2 else
                                                        10 if i == 3 else 12)
ws.row_dimensions[1].height = 42

i = 2
for mo in months:
    for acct in accounts:
        if mo not in months_seen[acct]:
            continue
        ws.cell(row=i, column=1, value=mo).font = INK
        ws.cell(row=i, column=2, value=acct).font = INK
        c = ws.cell(row=i, column=3, value=round(tot_ap[(mo, acct)], 2))
        c.font, c.number_format = Font(name="Arial", size=10, bold=True), "0.00"
        for j, who in enumerate(people):
            v = cell.get((mo, acct, who), 0.0)
            if v:
                c = ws.cell(row=i, column=4 + j, value=round(v, 2))
                c.font, c.number_format = INK, "0.00"
        i += 1

ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(hdr)), i - 1)
ws.freeze_panes = "D2"
ws.cell(row=i + 1, column=1,
        value=("Filter column A: \"All months\" gives the whole period, or pick a month. "
               "Blank means that person logged nothing on that account.")).font = \
    Font(name="Arial", size=9, color="595959")

order = ["Read me", "Entries", "Account x person", "Master data",
         "Dedication vs plan", "By account", "Not logging", "Data quality", "Report entries"]
wb._sheets = [wb[n] for n in order if n in wb.sheetnames] + \
             [s for s in wb._sheets if s.title not in order]
wb.save("Kijamii timesheet mastersheet.xlsx")
print("tabs: %s" % " | ".join(wb.sheetnames))
print("Account x person: %d rows, %d accounts, %d people"
      % (i - 2, len(accounts), len(people)))
chk = sum(v for (mo, a, p), v in cell.items() if mo == "All months")
print("matrix hours: %.2f" % chk)
assert abs(chk - sum(float(r["h"]) for r in rows)) < 0.005, "matrix lost hours"

# =================================================== Report entries (artifact)
# The slice the weekly report artifact reads, and nothing more.
#
# The report used to read its "Timesheet entries" source straight out of
# Entries. On 27 December that source stopped loading: the tab had grown to
# 2,906 rows and the fetch came back at 483 KB, which is past what the platform
# hands to a page -- so none of it arrived and the volume-over-time chart went
# blank. That is the opposite of the point: hours were being logged and the
# report had stopped showing them. Master data, at 64 KB, still loaded, which is
# what put the limit between the two.
#
# Repeating the call does not help; the input has to get smaller. Two cuts, both
# chosen against what the report's own code reads:
#
#   Columns. Of the thirteen on Entries the report touches seven -- Date, Month,
#   Person, Market, Status, Hours and "Account came from". Account, Email, Week
#   starting, Project type, Work type and As typed are read only off Master data
#   or not at all, so they are not carried here. Rows then fold together
#   wherever the seven match, 2,906 to 982.
#
#   Days. Every calculation that reads this source is a recent-window one: the
#   pulse chart draws fourteen days, "this week against last" fourteen, the
#   chase list wants the latest date, the quality split the latest month.
#   Forty-five days covers all of that with room to spare, including the awkward
#   case of a week that straddles the turn of a month, and keeps the payload
#   flat as the timesheet grows instead of creeping back over the limit.
#
# That lands at 81 KB against the 64 KB that is known to load. The column names
# match Entries exactly, so the report reads this with no change to its page.
# Entries itself keeps every row and every column -- it is what people pivot,
# and the cover's Excel export still carries the lot.
wb = load_workbook("Kijamii timesheet mastersheet.xlsx")
if "Report entries" in wb.sheetnames:
    del wb["Report entries"]
ws = wb.create_sheet("Report entries")

WINDOW_DAYS = 45
BUDGET_KB = 200          # the fetch that failed was 483 KB; Master data loads at 64

rcols = [("Date", 11), ("Month", 9), ("Person", 24), ("Market", 9),
         ("Status", 11), ("Hours", 9), ("Account came from", 17)]
for i, (name, width) in enumerate(rcols, 1):
    ws.column_dimensions[get_column_letter(i)].width = width
    c = ws.cell(row=1, column=i, value=name)
    c.font, c.fill = HEAD, FILLH
    c.alignment = Alignment(horizontal="left")

latest = max(dt.date.fromisoformat(r["d"]) for r in rows) if rows else dt.date.today()
cutoff = latest - dt.timedelta(days=WINDOW_DAYS - 1)
fold = collections.OrderedDict()
for r in rows:
    d = dt.date.fromisoformat(r["d"])
    if d < cutoff:
        continue
    acct, mkt, src = resolve(r["c"], r.get("o"), r.get("mk"))
    key = (r["d"], r["p"], mkt or "Unattributed", r.get("st") or "", src)
    fold[key] = fold.get(key, 0.0) + float(r["h"])

rtotal = 0.0
for i, (key, h) in enumerate(fold.items(), 2):
    day, who, mkt, status, src = key
    rtotal += h
    vals = [dt.date.fromisoformat(day), day[:7], who, mkt, status, round(h, 2), src]
    for col, v in enumerate(vals, 1):
        c = ws.cell(row=i, column=col, value=v)
        c.font = INK
        if col == 1:
            c.number_format = "yyyy-mm-dd"
        elif col == 6:
            c.number_format = "0.00"

ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(rcols)), len(fold) + 1)
ws.freeze_panes = "A2"

# Roughly what the connector will hand back, so the build says so rather than
# the chart going quietly blank again.
est = len(json.dumps({"range": "Report entries!A1:G2000",
                      "values": [[str(c) for c in (
                          k[0], k[0][:7], k[1], k[2], k[3], round(v, 2), k[4])]
                          for k, v in fold.items()]})) / 1024.0
print("Report entries: %d rows, %.2f hours, %s to %s, ~%.0f KB"
      % (len(fold), rtotal, cutoff, latest, est))
assert len(fold) <= 2000, (
    "Report entries is %d rows; the artifact's source range reads A1:G2000. "
    "Shorten WINDOW_DAYS or widen the range in datasets/entries." % len(fold))
assert est <= BUDGET_KB, (
    "Report entries is ~%.0f KB, over the %d KB budget -- the report's source "
    "will stop loading. Shorten WINDOW_DAYS." % (est, BUDGET_KB))

order = ["Read me", "Entries", "Account x person", "Master data",
         "Dedication vs plan", "By account", "Not logging", "Data quality",
         "Report entries"]
wb._sheets = [wb[n] for n in order if n in wb.sheetnames] + \
             [s for s in wb._sheets if s.title not in order]
wb.save("Kijamii timesheet mastersheet.xlsx")
print("tabs: %s" % " | ".join(wb.sheetnames))
