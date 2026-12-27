#!/usr/bin/env python3
"""Kijamii timesheet mastersheet: actuals as they are, scope left for the SAMs."""
import json, collections, datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

D = json.load(open("data.json"))
ASOF = D["generated"]

INK   = Font(name="Arial", size=10)
BOLD  = Font(name="Arial", size=10, bold=True)
HEAD  = Font(name="Arial", size=10, bold=True, color="FFFFFF")
TITLE = Font(name="Arial", size=14, bold=True)
NOTE  = Font(name="Arial", size=9, color="595959")
FILLH = PatternFill("solid", fgColor="1D1D1F")
FILLI = PatternFill("solid", fgColor="FFF2CC")   # fill these in
FILLT = PatternFill("solid", fgColor="F2F0EE")
THIN  = Border(bottom=Side(style="thin", color="D5D1CD"))
BLUE  = Font(name="Arial", size=10, color="0000FF")

wb = Workbook(); wb.remove(wb.active)

# ---------------------------------------------------------------- lookups
person = {p["email"]: p for p in D["people"]}
who    = {w["email"]: w for w in D["who"]}

def market_of_team(name):
    last = name.rsplit(" ", 1)[-1].upper()
    return "EG" if last == "EGY" else last

planned = collections.defaultdict(lambda: collections.defaultdict(float))
for q in D["planned"]:
    planned[q["email"]][market_of_team(q["team"])] += float(q["pct"]) / 100.0

rows = D["rows"]
for r in rows:
    r["h"] = float(r["h"]); r["draft"] = float(r["draft"]); r["amend"] = float(r["amend"])

def put(ws, r, c, v, font=INK, fmt=None, fill=None, align=None):
    cell = ws.cell(row=r, column=c, value=v)
    cell.font = font
    if fmt: cell.number_format = fmt
    if fill: cell.fill = fill
    if align: cell.alignment = Alignment(horizontal=align)
    return cell

def header(ws, headers, row=1, widths=None):
    for i, hd in enumerate(headers, 1):
        c = put(ws, row, i, hd, HEAD, fill=FILLH, align="left")
        c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 30
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = ws.cell(row=row + 1, column=1)

H = "#,##0.00"; P = "0.0%"

# ================================================================ Read me
ws = wb.create_sheet("Read me")
ws.column_dimensions["A"].width = 3
ws.column_dimensions["B"].width = 108
put(ws, 2, 2, "Kijamii timesheet mastersheet", TITLE)
_allh = sum(r["h"] for r in rows)
_unatt = sum(r["h"] for r in rows if not r.get("market"))
_typed = sum(r.get("typed_h", 0) for r in rows)
_unmapped = sum(r.get("unmapped_h", 0) for r in rows)

lines = [
 ("", ""),
 ("Figures as at", ASOF + " Cairo, read live from the timesheet database."),
 ("", ""),
 ("WHAT IS HERE", ""),
 ("Dedication vs plan",
  "Each person's planned market split from the OPS list, against where their hours actually went. "
  "This is the sheet to read first."),
 ("Entries",
  "One row per person, per account, per DAY -- the whole timesheet, 1,985 rows. Headers sit on "
  "row 1 with nothing above them, so select the tab and Insert > Pivot table works straight "
  "away. Date, week and month are each their own column, so group by any of them without a "
  "formula. This is the tab to pivot."),
 ("Master data",
  "The same hours rolled up to person, month, account and market. Quicker to read than Entries, "
  "but Entries is the one to pivot."),
 ("By account",
  "Hours per account per month, with EMPTY SCOPE COLUMNS for the SAMs to fill in. "
  "The variance columns calculate themselves the moment scope is pasted in."),
 ("Not logging", "Who to chase, how long since they last logged, and whether they ever signed in."),
 ("Data quality", "Everything that makes the numbers above less than complete, with the hours at stake."),
 ("", ""),
 ("WHAT IS MISSING, AND WHO CAN FIX IT", ""),
 ("Scope",
  "Not in the system at all. Every scope column is empty and highlighted. Until the SAMs provide "
  "scope per account per month, no over-servicing figure can be produced from this data."),
 ("Market on %.0f%% of hours" % (100 * _unatt / _allh if _allh else 0),
  "%.2f h carry no market at all, so they sit outside every percentage on the Dedication tab, "
  "which is of attributable hours only. Almost all of it is nine people who have no market on a "
  "single row -- that is systematic, not forgetfulness, and no attribution fixes it."
  % _unatt),
 ("Accounts typed by hand",
  "%.2f h were typed into the 'Other' box instead of picked from the list. Those names are now "
  "folded into real accounts -- nine spellings of Arla are one account -- so they read normally "
  "on every tab. The Entries tab keeps what was typed, beside the account it resolved to. "
  "%.2f h still match no account." % (_typed, _unmapped)),
 ("", ""),
 ("HOW TO READ THE DEDICATION TAB", ""),
 ("Planned",
  "From the OPS employee list: the share of a person's time each market is supposed to get."),
 ("Actual",
  "Share of that person's attributable hours that landed in each market. The market is the one the "
  "person logged. Where an account was typed into the Other box and no market was given, the market "
  "attributed to that account fills the blank -- a market someone did give is never overwritten."),
 ("Variance",
  "Actual minus planned, in percentage points. Positive means that market took more of them than the "
  "plan allows. Anything past 15 points is marked Check."),
 ("", ""),
 ("Yellow cells are for you or the SAMs to fill in. Everything else recalculates from them.", ""),
]
r = 4
for a, b in lines:
    if a and not b:
        put(ws, r, 2, a, BOLD)
    elif a:
        put(ws, r, 2, a, BOLD); r += 1
        c = put(ws, r, 2, b, INK); c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 28
    r += 1

