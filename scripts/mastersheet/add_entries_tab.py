#!/usr/bin/env python3
"""Add the Entries tab: one tidy table, at date grain, built to be pivoted.

Headers on row 1, data from row 2, one value per cell, nothing merged, no
preamble. A pivot table cannot read a sheet with a title above the headers, and
it cannot read a cross-tab at all -- so this is deliberately flat and dull, and
the slicing is left to whoever opens it.

Date, week and month are all present as their own columns so grouping by any of
them needs no formula.
"""
import json, sys, datetime as dt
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
         "By account", "Not logging", "Data quality"]
wb._sheets = [wb[n] for n in order if n in wb.sheetnames] + \
             [s for s in wb._sheets if s.title not in order]
wb.save("Kijamii timesheet mastersheet.xlsx")
print("tabs: %s" % " | ".join(wb.sheetnames))
print("Entries: %d rows, %.2f hours, headers on row 1" % (len(rows), total))
assert abs(total - sum(float(r["h"]) for r in rows)) < 0.005
