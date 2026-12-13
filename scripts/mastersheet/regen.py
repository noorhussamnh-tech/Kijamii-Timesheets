#!/usr/bin/env python3
"""Rebuild data.json's rows from the live payload, with accounts canonicalised.

The org data in data.json -- who reports to whom, planned dedication, function,
entity -- comes from the OPS list and does not move intraday, so it is kept.
Only the hours are replaced, from one live query, so every tab in the workbook
shares a single data cut.
"""
import json, os, sys, collections
sys.path.insert(0, "/home/user/Kijamii-Timesheets/scripts/accounts")
import canon

MAPF = "/home/user/Kijamii-Timesheets/scripts/accounts/accounts.json"
MAP = json.load(open(MAPF))
OTHER = "Other (please fill in)"

live = json.load(open("rows_live.json"))
# data.json is rebuilt here every run and is not committed, so a fresh container
# does not have one -- which is how the scheduled refresh failed on its first
# attempt. The durable org data is committed as org.json; fall back to it.
old = json.load(open("data.json" if os.path.exists("data.json") else "org.json"))

def resolve(client, other, market):
    """Canonical account and market for one row. Markets gap-fill only."""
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

agg = collections.OrderedDict()
for r in live:
    acct, mkt, src = resolve(r["client"], r.get("other"), r.get("market"))
    k = (r["month"], r["name"], r["email"], acct, mkt)
    a = agg.get(k)
    if a is None:
        agg[k] = a = {"month": r["month"], "name": r["name"], "email": r["email"],
                      "client": acct, "market": mkt, "src": src,
                      "h": 0.0, "draft": 0.0, "amend": 0.0, "clash": 0.0, "days": 0,
                      # Carried separately: a typed name that resolves to a
                      # dropdown client folds into its rows and would otherwise
                      # lose the fact that somebody typed it.
                      "typed_h": 0.0, "unmapped_h": 0.0}
    a["h"] += float(r["h"]); a["draft"] += float(r["draft"])
    a["amend"] += float(r["amend"]); a["clash"] += float(r["clash"])
    if src.startswith("Typed"):
        a["typed_h"] += float(r["h"])
    if src == "Typed, UNMAPPED":
        a["unmapped_h"] += float(r["h"])
    # Spellings of one account by one person in one month overlap on dates, so
    # the true count sits between the largest and the sum. Take the largest.
    a["days"] = max(a["days"], int(r["days"]))

rows = list(agg.values())
old["rows"] = rows
old["generated"] = __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M")
json.dump(old, open("data.json", "w"), indent=1)

tot = sum(r["h"] for r in rows)
print("%d live rows -> %d canonical rows, %.2f hours" % (len(live), len(rows), tot))
assert abs(tot - sum(float(r["h"]) for r in live)) < 0.005, "hours lost in the fold"
unm = sorted({r["client"] for r in rows if r["src"] == "Typed, UNMAPPED"})
print("unmapped: %s" % (", ".join(unm) or "none"))
mk = collections.Counter()
for r in rows:
    mk[r["market"] or "Unattributed"] += r["h"]
print("markets: %s" % ", ".join("%s %.2f" % kv for kv in sorted(mk.items())))
print("accounts: %d" % len({r["client"] for r in rows}))
