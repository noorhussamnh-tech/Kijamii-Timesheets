#!/usr/bin/env python3
import json, collections, datetime as dt

d = json.load(open("data.json"))
E = json.load(open("entries_live.json"))
rows = d["rows"]
TODAY = dt.date(2026, 12, 6)

def f(x): return float(x or 0)

out = {}
out["asof"] = d["generated"]
out["total_h"] = round(sum(f(r["h"]) for r in rows), 2)
out["entries"] = len(E)
out["people"] = len(d["people"])

# ---- Entries: daily pulse
byday = collections.Counter()
for e in E:
    byday[e["d"]] += f(e["h"])
days14 = [(TODAY - dt.timedelta(days=i)).isoformat() for i in range(13, -1, -1)]
out["pulse"] = [{"d": x, "h": round(byday.get(x, 0), 2),
                 "dow": dt.date.fromisoformat(x).strftime("%a")} for x in days14]
wk = [x for x in days14[-7:]]
out["week_h"] = round(sum(byday.get(x, 0) for x in wk), 2)
out["week_people"] = len({e["p"] for e in E if e["d"] in wk})
mtd = [e for e in E if e["d"][:7] == "2026-12"]
out["mtd_h"] = round(sum(f(e["h"]) for e in mtd), 2)
out["mtd_people"] = len({e["p"] for e in mtd})

# ---- Account x person
acct = collections.Counter(); acct_people = collections.defaultdict(set)
for r in rows:
    acct[r["client"]] += f(r["h"]); acct_people[r["client"]].add(r["name"])
out["top_accounts"] = [{"name": a, "h": round(h, 2), "people": len(acct_people[a]),
                        "pct": round(100 * h / out["total_h"], 1)}
                       for a, h in acct.most_common(8)]
out["n_accounts"] = len(acct)

# ---- Master data: market split
mk = collections.Counter()
for r in rows:
    mk[r["market"] or "Unattributed"] += f(r["h"])
out["markets"] = [{"m": k, "h": round(v, 2), "pct": round(100 * v / out["total_h"], 1)}
                  for k, v in sorted(mk.items(), key=lambda kv: -kv[1])]

# ---- Dedication vs plan
def market_of_team(name):
    last = name.rsplit(" ", 1)[-1].upper()
    return "EG" if last == "EGY" else last
planned = collections.defaultdict(lambda: collections.defaultdict(float))
for q in d["planned"]:
    planned[q["email"]][market_of_team(q["team"])] += f(q["pct"]) / 100.0
actual = collections.defaultdict(lambda: collections.defaultdict(float))
for r in rows:
    if r["market"]:
        actual[r["email"]][r["market"]] += f(r["h"])
name_of = {p["email"]: p["name"] for p in d["people"]}
ded = []
for em, pl in planned.items():
    att = sum(actual[em].values())
    if att < 20:
        continue
    pe = pl.get("EG", 0.0)
    ae = actual[em].get("EG", 0.0) / att
    ded.append({"name": name_of.get(em, em), "planned_eg": round(100 * pe),
                "actual_eg": round(100 * ae), "var": round(100 * (ae - pe)),
                "h": round(att, 2)})
ded.sort(key=lambda x: -abs(x["var"]))
out["dedication"] = ded[:7]
out["ded_off"] = sum(1 for x in ded if abs(x["var"]) > 15)
out["ded_total"] = len(ded)

# ---- Not logging
who = {w["email"]: w for w in d["who"]}
chase = []
for p in d["people"]:
    w = who.get(p["email"])
    if not w or not w.get("last"):
        chase.append({"name": p["name"], "days": None, "h": 0.0,
                      "signed_in": bool(w and w.get("signed_in"))})
        continue
    gap = (TODAY - dt.date.fromisoformat(w["last"])).days
    chase.append({"name": p["name"], "days": gap, "h": round(f(w["h"]), 2),
                  "signed_in": bool(w.get("signed_in")), "last": w["last"]})
chase.sort(key=lambda x: (-999 if x["days"] is None else -x["days"]))
out["chase"] = [c for c in chase if c["days"] is None or c["days"] >= 7][:8]
out["chase_n"] = sum(1 for c in chase if c["days"] is None or c["days"] >= 7)
out["never"] = sum(1 for c in chase if c["days"] is None)

# ---- Data quality
unatt = sum(f(r["h"]) for r in rows if not r["market"])
clash = sum(f(r["clash"]) for r in rows)
typed = sum(f(r.get("typed_h", 0)) for r in rows)
unmapped = sum(f(r.get("unmapped_h", 0)) for r in rows)
blank = sum(f(r["h"]) for r in rows if r["client"].startswith("Not named"))
draft = sum(f(r["draft"]) for r in rows if r["month"] < "2026-12")
out["quality"] = [
    {"what": "Hours with no market at all", "h": round(unatt, 2),
     "pct": round(100 * unatt / out["total_h"], 3), "sev": "critical"},
    {"what": "Entry market contradicts the team on the same entry", "h": round(clash, 2),
     "pct": round(100 * clash / out["total_h"], 3), "sev": "serious"},
    {"what": "Draft hours against a month already closed", "h": round(draft, 2),
     "pct": round(100 * draft / out["total_h"], 3), "sev": "serious"},
    {"what": "Account typed by hand, still matching nothing", "h": round(unmapped, 2),
     "pct": round(100 * unmapped / out["total_h"], 3), "sev": "warning"},
    {"what": "Other box ticked, nothing typed in it", "h": round(blank, 2),
     "pct": round(100 * blank / out["total_h"], 3), "sev": "warning"},
]
out["typed_h"] = round(typed, 2)

# ---- nine people with no market at all
allm = collections.defaultdict(list)
for r in rows:
    allm[r["name"]].append(r["market"])
out["no_market_people"] = sorted(n for n, ms in allm.items() if not any(ms))

json.dump(out, open("stats.json", "w"), indent=1)
for k in ("asof","total_h","entries","week_h","week_people","mtd_h","mtd_people",
          "n_accounts","ded_off","ded_total","chase_n","never","typed_h"):
    print("%-14s %s" % (k, out[k]))
print("markets ", [(m["m"], m["pct"]) for m in out["markets"]])
print("top3    ", [(a["name"], a["h"]) for a in out["top_accounts"][:3]])
print("ded     ", [(x["name"].split()[0], x["planned_eg"], x["actual_eg"], x["var"]) for x in out["dedication"][:4]])
print("chase   ", [(c["name"].split()[0], c["days"]) for c in out["chase"][:5]])
print("nomarket", len(out["no_market_people"]))
