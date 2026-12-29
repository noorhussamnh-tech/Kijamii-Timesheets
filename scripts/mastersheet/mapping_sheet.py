#!/usr/bin/env python3
"""How the timesheet data is read, written out so it can be checked."""
import json, os, sys, collections, datetime as dt
sys.path.insert(0, "/home/user/Kijamii-Timesheets/scripts/accounts")
import canon
sys.path.insert(0, "/home/user/Kijamii-Timesheets/scripts/mastersheet")
import names as N
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

# Where map_entries.json and map_people.json live, and where the workbook is written.
S = os.environ.get("MAPPING_DIR", os.path.dirname(os.path.abspath(__file__))) + "/"
entries = json.load(open(S + "map_entries.json"))
people  = json.load(open(S + "map_people.json"))
MAP     = json.load(open("/home/user/Kijamii-Timesheets/scripts/accounts/accounts.json"))
OTHER   = "Other (please fill in)"
MARKET_OF = {n.strip().lower(): m for n, m in canon.load_markets() if m}
ALIAS = {"amana foods": "Hana", "oxford": "Oxford Brookes"}

# What Noor filled into "accounts to confirm" on 29 December.
ASSIGNED = {
 "Arla":("AMCC REG UAE","UAE"), "Suez Canal Bank":("AMCC REG EG","EG"),
 "AUD":("AMCC REG EG","EG"), "Magrabi":("AMCC REG UAE","UAE"),
 "Yoodles":("AMCC REG EG","EG"), "American Tourister":("AMCC REG EG","EG"),
 "Himalaya":("AMCC REG UAE","UAE"), "Dr Beckmann":("AMCC REG UAE","UAE"),
 "Doliprane":("AMCC REG EG","EG"), "ADNOC":("AMCC REG UAE","UAE"),
 "Oxford Brookes":("AMCC REG EG","EG"), "Bepanthen":("AMCC KSA","KSA"),
 "Midea":("AMCC REG EG","EG"), "Al Arabia":("AMCC REG EG","EG"),
 "Changan":("AMCC KSA","KSA"), "Pledge":("AMCC REG EG","EG"),
 "GB Corp":("AMCC REG EG","EG"), "Clear":("AMCC REG EG","EG"),
 "Glade":("AMCC REG EG","EG"), "AAST":("AMCC REG EG","EG"),
 "EUI (Pitch)":("AMCC REG EG","EG"), "Armani":("AMCC REG EG","EG"),
 "Lansinoh":("AMCC REG UAE","UAE"), "MYF":("AMCC REG EG","EG"),
 "Garnier":("AMCC REG EG","EG"), "Kijamii":("AMCC REG EG","EG"),
 "Google":("AMCC REG UAE","UAE"), "AUB":("AMCC REG EG","EG"),
 "DEWA":("AMCC REG UAE","UAE"), "Zen HR":("AMCC REG EG","EG"),
 "Loreal":("AMCC REG EG","EG"), "Samsonite":("AMCC REG EG","EG"),
 "Burger King":("AMCC KSA","KSA"), "Baskin Robbins":("AMCC REG UAE","UAE"),
 "Metlife":("AMCC REG EG","EG"), "AT & AAST":("AMCC REG EG","EG"),
 "Bayer Pitch":("AMCC REG KSA","KSA"), "E&":("AMCC REG UAE","UAE"),
 "Limitless Naturals":("AMCC REG EG","EG"), "Sanofi":("AMCC REG EG","EG"),
}

# Markets Noor wrote straight onto the Accounts tab on 29 December, with no team beside them.
NOOR_MKT = {}

# The working week each configuration means, in the words a reader needs.
WEEK={"KSA":"Sun-Thu (KSA)","EG_UAE":"Sun-Thu (EG/UAE)","MON_FRI":"Mon-Fri (EG/UAE)"}

HEAD=Font(name="Arial",size=10,bold=True,color="FFFFFF"); INK=Font(name="Arial",size=10)
BOLD=Font(name="Arial",size=10,bold=True); NOTE=Font(name="Arial",size=9,color="595959")
TITLE=Font(name="Arial",size=14,bold=True); WARN=Font(name="Arial",size=10,color="C0392F",bold=True)
FILLH=PatternFill("solid",fgColor="1D1D1F"); FILLW=PatternFill("solid",fgColor="FDE7E4")
FILLG=PatternFill("solid",fgColor="F2F0EE")

