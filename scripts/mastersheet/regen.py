#!/usr/bin/env python3
"""Rebuild data.json's rows from the live payload, with accounts canonicalised.

The org data in data.json -- who reports to whom, planned dedication, function,
entity -- comes from the OPS list and does not move intraday, so it is kept.
Only the hours are replaced, from one live query, so every tab in the workbook
shares a single data cut.
"""
import json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import names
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

# Anybody who logged an hour is on the roster, whatever org.json says.
#
# "Dedication vs plan" and "Not logging" are built from the roster lists, not
# from the hours, so until now somebody missing from org.json was missing from
# both tabs -- while their hours sat in Entries, Master data, Account x person
# and By account. The "All people" row therefore did not match the database and
# nobody reading those two tabs could see them at all. On 27 December that was
# Maryem Tamer, Noureldine Turky, Muhammed Magdi and Maya Galal: 30.50 hours,
# invisible on the two tabs the GM and the COO actually read.
#
# org.json is a snapshot of the OPS list taken by hand, so it ages the moment
# somebody joins. The timesheet already knows who everybody is, so roster.sql
# asks it -- and anyone with hours who is not in org.json is added here.
#
# Deliberately only those with hours. The database says 139 people are expected
# to log; org.json carries the 27 of the pilot. Pulling in all 139 would quietly
# turn the chase list into a company-wide one, which is Noor's call to make and
# not a side effect of fixing a reporting gap. Logging an hour, though, is
# unambiguous: those hours are already in the workbook, so the person behind
# them belongs on it too.
ros_path = "roster_live.json"
ros_directory = []
if os.path.exists(ros_path):
    ros = json.load(open(ros_path))
    ros_directory = ros.get("directory") or []
    by_email = lambda rs: {(r.get("email") or "").strip().lower(): r for r in visible(rs or [])}
    ros_people, ros_who = by_email(ros.get("people")), by_email(ros.get("who"))
    ros_planned = collections.defaultdict(list)
    for q in visible(ros.get("planned") or []):
        ros_planned[(q.get("email") or "").strip().lower()].append(q)

    has_hours  = {r["email"].strip().lower() for r in rows}
    have_people = {(r.get("email") or "").strip().lower() for r in (old.get("people") or [])}
    have_who    = {(r.get("email") or "").strip().lower() for r in (old.get("who") or [])}
    have_plan   = {(q.get("email") or "").strip().lower() for q in (old.get("planned") or [])}

    # Blanks in a row org.json does carry: a joiner half-entered by hand still
    # gets their function, manager and team from the database.
    for r in old.get("people") or []:
        src = ros_people.get((r.get("email") or "").strip().lower())
        if src:
            for k in ("manager", "function", "sub_unit", "entity", "pilot_team"):
                if not (r.get(k) or "").strip() and (src.get(k) or "").strip():
                    r[k] = src[k]

    added = sorted(has_hours & set(ros_people) - have_people)
    old.setdefault("people", []).extend(ros_people[em] for em in added)
    old.setdefault("who", []).extend(
        ros_who[em] for em in added if em in ros_who and em not in have_who)
    # Never mix the two sources for one person: that would double-count a plan.
    for em in added:
        if em not in have_plan:
            old.setdefault("planned", []).extend(ros_planned.get(em, []))
    if added:
        print("roster: added %d with hours but no roster row (%s)"
              % (len(added), ", ".join(added)))
    # Not an error, but it is the gap between who is expected to log and who
    # the report chases, and it only grows.
    unchased = sorted(set(ros_people) - have_people - set(added))
    if unchased:
        print("note: %d people log timesheets but are not on the report's roster "
              "and have no hours, so they are not chased" % len(unchased))
else:
    print("WARNING: no roster_live.json -- the roster is whatever org.json carries")

# The team a person is staffed to, and the vertical that team belongs to.
#
# Noor's vocabulary, and the workbook should use it: a TEAM is AMCC KSA, AMCC
# REG EG, Sports CTFC and the rest; a VERTICAL is one of Consumer Insights,
# Media Buying, Sports, Entertainment or Production. The Team column used to
# carry neither -- org.json labels the pilot's teams with their lead's name, so
# it read "Ramy Kamel" and "Marina" next to "AMCC KSA", mixing a person with a
# team in one column. The staffing data names the real team, so it is used.
VERTICAL_OF = (
    ("sports",            "Sports"),
    ("entertainment",     "Entertainment"),
    ("consumer insights", "Consumer Insights"),
    ("mpb",               "Media Buying"),
    ("media",             "Media Buying"),
    ("production",        "Production"),
    ("amcc",              "AMCC"),
    ("g&a",               "G&A"),
)