# ================================================== Master data (the grain)
ws = wb.create_sheet("Master data")
# Vertical sits in column O deliberately: the report already reads this tab as
# A1:O1000, so it arrives there without the artifact's source having to change.
header(ws, ["Month","Person","Email","Pilot team","Function","Entity","Manager","Account",
            "Market","Hours","Draft hours","Amend hours","Days logged",
            "In daily report","Vertical"],
       widths=[9,26,30,13,20,9,30,26,12,10,11,12,11,14,18])
rows.sort(key=lambda r: (r["month"], r["name"], -r["h"]))
for i, r in enumerate(rows, 2):
    p = person.get(r["email"], {})
    put(ws, i, 1, r["month"]); put(ws, i, 2, r["name"]); put(ws, i, 3, r["email"])
    put(ws, i, 4, p.get("pilot_team") or ""); put(ws, i, 5, p.get("function") or "")
    put(ws, i, 6, p.get("entity") or ""); put(ws, i, 7, p.get("manager") or "")
    put(ws, i, 8, r["client"]); put(ws, i, 9, r["market"])
    put(ws, i,10, r["h"], fmt=H); put(ws, i,11, r["draft"], fmt=H)
    put(ws, i,12, r["amend"], fmt=H); put(ws, i,13, r["days"])
    put(ws, i,14, "Yes" if p.get("in_report") else "No")
    put(ws, i,15, p.get("vertical") or "")
last = len(rows) + 1
ws.auto_filter.ref = "A1:O%d" % last
MD = "'Master data'"

# ============================================== Dedication vs plan (Menna)
ws = wb.create_sheet("Dedication vs plan")
header(ws, ["Person","Team","Function","Planned EG","Planned UAE","Planned KSA","Planned total",
            "Actual EG h","Actual UAE h","Actual KSA h","Attributable h","Unattributed h",
            "Actual EG","Actual UAE","Actual KSA","Var EG (pts)","Var UAE (pts)","Needs a look",
            "Vertical"],
       widths=[26,13,20,11,11,11,12,11,11,11,13,14,10,11,11,12,13,16,18])