wb=Workbook(); wb.remove(wb.active)
def sheet(name, cols, title=None, blurb=None):
    ws=wb.create_sheet(name); r=1
    if title:
        ws.cell(1,1,title).font=TITLE
        if blurb: ws.cell(2,1,blurb).font=NOTE
        r=4
    for i,(h,w) in enumerate(cols,1):
        ws.column_dimensions[get_column_letter(i)].width=w
        c=ws.cell(r,i,h); c.font, c.fill = HEAD, FILLH
        c.alignment=Alignment(horizontal="left",wrap_text=True)
    ws.freeze_panes=ws.cell(r+1,1).coordinate
    return ws, r

def resolve_account(client, other):
    """Exactly what the report does, and why."""
    if client != OTHER:
        return ALIAS.get((client or "").strip().lower(), client), "Picked from the dropdown"
    t=(other or "").strip()
    if not t: return "Not named (Other box blank)", "Other box left empty"
    if canon.INTERNAL.search(t): return "Internal / non-client", "Typed, reads as internal time"
    k=canon.match(t, MAP)
    if k:
        a=MAP["accounts"][k]
        return ALIAS.get(a["name"].strip().lower(), a["name"]), "Typed, folded onto a known account"
    return ALIAS.get(t.strip().lower(), t), "Typed, matches no known account"

# ---------------------------------------------------------------- Read me
ws=wb.create_sheet("Read me")
ws.column_dimensions["A"].width=118
rows=[
 ("How the timesheet data is read", TITLE),
 ("Written out so every rule can be checked rather than taken on trust. Snapshot %s."
  % dt.datetime.now().strftime("%Y-%m-%d %H:%M"), NOTE),
 ("", INK),
 ("This sheet is the control panel. Where it and the database disagree, this sheet is the", INK),
 ("question and the database is the answer, until you change one of them.", INK),
 ("", INK),
 ("THE TABS", BOLD),
 ("People — every active employee and everything the system knows about them.", INK),
 ("Reporting lines — who manages whom, and where a reporting line points at nobody.", INK),
 ("Access — who can open the timesheet, who cannot, and exactly why.", INK),
 ("Accounts — every account, every spelling of it, and the team you assigned.", INK),
 ("Entry mapping — one row per entry, showing how each was read.", INK),
 ("Open questions — what is still undecided, and what it is worth in hours.", INK),
 ("", INK),
 ("THE RULES", BOLD),
 ("", INK),
 ("1. WHO IS IN THE REPORT", BOLD),
 ("Everybody in the company directory who logs timesheets, plus anybody with hours. Your own", INK),
 ("hours are excluded everywhere, by your standing instruction. Nothing is deleted: your entries", INK),
 ("stay in the database and the app still shows them to you.", INK),
 ("People with no hours who are not in the pilot roster are counted but not chased.", INK),
 ("", INK),
 ("2. WHO CAN GET IN", BOLD),
 ("A verified kijamii.com account creates an employee record on first sign-in. The record must", INK),
 ("then be marked onboarded, which happens when the person is in the company directory.", INK),
 ("Somebody absent from the directory is created but never onboarded, so they are blocked.", INK),
 ("A blank entity used to block people too; since 27 December it does not.", INK),
 ("", INK),
 ("3. MARKET AND WORKING WEEK", BOLD),
 ("Market comes from the directory entity: Kijamii = EG, UAE = UAE, KSA = KSA. When the entity", INK),
 ("is blank the sub-unit is read instead, because the Saudi teams carry it there (AMCC KSA).", INK),
 ("The entity always wins where both can be read. KSA gets the KSA configuration, everyone else", INK),
 ("EG_UAE; both run Sunday to Thursday. A third week, Monday to Friday, is set by hand and the", INK),
 ("directory never overwrites it. Hana Amgad and Mohamed Onsy are on it.", INK),
 ("A value the directory does not carry never erases one already on the record.", INK),
 ("", INK),
 ("4. TEAM AND VERTICAL", BOLD),
 ("A team is AMCC REG EG, AMCC KSA, Sports CTFC and so on — it always ends in its market.", INK),
 ("REG 1, REG 2 and REG 3 are People & Culture sub-units, not teams.", INK),
 ("A vertical is read off the team name: Sports, Entertainment, Consumer Insights, Media Buying,", INK),
 ("Production. AMCC is named too, so rows belonging to no vertical say so instead of being blank.", INK),
 ("The Team column shows the team somebody is staffed to. A label that is not a team is cleared.", INK),
 ("", INK),
 ("5. THE TEAM ON AN ENTRY", BOLD),
 ("Nobody types this. The database works it out: which of this person's teams also works this", INK),
 ("account? One match is used. Several, and the entry's own market chooses between them. If the", INK),
 ("account is none of theirs and they are on exactly one team, that team is used. Otherwise blank.", INK),
 ("Blank means the hours are missing from every team and vertical view while still counting in", INK),
 ("the totals. That is the single biggest way hours go quiet.", INK),
 ("", INK),
 ("6. ACCOUNTS AND SPELLINGS", BOLD),
 ("A name typed into the Other box is folded onto a known account. Arla arrived fourteen ways.", INK),
 ("Two names that merely look alike are never merged: an unmerged account is a visible gap,", INK),
 ("a wrongly merged one is an invisible lie. Pairs it cannot settle are reported, not guessed.", INK),
 ("Puck is folded into Arla on your instruction.", INK),
 ("", INK),
 ("7. MARKET ON AN ENTRY", BOLD),
 ("The entry's own market always wins. The account's market only fills a blank.", INK),
 ("So an account you marked EG still reports UAE hours as UAE if that is how they were logged.", INK),
 ("This is a rule you may want changed — see Open questions.", INK),
 ("", INK),
 ("8. NAMES", BOLD),
 ("One person, one name. The Manager column is typed against a legal name and the Person column", INK),
 ("shows the timesheet name; they are matched so the same colleague reads the same way in both.", INK),
 ("Transliteration is normalised first (Abd Elwahab = Abdelwahab, Hussein = Hussien).", INK),
 ("A match must beat the runner-up clearly and agree on the first name, or it is left alone.", INK),
 ("", INK),
 ("9. HOURS", BOLD),
 ("No assumed dedication exceeds 100% or 160 hours a month unless the person logs more.", INK),
 ("Drafts count in the totals and are shown separately. The monthly ceiling pro-rates by working", INK),
 ("days elapsed, not by calendar days.", INK),
]
for i,(t,f) in enumerate(rows,1):
    c=ws.cell(i,1,t); c.font=f; c.alignment=Alignment(wrap_text=False)