def vertical_of(team):
    """Which vertical a team belongs to, by the name it was given.

    Every team the company has is named for its vertical and then its market --
    "Sports CTA Ahli", "Consumer Insights KSA", "MPB EGY" -- so the vertical is
    the part in front and no separate mapping has to be kept in step. AMCC is
    not one of the five verticals; it is the agency's own account and creative
    teams, and it is named so a reader can see which rows are not a vertical
    rather than finding them blank.
    """
    t = (team or "").strip().lower()
    for stem, name in VERTICAL_OF:
        if t.startswith(stem):
            return name
    return None


if ros_directory:
    by_email = {(r.get("email") or "").strip().lower(): r
                for r in (ros.get("people") or [])}
    # Only a real team belongs in the Team column. Somebody with no staffing
    # row keeps org.json's label, which is their lead's name -- and a person's
    # name in a column headed Team is what made it unreadable in the first
    # place, so it is cleared instead. Blank says "we do not know"; "Emad
    # Mutter" says something false.
    known = {q["team"] for q in (ros.get("planned") or []) if q.get("team")}
    moved, cleared = 0, []
    for r in old.get("people") or []:
        src = by_email.get((r.get("email") or "").strip().lower())
        team = (src or {}).get("pilot_team")
        if team and r.get("pilot_team") != team:
            r["pilot_team"] = team
            moved += 1
        label = (r.get("pilot_team") or "").strip()
        if label and label not in known:
            cleared.append("%s (%s)" % (label, r.get("name")))
            r["pilot_team"] = ""
        r["vertical"] = vertical_of(r.get("pilot_team"))
    if moved:
        print("teams: %d rows now name the team they are staffed to, not a lead"
              % moved)
    for c in sorted(set(cleared)):
        print("team cleared, not a team and not staffed anywhere: %s" % c)
    vc = collections.Counter(r.get("vertical") or "(none)"
                             for r in (old.get("people") or []))
    print("verticals: %s" % ", ".join("%s %d" % kv for kv in sorted(vc.items())))

# One human, one name.
#
# The Manager column is typed by People & Culture against a person's legal
# name; the Person column is the name the timesheet shows. So Ramy Kamel
# manages eight people as "Ramy Kamel Mohamed Taher Omar" and logs his own
# hours as "Ramy Kamel Omar", and a reader has to know they are the same man.
# Worse, one manager arrives under two spellings of their own legal name --
# Menna Essam as both "Mennatallah Ahmed Essamaldin Alsayed Elmahalawy" and
# "MennaT-Allah Ahmed Essam El-Din Elsayed Elmahllawy", Shahira twice over
# differing only in a capital letter -- so counting managers counts wrong.
# Forty-three strings stood for thirty-nine people.
#
# names.resolve matches a typed name to somebody on the roster and refuses
# when it cannot be sure, so a leaver nobody recognises keeps the name P&C
# typed rather than being filed under whoever they resemble most.
if ros_directory:
    pool = {}
    for d in ros_directory:
        if d.get("display"):
            pool[d["display"]] = d["email"]
        if d.get("legal"):
            pool[d["legal"]] = d["email"]
    shown = {d["email"]: d["display"] for d in ros_directory if d.get("display")}
    renamed, unknown = {}, {}
    for r in old.get("people") or []:
        typed = (r.get("manager") or "").strip()
        if not typed:
            continue
        key = names.resolve(typed, pool)
        if key and shown.get(key):
            if shown[key] != typed:
                renamed[typed] = shown[key]
            r["manager"] = shown[key]
        else:
            unknown[typed] = unknown.get(typed, 0) + 1
    if renamed:
        print("managers: %d spellings folded onto the name each person is "
              "shown under" % len(renamed))
    for typed, n in sorted(unknown.items()):
        print("manager not on the roster, left as typed: %s" % typed)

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

# Everyone with hours is on the roster.
#
# This is the check that was missing: the refresh happily wrote a workbook
# whose "All people" row was 30.50 hours short of the database, and the gap was
# only noticed because the verification step added it up by hand afterwards.
# Hours that reach the sheet but not the roster mean a person nobody can see,
# so fail the build rather than publish a report that under-reports them.
roster_emails = {(r.get("email") or "").strip().lower() for r in (old.get("people") or [])}
missing = sorted({r["email"].strip().lower() for r in rows} - roster_emails)
assert not missing, (
    "these people have hours but are on no roster list, so they would be "
    "invisible on Dedication vs plan and Not logging: %s" % ", ".join(missing))