people = sorted(D["people"], key=lambda p: -float(who.get(p["email"], {}).get("h") or 0))
for i, p in enumerate(people, 2):
    em, pl = p["email"], planned.get(p["email"], {})
    put(ws, i, 1, p["name"], BOLD); put(ws, i, 2, p.get("pilot_team") or "")
    put(ws, i, 3, p.get("function") or "")
    for col, mk in ((4, "EG"), (5, "UAE"), (6, "KSA")):
        put(ws, i, col, pl.get(mk) if mk in pl else None, BLUE, P)
    put(ws, i, 7, "=SUM(D{0}:F{0})".format(i), BOLD, P)
    # "" matches the blank market an unattributed row carries.
    for col, mk in ((8,"EG"),(9,"UAE"),(10,"KSA"),(12,"")):
        put(ws, i, col, '=SUMIFS({0}!$J$2:$J$1000,{0}!$C$2:$C$1000,$C{1}_EMAIL,{0}!$I$2:$I$1000,"{2}")'
            .format(MD, i, mk).replace("$C{0}_EMAIL".format(i), '"%s"' % em), fmt=H)
    put(ws, i, 11, "=SUM(H{0}:J{0})".format(i), BOLD, H)
    for col, src in ((13, "H"), (14, "I"), (15, "J")):
        put(ws, i, col, '=IFERROR({0}{1}/$K{1},"")'.format(src, i), fmt=P)
    put(ws, i, 16, '=IF($G{0}=0,"",M{0}-D{0})'.format(i), fmt=P)
    put(ws, i, 17, '=IF($G{0}=0,"",N{0}-E{0})'.format(i), fmt=P)
    put(ws, i, 18, '=IF($G{0}=0,"No plan on file",'
                   'IF(MAX(ABS(IF($G{0}=0,0,P{0})),ABS(IF($G{0}=0,0,Q{0})))>0.15,"Check",""))'.format(i))
    put(ws, i, 19, p.get("vertical") or "")
n = len(people) + 1
put(ws, n+1, 1, "All people", BOLD, fill=FILLT)
for col in ("H","I","J","K","L"):
    put(ws, n+1, {"H":8,"I":9,"J":10,"K":11,"L":12}[col],
        "=SUM({0}2:{0}{1})".format(col, n), BOLD, H, FILLT)
for col, src in ((13,"H"),(14,"I"),(15,"J")):
    put(ws, n+1, col, '=IFERROR({0}{1}/$K{1},"")'.format(src, n+1), BOLD, P, FILLT)
put(ws, n+3, 1, "Planned percentages come from the OPS employee list. Blank means that person has no "
                "dedication on file. Actual percentages are of attributable hours only - the "
                "unattributed column is excluded from them.", NOTE)
ws.auto_filter.ref = "A1:S%d" % n

# ================================================ By account (scope goes here)
ws = wb.create_sheet("By account")
header(ws, ["Account","Month","Hours","People","Draft hours","Amend hours","Amend share",
            "Scope hours","Variance (h)","Variance","Note"],
       widths=[30,9,11,9,12,12,12,13,13,11,34])
acc = collections.defaultdict(lambda: {"h":0.0,"d":0.0,"a":0.0,"p":set()})
for r in rows:
    k = (r["client"], r["month"]); v = acc[k]
    v["h"] += r["h"]; v["d"] += r["draft"]; v["a"] += r["amend"]; v["p"].add(r["email"])
i = 2
for (client, mon), v in sorted(acc.items(), key=lambda kv: (kv[0][0], kv[0][1])):
    put(ws, i, 1, client); put(ws, i, 2, mon)
    put(ws, i, 3, '=SUMIFS({0}!$J$2:$J$1000,{0}!$H$2:$H$1000,$A{1},{0}!$A$2:$A$1000,$B{1})'.format(MD, i), fmt=H)
    put(ws, i, 4, len(v["p"]))
    put(ws, i, 5, '=SUMIFS({0}!$K$2:$K$1000,{0}!$H$2:$H$1000,$A{1},{0}!$A$2:$A$1000,$B{1})'.format(MD, i), fmt=H)
    put(ws, i, 6, '=SUMIFS({0}!$L$2:$L$1000,{0}!$H$2:$H$1000,$A{1},{0}!$A$2:$A$1000,$B{1})'.format(MD, i), fmt=H)
    put(ws, i, 7, '=IFERROR(F{0}/C{0},"")'.format(i), fmt=P)
    put(ws, i, 8, None, BLUE, H, FILLI)
    put(ws, i, 9, '=IF($H{0}="","",$C{0}-$H{0})'.format(i), fmt=H)
    put(ws, i,10, '=IFERROR(IF($H{0}="","",($C{0}-$H{0})/$H{0}),"")'.format(i), fmt=P)
    put(ws, i,11, '=IF($H{0}="","Scope not supplied",IF($C{0}>$H{0},"Over servicing","Within scope"))'
        .format(i))
    i += 1
put(ws, i+1, 1, "Fill in the yellow Scope hours column - hours sold for that account in that month. "
                "Variance, variance % and the note calculate themselves.", NOTE)