# ---------------------------------------------------------------- People
pool={}; shown={}
for p in people:
    if p.get("display"): pool[p["display"]]=p["email"]
    if p.get("legal"):   pool[p["legal"]]=p["email"]
    shown[p["email"]]=p.get("display") or p["email"]

def mgr_resolved(typed):
    if not (typed or "").strip(): return "", "No manager on file"
    k=N.resolve(typed, pool)
    if k and shown.get(k): return shown[k], "Matched to somebody on the roster"
    return "", "Typed name matches nobody on the roster"

ws,R=sheet("People",
  [("Name",26),("Legal name",38),("Email",30),("Market",8),("Working week",13),
   ("Team(s) staffed",34),("Vertical",15),("Department",20),("Function",18),("Title",28),
   ("Manager (as shown)",26),("Manager (as typed by P&C)",40),("How the manager was matched",30),
   ("Logs timesheet",13),("Can get in",11),("Ever signed in",13),("Hours",9),("Last logged",12)],
  "Every active employee, and everything the system knows about them",
  "The two manager columns are the same person. The left is how the report shows them; the right is what People & Culture typed.")
def vertical_of(team):
    t=(team or "").strip().lower()
    for stem,name in (("sports","Sports"),("entertainment","Entertainment"),
                      ("consumer insights","Consumer Insights"),("mpb","Media Buying"),
                      ("production","Production"),("amcc","AMCC"),("g&a","G&A")):
        if t.startswith(stem): return name
    return ""
n=R
for p in sorted(people,key=lambda q:(q.get("display") or "")):
    n+=1
    m_show,m_how = mgr_resolved(p.get("manager_typed"))
    first=(p.get("teams") or "").split(" + ")[0] if p.get("teams") else ""
    vals=[p.get("display"),p.get("legal") or "",p["email"],p.get("market") or "",
          WEEK.get(p.get("config"), "Sun-Thu (EG/UAE)"),
          p.get("teams") or "",vertical_of(first),p.get("dept") or "",p.get("func") or "",
          p.get("title") or "",m_show,p.get("manager_typed") or "",m_how,
          "Yes" if p.get("logs") else "No",
          "Yes" if p.get("onboarded") else "BLOCKED",
          "Yes" if p.get("signed_in") else "No",
          round(float(p.get("hours") or 0),2), p.get("last") or ""]
    for col,v in enumerate(vals,1):
        c=ws.cell(n,col,v); c.font=BOLD if col==1 else INK
        if col==17: c.number_format="0.00"
        if col==15 and v=="BLOCKED": c.font, c.fill = WARN, FILLW
        if col==13 and v.startswith("Typed name matches"): c.fill=FILLW
        if col==6 and not v: c.fill=FILLW
