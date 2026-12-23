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

# Noor is not in the report. Her standing instruction, and it covers every
# month: what is already logged, this one, and whatever she logs later.
#
# Both SQL queries already drop her hours, but that is not enough on its own:
# the org lists are built from the OPS roster, not from the hours, so without
# this she would still be named on "Dedication vs plan" and -- worse -- on
# "Not logging", at zero hours. Filtering here, in the one place that writes
# data.json, covers the hours and the roster together.
#
# It filters the REPORT. Nothing is deleted anywhere: her entries stay in the
# database, she keeps filling her own timesheet, and the app still shows them
# to her.
HIDDEN = {"noor.hussam@kijamii.com"}

def visible(records):
    """Drop the hidden people from a list of records keyed by email."""
    return [r for r in records if (r.get("email") or "").strip().lower() not in HIDDEN]

# Noor's account -> market attributions, from scripts/accounts/markets.tsv.
#
# These used to reach only the accounts somebody TYPED into the Other box,
# because the market lived in accounts.json, which is the canonicaliser for
# typed names. A client picked from the dropdown never passed through it, so
# an attribution she had already made sat unused: MYF was recorded as EG and
# still showed 259.50 hours with no market.
#
# The gap-fill belongs to the account, not to how the account was chosen, so
# it is applied here to every row. It only ever FILLS a blank: a market on the
# entry itself always wins, because the person doing the work knows which
# market it was for better than a per-account default does.
MARKET_OF = {}
for _name, _market in canon.load_markets():
    if _market:
        MARKET_OF[_name.strip().lower()] = _market

# Two spellings of one client each. She confirmed both: "Amana Foods = Hana",
# and Oxford is Oxford Brookes. Folding them here keeps one line per client on
# the By account tab instead of two half-sized ones.
ALIAS = {"amana foods": "Hana", "oxford": "Oxford Brookes"}

MAPF = "/home/user/Kijamii-Timesheets/scripts/accounts/accounts.json"
MAP = json.load(open(MAPF))
OTHER = "Other (please fill in)"

live = visible(json.load(open("rows_live.json")))
# data.json is rebuilt here every run and is not committed, so a fresh container
# does not have one -- which is how the scheduled refresh failed on its first
# attempt. The durable org data is committed as org.json; fall back to it.
old = json.load(open("data.json" if os.path.exists("data.json") else "org.json"))

def fill(acct, market):
    """One account's market: the entry's own if it has one, else Noor's."""
    return market or MARKET_OF.get((acct or "").strip().lower())


def resolve(client, other, market):
    """Canonical account and market for one row. Markets gap-fill only."""
    if client != OTHER:
        acct = ALIAS.get(client.strip().lower(), client)
        return acct, fill(acct, market), "Dropdown"
    t = (other or "").strip()
    if not t:
        return "Not named (Other box blank)", market, "Typed, blank"
    if canon.INTERNAL.search(t):
        return "Internal / non-client", market, "Typed, internal"
    key = canon.match(t, MAP)
    if key:
        a = MAP["accounts"][key]
        acct = ALIAS.get(a["name"].strip().lower(), a["name"])
        return acct, fill(acct, market) or a.get("market"), "Typed, mapped"
    acct = ALIAS.get(t.strip().lower(), t)
    return acct, fill(acct, market), "Typed, UNMAPPED"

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

# Days logged, hours to date and last-logged date, recomputed from the live
# entries rather than carried over.
#
# These three used to ride along in the org block, which regen.py keeps -- and
# the org block does not move intraday, so they silently aged. On 23 Dec they
# were 21 of 26 people wrong, by up to 133 hours and 42 days: the "Not logging"
# tab was telling the GM to chase people who had logged the day before, while
# "Dedication vs plan", built from the live rows, showed their real total. One
# workbook disagreeing with itself.
#
# They are derived, not org data, so they are derived here. `signed_in` really
# is org data -- it cannot be inferred from entries, and somebody with no
# entries at all must stay on the list at zero rather than vanish from it.
ent_path = "entries_live.json"
if os.path.exists(ent_path):
    live_days = collections.defaultdict(set)
    live_hours = collections.defaultdict(float)
    live_last = {}
    for r in visible(json.load(open(ent_path))):
        em = (r.get("em") or "").strip().lower()
        live_days[em].add(r["d"])
        live_hours[em] += float(r["h"])
        if r["d"] > live_last.get(em, ""):
            live_last[em] = r["d"]
    for w in old.get("who") or []:
        em = (w.get("email") or "").strip().lower()
        w["days"] = len(live_days.get(em, ()))
        w["h"] = round(live_hours.get(em, 0.0), 2)
        w["last"] = live_last.get(em) or None
else:
    print("WARNING: no entries_live.json -- 'Not logging' keeps its old figures")
# The roster lists, which come from the OPS list rather than from the hours.
for key in ("people", "planned", "who"):
    if isinstance(old.get(key), list):
        old[key] = visible(old[key])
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
for key in ("people", "planned", "who"):
    if isinstance(old.get(key), list):
        print("%s: %d" % (key, len(old[key])))
stale = sum(1 for w in (old.get("who") or [])
            if abs(float(w.get("h") or 0)
                   - sum(r["h"] for r in rows
                         if r["email"].strip().lower() == (w.get("email") or "").strip().lower())) > 0.005)
print("who rows whose hours disagree with the month rows: %d" % stale)
assert not any((r.get("email") or "").strip().lower() in HIDDEN
               for key in ("rows", "people", "planned", "who")
               for r in (old.get(key) or [])), "a hidden person reached data.json"
