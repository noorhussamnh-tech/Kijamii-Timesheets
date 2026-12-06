#!/usr/bin/env python3
"""Build the account view: every row by account, and the account-by-person matrix."""
import json, sys, os
sys.path.insert(0, "/home/user/Kijamii-Timesheets/scripts/accounts")
import canon
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

MAP = json.load(open("/home/user/Kijamii-Timesheets/scripts/accounts/accounts.json"))

INK, MUTE, BRAND = "1D1D1F", "6B6B70", "CC4221"
H1 = Font(name="Cambria", size=16, bold=True, color=INK)
TH = Font(name="Arial", size=9, bold=True, color="FFFFFF")
BD = Font(name="Arial", size=10, bold=True, color=INK)
TX = Font(name="Arial", size=10, color=INK)
NT = Font(name="Arial", size=9, italic=True, color=MUTE)
FILLH = PatternFill("solid", fgColor=INK)
FILLT = PatternFill("solid", fgColor="F2EFEC")
HRS = "#,##0.00;;—"
thin = Side(style="thin", color="D5D1CD")

def read(path, n):
    out = []
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        p = line.rstrip("\n").split("\t")
        p += [""] * (n - len(p))
        out.append(p[:n])
    return out

# ---- resolve every row to a canonical account and a market
rows = []
for mo, person, client, market, h in read("named-rows.tsv", 5):
    rows.append({"mo": mo, "p": person, "acct": client, "mkt": market or "Unattributed",
                 "h": float(h), "src": "Dropdown", "typed": ""})

for mo, person, typed, market, h in read("other-rows.tsv", 5):
    t = typed.strip()
    if not t:
        acct, mkt, src = "Not named", market or "Unattributed", "Typed, blank"
    elif canon.INTERNAL.search(t):
        acct, mkt, src = "Internal / non-client", "n/a", "Typed, internal"
    else:
        key = canon.match(t, MAP)
        if key:
            a = MAP["accounts"][key]
            acct = a["name"]
            # Gap-fill: what the person logged stands; Noor's market fills a blank.
            mkt = market or a.get("market") or "Unattributed"
            src = "Typed, mapped"
        else:
            acct, mkt, src = t, market or "Unattributed", "Typed, UNMAPPED"
    rows.append({"mo": mo, "p": person, "acct": acct, "mkt": mkt,
                 "h": float(h), "src": src, "typed": t})

total = sum(r["h"] for r in rows)
months = sorted({r["mo"] for r in rows})
people = sorted({r["p"] for r in rows})
accts = sorted({r["acct"] for r in rows},
               key=lambda a: -sum(r["h"] for r in rows if r["acct"] == a))

wb = Workbook()

# ============================================================ Entries by account
ws = wb.active
ws.title = "Entries by account"
ws["A1"] = "Every hour logged, by account"
ws["A1"].font = H1
ws["A2"] = ("One row per person, per account, per month. Filter column C for an account, "
            "B for a person, A for a month. Column F says where the account name came from.")
ws["A2"].font = NT
head = ["Month", "Person", "Account", "Market", "Hours", "Account name from", "As typed"]
for i, w in enumerate([10, 26, 26, 14, 10, 18, 26], 1):
    ws.column_dimensions[get_column_letter(i)].width = w
for i, t in enumerate(head, 1):
    c = ws.cell(row=4, column=i, value=t)
    c.font, c.fill = TH, FILLH
    c.alignment = Alignment(horizontal="center")
rows.sort(key=lambda r: (r["mo"], r["acct"], -r["h"]))
for i, r in enumerate(rows, 5):
    for col, v in enumerate([r["mo"], r["p"], r["acct"], r["mkt"], r["h"], r["src"], r["typed"]], 1):
        c = ws.cell(row=i, column=col, value=v)
        c.font = TX
        if col == 5:
            c.number_format = HRS
last = len(rows) + 4
ws.auto_filter.ref = "A4:G%d" % last
ws.freeze_panes = "A5"
EB = "'Entries by account'"

# ====================================================== Account x person matrix
ws = wb.create_sheet("Account x person")
ws["A1"] = "Account by person"
ws["A1"].font = H1
ws["A3"] = "Month"
ws["A3"].font = BD
ws["B3"] = "All"
ws["B3"].font = Font(name="Arial", size=10, bold=True, color=BRAND)
ws["B3"].fill = FILLT
ws["C3"] = 'Type "All" or a month such as %s in B3; every figure follows it.' % months[-1]
ws["C3"].font = NT

ws.column_dimensions["A"].width = 26
ws.column_dimensions["B"].width = 11
for i in range(len(people)):
    ws.column_dimensions[get_column_letter(3 + i)].width = 13

hdr = 5
for col, t in enumerate(["Account", "Total"] + people, 1):
    c = ws.cell(row=hdr, column=col, value=t)
    c.font, c.fill = TH, FILLH
    c.alignment = Alignment(horizontal="center", vertical="bottom", wrap_text=True,
                            text_rotation=0 if col <= 2 else 90)
ws.row_dimensions[hdr].height = 120

def sumifs(acct_cell, person_cell=None):
    """Hours for an account (optionally one person), honouring the month in B3."""
    base = "SUMIFS({0}!$E:$E,{0}!$C:$C,{1}".format(EB, acct_cell)
    if person_cell:
        base += ",{0}!$B:$B,{1}".format(EB, person_cell)
    allm = base + ")"
    onem = base + ",{0}!$A:$A,$B$3)".format(EB)
    return "=IF($B$3=\"All\",{0},{1})".format(allm, onem)

for i, a in enumerate(accts, hdr + 1):
    c = ws.cell(row=i, column=1, value=a)
    c.font = BD if a in ("Internal / non-client", "Not named") else TX
    c.border = Border(bottom=thin)
    t = ws.cell(row=i, column=2, value=sumifs("$A%d" % i))
    t.font, t.number_format, t.fill = BD, HRS, FILLT
    for j in range(len(people)):
        cell = ws.cell(row=i, column=3 + j,
                       value=sumifs("$A%d" % i, "%s$%d" % (get_column_letter(3 + j), hdr)))
        cell.font, cell.number_format = TX, HRS

foot = hdr + len(accts) + 1
ws.cell(row=foot, column=1, value="All accounts").font = BD
ws.cell(row=foot, column=1).fill = FILLT
for col in range(2, 3 + len(people)):
    L = get_column_letter(col)
    c = ws.cell(row=foot, column=col,
                value="=SUM({0}{1}:{0}{2})".format(L, hdr + 1, foot - 1))
    c.font, c.number_format, c.fill = BD, HRS, FILLT

ws.cell(row=foot + 2, column=1,
        value=("Hours follow what each person logged. Where an account was typed into the "
               "Other box and no market was given, the market Noor attributed to that "
               "account fills the gap; a market the person did give is never overwritten.")
        ).font = NT
ws.freeze_panes = "C%d" % (hdr + 1)

out = "Kijamii account view.xlsx"
wb.save(out)
print("%s: %d rows, %d accounts, %d people, %.2f hours"
      % (out, len(rows), len(accts), len(people), total))
unmapped = {r["acct"] for r in rows if r["src"] == "Typed, UNMAPPED"}
print("unmapped accounts: %s" % (", ".join(sorted(unmapped)) or "none"))
by = {}
for r in rows:
    by[r["mkt"]] = by.get(r["mkt"], 0) + r["h"]
print("markets: %s" % ", ".join("%s %.2f" % (k, v) for k, v in sorted(by.items())))