ws.auto_filter.ref="A%d:R%d"%(R,n)
print("People: %d" % (n-R))

# ------------------------------------------------------- Reporting lines
ws,R=sheet("Reporting lines",
  [("Manager (as shown)",28),("Manager (as typed by P&C)",42),("On the roster?",14),
   ("Direct reports",14),("With hours",11),("Blocked",9),("Who reports to them",80)],
  "Who manages whom",
  "A manager who is not on the roster has left or was never in the directory; their reports show no manager until you give one.")
by_mgr=collections.defaultdict(list)
for p in people: by_mgr[(p.get("manager_typed") or "").strip()].append(p)
n=R
for typed,rep in sorted(by_mgr.items(), key=lambda kv:-len(kv[1])):
    n+=1
    m_show,m_how = mgr_resolved(typed)
    on = "Yes" if m_show else ("—" if not typed else "No, not found")
    vals=[m_show or ("(nobody named)" if not typed else "(unmatched)"),
          typed or "", on, len(rep),
          sum(1 for r in rep if float(r.get("hours") or 0)>0),
          sum(1 for r in rep if not r.get("onboarded")),
          ", ".join(sorted(r.get("display") or "" for r in rep))]
    for col,v in enumerate(vals,1):
        c=ws.cell(n,col,v); c.font=BOLD if col==1 else INK
        c.alignment=Alignment(wrap_text=(col==7),vertical="top")
        if col==3 and on.startswith("No"): c.font, c.fill = WARN, FILLW
ws.auto_filter.ref="A%d:G%d"%(R,n)

# --------------------------------------------------------------- Access
ws,R=sheet("Access",
  [("Name",28),("Email",30),("Can get in",12),("Why",56),("Ever signed in",13),
   ("Logs timesheet",14),("In the directory",15),("Hours",9)],
  "Who can open the timesheet, and who cannot",
  "A record is created on first sign-in with a verified kijamii.com address, but it only opens once the person is marked onboarded, which the company directory does.")
n=R
for p in sorted(people,key=lambda q:(q.get("onboarded"), (q.get("display") or ""))):
    n+=1
    if not p.get("onboarded"):
        why = ("Not in the company directory, so never onboarded" if not p.get("in_directory")
               else "In the directory but not onboarded")
        ok="BLOCKED"
    elif not p.get("logs"):
        ok, why = "Yes", "Opens the timesheet but is not expected to log (set deliberately)"
    elif not p.get("signed_in"):
        ok, why = "Yes", "Can get in, but has never opened it"
    else:
        ok, why = "Yes", "Signed in and logging"
    vals=[p.get("display"),p["email"],ok,why,"Yes" if p.get("signed_in") else "No",
          "Yes" if p.get("logs") else "No","Yes" if p.get("in_directory") else "No",
          round(float(p.get("hours") or 0),2)]
    for col,v in enumerate(vals,1):
        c=ws.cell(n,col,v); c.font=BOLD if col==1 else INK
        if col==3 and v=="BLOCKED": c.font, c.fill = WARN, FILLW
        if col==8: c.number_format="0.00"
ws.auto_filter.ref="A%d:H%d"%(R,n)

# ------------------------------------------------------------- Accounts
acc=collections.defaultdict(lambda:{"h":0.0,"sp":set(),"ppl":set(),"EG":0.0,"UAE":0.0,
                                    "KSA":0.0,"none":0.0,"how":set(),"teams":set()})
for e in entries:
    name,how = resolve_account(e["c"], e.get("o"))
    a=acc[name]; h=float(e["h"]); a["h"]+=h; a["how"].add(how)
    a["sp"].add((e.get("o") or e["c"]) or ""); a["ppl"].add(e["p"])
    a[e["mk"] if e["mk"] in ("EG","UAE","KSA") else "none"]+=h
    if e.get("team"): a["teams"].add(e["team"])