ws.auto_filter.ref = "A1:K%d" % (i-1)

# ====================================================== Not logging (Zeyad)
ws = wb.create_sheet("Not logging")
header(ws, ["Person","Team","Function","Manager","Signed in","Days logged","Hours to date",
            "Last logged","Days since","Status","Vertical"],
       widths=[26,13,20,30,10,12,13,12,11,22,18])
today = dt.date.fromisoformat(ASOF[:10])
chase = []
for p in D["people"]:
    w = who.get(p["email"], {})
    lastd = w.get("last")
    gap = (today - dt.date.fromisoformat(lastd)).days if lastd else 999
    chase.append((gap, p, w, lastd))
chase.sort(key=lambda t: -t[0])
for i, (gap, p, w, lastd) in enumerate(chase, 2):
    put(ws, i, 1, p["name"], BOLD); put(ws, i, 2, p.get("pilot_team") or "")
    put(ws, i, 3, p.get("function") or ""); put(ws, i, 4, p.get("manager") or "")
    put(ws, i, 5, "Yes" if w.get("signed_in") else "No")
    put(ws, i, 6, w.get("days") or 0); put(ws, i, 7, float(w.get("h") or 0), fmt=H)
    put(ws, i, 8, lastd or ""); put(ws, i, 9, gap if lastd else "")
    put(ws, i,10, '=IF(E{0}="No","Never signed in",IF(I{0}="","Never logged",'
                  'IF(I{0}>13,"Chase - over two weeks",IF(I{0}>6,"Chase - over a week","Current"))))'
        .format(i))
    put(ws, i,11, p.get("vertical") or "")
put(ws, len(chase)+3, 1, "Sorted by how long since they last logged. Days since is counted from the "
                         "date above, not from today, so reopen this sheet for a fresh count.", NOTE)
ws.auto_filter.ref = "A1:J%d" % (len(chase)+1)

# ======================================================= Data quality
ws = wb.create_sheet("Data quality")
header(ws, ["What", "Hours", "Share of all hours", "Who or what", "Why it matters"],
       widths=[34, 11, 17, 54, 54])
allh = sum(r["h"] for r in rows)
unatt = collections.Counter(); place = collections.Counter(); clash = collections.Counter()
draft_old = collections.Counter()
cur = max(r["month"] for r in rows)
for r in rows:
    if r["market"] == "Unattributed": unatt[r["name"]] += r["h"]
    if r["client"].lower().startswith("other") or r["client"] == "Not named":
        place[r["name"]] += r["h"]
    if r["clash"]: clash[r["name"]] += r["h"]
    if r["draft"] and r["month"] < cur: draft_old[r["name"]] += r["draft"]
def top(c, n=5):
    return ", ".join("%s %s h" % (k, ("%.2f" % v).rstrip("0").rstrip(".")) for k, v in c.most_common(n))
items = [
 ("No market and no team on the entry", sum(unatt.values()), top(unatt),
  "These hours sit outside every percentage on the Dedication tab. The split shown is of "
  "attributable hours only."),
 ("Booked to a placeholder, not a client", sum(place.values()), top(place),
  "The largest single line on the By account tab. Scope cannot be compared against it, because "
  "it is not an account."),
 ("Entry market and team market disagree", sum(clash.values()), top(clash),
  "The entry says one market, the team on the same entry says another. The entry wins here; the "
  "Master data tab marks which rows these are."),
 ("Draft hours against a closed month", sum(draft_old.values()), top(draft_old),
  "Typed but never submitted, so absent from every report and export for a month already reported."),
]
for i, (what, hrs, whom, why) in enumerate(items, 2):
    put(ws, i, 1, what, BOLD); put(ws, i, 2, hrs, fmt=H)
    put(ws, i, 3, hrs / allh if allh else 0, fmt=P)
    c = put(ws, i, 4, whom); c.alignment = Alignment(wrap_text=True, vertical="top")
    c = put(ws, i, 5, why); c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[i].height = 42
put(ws, len(items)+3, 1, "Total hours logged: %.2f across %d people and %d accounts."
    % (allh, len(D["people"]), len(set(r["client"] for r in rows))), NOTE)

wb.save("Kijamii timesheet mastersheet.xlsx")
print("written: %d master rows, %d people, %d account-months"
      % (len(rows), len(people), len(acc)))
