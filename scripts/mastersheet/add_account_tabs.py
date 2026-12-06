#!/usr/bin/env python3
"""Append the two account tabs Menna asked for to the mastersheet."""
import json, sys, collections
sys.path.insert(0, "/home/user/Kijamii-Timesheets/scripts/accounts")
import canon
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

MAP = json.load(open("/home/user/Kijamii-Timesheets/scripts/accounts/accounts.json"))
OTHER = "Other (please fill in)"
live = json.load(open("rows_live.json"))
ASOF = json.load(open("data.json"))["generated"]

INK  = Font(name="Arial", size=10)
BOLD = Font(name="Arial", size=10, bold=True)
HEAD = Font(name="Arial", size=10, bold=True, color="FFFFFF")
TITLE= Font(name="Arial", size=14, bold=True)
NOTE = Font(name="Arial", size=9, color="595959")
FILLH= PatternFill("solid", fgColor="1D1D1F")
FILLT= PatternFill("solid", fgColor="F2F0EE")
THIN = Border(bottom=Side(style="thin", color="D5D1CD"))
H    = "#,##0.00;;—"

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

recs = []
for r in live:
    acct, mkt, src = resolve(r["client"], r.get("other"), r.get("market"))
    recs.append({"mo": r["month"], "p": r["name"], "acct": acct,
                 "mkt": mkt or "Unattributed", "h": float(r["h"]),
                 "src": src, "typed": (r.get("other") or "")})

months = sorted({r["mo"] for r in recs})
people = sorted({r["p"] for r in recs})
accts  = sorted({r["acct"] for r in recs},
                key=lambda a: -sum(r["h"] for r in recs if r["acct"] == a))

def put(ws, r, c, v, font=INK, fmt=None, fill=None, align=None):
    cell = ws.cell(row=r, column=c, value=v)
    cell.font = font
    if fmt:   cell.number_format = fmt
    if fill:  cell.fill = fill
    if align: cell.alignment = align
    return cell

wb = load_workbook("Kijamii timesheet mastersheet.xlsx")
for name in ("Entries by account", "Account x person"):
    if name in wb.sheetnames:
        del wb[name]

# =========================================================== Entries by account
ws = wb.create_sheet("Entries by account")
put(ws, 1, 1, "Every hour logged, by account", TITLE)
put(ws, 2, 1, "One row per person, per account, per month, as of %s. Filter column C for an "
              "account, B for a person, A for a month. Column F says whether the account was "
              "picked from the dropdown or typed into the Other box; G is what was typed." % ASOF,
    NOTE)
head = ["Month", "Person", "Account", "Market", "Hours", "Account came from", "As typed"]
for i, w in enumerate([10, 26, 26, 14, 10, 18, 26], 1):
    ws.column_dimensions[get_column_letter(i)].width = w
for i, t in enumerate(head, 1):
    put(ws, 4, i, t, HEAD, fill=FILLH, align=Alignment(horizontal="center"))
recs.sort(key=lambda r: (r["mo"], r["acct"], -r["h"]))
for i, r in enumerate(recs, 5):
    put(ws, i, 1, r["mo"]); put(ws, i, 2, r["p"]); put(ws, i, 3, r["acct"])
    put(ws, i, 4, r["mkt"]); put(ws, i, 5, r["h"], fmt=H)
    put(ws, i, 6, r["src"]); put(ws, i, 7, r["typed"])
ws.auto_filter.ref = "A4:G%d" % (len(recs) + 4)
ws.freeze_panes = "A5"
EB = "'Entries by account'"

# ======================================================= Account x person
ws = wb.create_sheet("Account x person")
put(ws, 1, 1, "Account by person", TITLE)
put(ws, 3, 1, "Month", BOLD)
put(ws, 3, 2, "All", Font(name="Arial", size=10, bold=True, color="CC4221"), fill=FILLT)
put(ws, 3, 3, 'Type "All" in B3, or a month such as %s. Every figure below follows it.'
    % months[-1], NOTE)
ws.column_dimensions["A"].width = 28
ws.column_dimensions["B"].width = 11
for i in range(len(people)):
    ws.column_dimensions[get_column_letter(3 + i)].width = 13

HDR = 5
for col, t in enumerate(["Account", "Total"] + people, 1):
    put(ws, HDR, col, t, HEAD, fill=FILLH,
        align=Alignment(horizontal="center", vertical="bottom", wrap_text=True,
                        text_rotation=0 if col <= 2 else 90))
ws.row_dimensions[HDR].height = 125

def sumifs(acct, person=None):
    """Hours for an account, optionally one person, honouring the month in B3."""
    base = "SUMIFS({0}!$E:$E,{0}!$C:$C,{1}".format(EB, acct)
    if person:
        base += ",{0}!$B:$B,{1}".format(EB, person)
    every = base + ")"
    one = base + ",{0}!$A:$A,$B$3)".format(EB)
    return '=IF($B$3="All",{0},{1})'.format(every, one)

for i, a in enumerate(accts, HDR + 1):
    c = put(ws, i, 1, a, BOLD if a.startswith(("Internal", "Not named")) else INK)
    c.border = THIN
    put(ws, i, 2, sumifs("$A%d" % i), BOLD, H, FILLT)
    for j in range(len(people)):
        put(ws, i, 3 + j,
            sumifs("$A%d" % i, "%s$%d" % (get_column_letter(3 + j), HDR)), INK, H)

foot = HDR + len(accts) + 1
put(ws, foot, 1, "All accounts", BOLD, fill=FILLT)
for col in range(2, 3 + len(people)):
    L = get_column_letter(col)
    put(ws, foot, col, "=SUM({0}{1}:{0}{2})".format(L, HDR + 1, foot - 1),
        BOLD, H, FILLT)
put(ws, foot + 2, 1,
    "Hours are what each person logged. Where an account was typed into the Other box and no "
    "market was given, the market attributed to that account fills the blank; a market the "
    "person did give is never overwritten.", NOTE)
ws.freeze_panes = "C%d" % (HDR + 1)

order = ["Read me", "Master data", "Entries by account", "Account x person",
         "Dedication vs plan", "By account", "Not logging", "Data quality"]
wb._sheets = [wb[n] for n in order if n in wb.sheetnames] + \
             [s for s in wb._sheets if s.title not in order]
wb.save("Kijamii timesheet mastersheet.xlsx")
print("tabs: %s" % " | ".join(wb.sheetnames))
print("%d rows, %d accounts, %d people, %.2f hours"
      % (len(recs), len(accts), len(people), sum(r["h"] for r in recs)))