ws,R=sheet("Accounts",
  [("Account as reported",26),("Hours",9),("People",8),("How it was recognised",34),
   ("Team you assigned",18),("Market you assigned",18),("Market on file",13),
   ("EG",9),("UAE",9),("KSA",9),("No market",10),
   ("Teams currently on its entries",28),("Every spelling typed",60)],
  "Every account, every spelling, and the team you assigned",
  "'Account as reported' is the one name the report uses. 'Every spelling typed' is what people actually wrote.")
n=R
for name,a in sorted(acc.items(), key=lambda kv:-kv[1]["h"]):
    n+=1
    team,mkt = ASSIGNED.get(name,("",""))
    if not mkt: mkt = NOOR_MKT.get(name,"")
    vals=[name,round(a["h"],2),len(a["ppl"]),"; ".join(sorted(a["how"])),team,mkt,
          MARKET_OF.get(name.strip().lower(),""),round(a["EG"],2),round(a["UAE"],2),
          round(a["KSA"],2),round(a["none"],2),", ".join(sorted(a["teams"])) or "(none)",
          ", ".join(sorted(x for x in a["sp"] if x))]
    for col,v in enumerate(vals,1):
        c=ws.cell(n,col,v); c.font=BOLD if col==1 else INK
        if col in (2,8,9,10,11): c.number_format="0.00"
        c.alignment=Alignment(wrap_text=(col in (4,12,13)),vertical="top")
        if col==12 and v=="(none)": c.fill=FILLW
ws.auto_filter.ref="A%d:M%d"%(R,n)
print("Accounts: %d" % (n-R))

# -------------------------------------------------------- Entry mapping
ws,R=sheet("Entry mapping",
  [("Date",11),("Person",24),("What they typed or picked",30),("Account as reported",24),
   ("How it was recognised",32),("Market on the entry",17),("Market the report uses",19),
   ("Team on the entry",18),("How that team was decided",54),("Status",11),("Hours",9)],
  "One row per entry, and how each was read",
  "The two market columns differ only where the entry named no market and the account's own market filled it.")
n=R
for e in sorted(entries,key=lambda r:(r["d"],r["p"])):
    n+=1
    name,how = resolve_account(e["c"], e.get("o"))
    mk = e["mk"]
    used = mk or MARKET_OF.get(name.strip().lower()) or ""
    if e.get("team"):
        if e["ovl"]==1:
            why="Only one of their teams works this account"
        elif e["ovl"]>1:
            why="Several of their teams work it, so the entry's market chose"
        elif e["ptn"]==1:
            why="The account is none of theirs, and they are on exactly one team"
        else:
            # Honest about the limit of this column: the team was written when
            # the entry was saved, and the staffing or the account's teams have
            # changed since. Re-deriving it today would produce nothing, so the
            # stored value is history rather than something the current rule
            # would reach.
            why=("Set when the entry was saved. Today's rule would leave this "
                 "blank, so it is history rather than a current derivation.")
    elif e["ptn"]==0:   why="BLANK — this person is on no team at all"
    elif e["ctn"]==0:   why="BLANK — this account is linked to no team"
    elif e["ovl"]==0:   why="BLANK — none of their teams works this account"
    else:               why="BLANK — several teams match and the entry names no market"
    vals=[e["d"],e["p"],(e.get("o") or e["c"]),name,how,mk or "(none)",used or "(none)",
          e.get("team") or "(none)",why,e["st"],float(e["h"])]
    for col,v in enumerate(vals,1):
        c=ws.cell(n,col,v); c.font=INK
        if col==11: c.number_format="0.00"
        if col==9 and v.startswith("BLANK"): c.fill=FILLW
        if col==7 and not mk and used: c.fill=PatternFill("solid",fgColor="FFF2CC")
ws.auto_filter.ref="A%d:K%d"%(R,n)
print("Entry mapping: %d rows" % (n-R))

# ------------------------------------------------------- Open questions
ws,R=sheet("Open questions",
  [("What",46),("Worth (hours)",13),("Detail",92)],
  "What is still undecided, and what it costs",
  "Each of these is a decision, not a bug. Until it is made, the hours behave as described.")
q=[]
teamless=sum(float(e["h"]) for e in entries if not e.get("team"))
q.append(("Accounts still without a team", round(teamless,2),
  "Most of this is pitch work. A pitch is not a signed client, so it has no account record "
  "and no team can be attached to it -- that is deliberate, not a fault. The project type on "
  "an entry does not settle it either: American Tourister carries 44 hours typed as Campaign "
  "and is still a pitch, so the label people pick is not evidence a pitch has converted. "
  "Pitches, Applies On All and Pwc are the three with no team and no pitch behind them."))
dis=[]
for name,(team,mkt) in ASSIGNED.items():
    a=acc.get(name)
    if not a: continue
    named=a["EG"]+a["UAE"]+a["KSA"]
    if named and mkt and a.get(mkt,0) < named*0.5:
        dis.append("%s (you said %s, hours are EG %.2f / UAE %.2f / KSA %.2f)"
                   % (name,mkt,a["EG"],a["UAE"],a["KSA"]))
q.append(("Accounts where your market and the logged hours disagree", "",
  ("The entry's own market wins today, so these still report as logged: " + "; ".join(sorted(dis)))
  if dis else "None."))
q.append(("Should an account's market override the entry's?", "",
  "Today it does not — it only fills a blank. You have now set a market per account, so you may "
  "want it to win instead. That is a rule change and it has not been made."))
# Internal time is unbilled, not a gap: Noor's instruction on 29 December.
unbilled=sum(float(e["h"]) for e in entries
             if not e.get("team") and resolve_account(e["c"], e.get("o"))[0] == "Internal / non-client")
q.append(("Internal time, unbilled", round(unbilled,2),
  "All-hands, inductions, interviews, handovers and one-to-ones, typed into the Other box. "
  "Not client work and not a fault: report it as unbilled hours. It has no team because it "
  "belongs to no account."))
# The one shape of blank team that is nobody's intention: the person is staffed, the account
# is linked, and the two do not meet.
blocked=[e for e in entries if not e.get("team") and e["ptn"] and e["ctn"] and not e["ovl"]]
who=collections.Counter()
for e in blocked:
    who["%s on %s" % (e["p"], resolve_account(e["c"], e.get("o"))[0])] += float(e["h"])
q.append(("Hours that can reach no team", round(sum(float(e["h"]) for e in blocked),2),
  "The person is on a team, the account is linked to a team, and they are not the same team, "
  "so the hours count in the totals but appear under no team. Not a pitch and not internal "
  "time -- somebody worked an account their team does not hold: "
  + "; ".join("%s %.2f h" % (k, v) for k, v in who.most_common(6)) + "."))
q.append(("Eman Al-Tawab's manager", "",
  "Parked at your request. The Manager column shows the legal name, "
  "'Moustafa Magdy Moustafa Ahmed El Sokaly'."))
q.append(("Bepanthen", round(acc.get("Bepanthen",{}).get("h",0),2),
  "The pitch was worked by the UAE team and the account moves to the Saudi team, so Bepanthen "
  "is linked to both. The hours already logged are UAE and read as AMCC REG UAE; anything "
  "logged as KSA from now on reads as AMCC KSA. No decision needed unless that is wrong."))
nomkt=sum(float(e["h"]) for e in entries if not e["mk"])
q.append(("Entries with no market at all", round(nomkt,2),
  "Nobody set a market on these. The account's market fills it where there is one; otherwise "
  "the hours are unattributed."))
blocked=[p for p in people if not p.get("onboarded")]
q.append(("People who cannot get in", len(blocked),
  ", ".join(sorted(p.get("display") or p["email"] for p in blocked)) or "Nobody."))
unmatched=sorted({(p.get("manager_typed") or "").strip() for p in people
                  if (p.get("manager_typed") or "").strip() and not N.resolve(p["manager_typed"], pool)})
q.append(("Reporting lines pointing at nobody", len(unmatched),
  ", ".join(unmatched) or "None."))
never=[p for p in people if p.get("logs") and not p.get("signed_in")]
q.append(("Expected to log but never signed in", len(never),
  "%d people. They are not on the chase list because they have no hours, which is your decision "
  "to revisit." % len(never)))
n=R
for what,worth,detail in q:
    n+=1
    for col,v in enumerate((what,worth,detail),1):
        c=ws.cell(n,col,v); c.font=BOLD if col==1 else INK
        c.alignment=Alignment(wrap_text=True,vertical="top")
        if col==2 and isinstance(v,float): c.number_format="0.00"

order=["Read me","People","Reporting lines","Access","Accounts","Entry mapping","Open questions"]
wb._sheets=[wb[x] for x in order if x in wb.sheetnames]
out=S+"how the data is read.xlsx"
wb.save(out)
print("saved:", out)
print("tabs:", " | ".join(wb.sheetnames))
