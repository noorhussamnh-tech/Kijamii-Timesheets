#!/usr/bin/env python3
"""The weekly timesheet report: the mastersheet's tabs, told as a story.

Each section is rendered as its own block so it can be sliced out and made a
link: clicking any chart opens that tab of the sheet. Colour follows the rules
-- magnitude in one hue, markets as a validated three-colour set, variance as a
validated warm/cool pair with a visible zero, and status colours that always
carry a label.
"""
import json

S = json.load(open("stats.json"))
SHEET = "https://docs.google.com/spreadsheets/d/1aZyYJCwkrnlp7WjAGhKpHjVbsvYY6rhrtEiR_f0XpVA/edit"
GID = {"Read me": 661812608, "Entries": 116225294,
       "Account x person": 1684887615, "Master data": 1740594140,
       "Dedication vs plan": 1889630104, "By account": 1241362142,
       "Not logging": 669316404, "Data quality": 348927681}
def tab(name):
    return "%s#gid=%d" % (SHEET, GID[name])

# Kijamii: ink, bone, stone, torch. Torch ramp for magnitude; the markets set
# and the variance pair both cleared validate_palette.js on a white surface.
INK, MUTE, LINE = "#1D1D1F", "#6B6B70", "#E2DDD8"
BONE, STONE = "#F2EFEC", "#D5D1CD"
TORCH = "#CC4221"
TEAL = "#1D7FA3"
OCHRE = "#B07C2A"
NEUT = "#C6C0B9"
ST = {"critical": "#8E1F12", "serious": "#CC4221",
      "warning": "#B07C2A", "good": "#2E7D4F"}
GEO = "'Futura','Futura Now','Century Gothic','Avenir Next',Arial,sans-serif"
SANS = "Arial,Helvetica,sans-serif"
T = ' role="presentation" cellpadding="0" cellspacing="0" border="0"'

def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def h(x):
    x = float(x)
    return "{:,.0f}".format(x) if abs(x) >= 10 else ("%.2f" % x).rstrip("0").rstrip(".")

def pc(x):
    x = float(x)
    return "&lt;0.1" if 0 < x < 0.05 else ("%.1f" % x).rstrip("0").rstrip(".")

def zz(px):
    return '<div style="height:%dpx;font-size:0;line-height:0;">&nbsp;</div>' % px

def sec_open(name, head, sub):
    """A section block. The id lets the renderer slice it out as one image."""
    return (
      '<table%s width="100%%" id="sec-%s" style="background:#FFFFFF;"><tr>'
      '<td style="padding:26px 30px 22px 30px;">'
      '<table%s width="100%%"><tr>'
      '<td style="font:bold 10px %s;letter-spacing:2px;text-transform:uppercase;'
      'color:%s;">%s</td>'
      '<td align="right" style="font:bold 9px %s;letter-spacing:1.2px;'
      'text-transform:uppercase;color:%s;">Open tab &rarr;</td>'
      '</tr></table>'
      '%s<div style="font:normal 21px/1.3 %s;color:%s;">%s</div>'
      '%s<div style="font:normal 13px/1.55 %s;color:%s;">%s</div>%s'
      % (T, name.replace(" ", "-"), T, GEO, TORCH, esc(name), SANS, TORCH,
         zz(9), GEO, INK, esc(head), zz(7), SANS, MUTE, sub, zz(16)))

def sec_close():
    return '</td></tr></table>'

def bars(rows, maxv, colors=None, namew=130, unit="h"):
    out = ['<table%s width="100%%">' % T]
    for i, (name, val, note) in enumerate(rows):
        p = max(1.5, 100.0 * float(val) / maxv) if maxv else 1.5
        col = colors[i] if colors else TORCH
        out.append(
          '<tr>'
          '<td width="%d" style="padding:0 12px 7px 0;font:normal 12px/1.3 %s;'
          'color:%s;vertical-align:middle;">%s</td>'
          '<td style="padding:0 0 7px 0;vertical-align:middle;">'
          '<table%s width="100%%"><tr>'
          '<td width="%.2f%%" style="background:%s;border-radius:0 3px 3px 0;'
          'height:15px;font-size:0;line-height:0;">&nbsp;</td>'
          '<td style="font-size:0;line-height:0;">&nbsp;</td></tr></table></td>'
          '<td width="76" align="right" style="padding:0 0 7px 12px;font:bold 13px %s;'
          'color:%s;vertical-align:middle;white-space:nowrap;">%s%s</td>'
          '<td width="62" align="right" style="padding:0 0 7px 10px;font:normal 11px %s;'
          'color:%s;vertical-align:middle;white-space:nowrap;">%s</td></tr>'
          % (namew, SANS, INK, esc(name), T, p, col, SANS, INK, h(val), unit,
             SANS, MUTE, esc(note)))
    out.append('</table>')
    return "".join(out)

def insight(txt):
    return ('%s<div style="font:normal 12px/1.6 %s;color:%s;border-left:3px solid %s;'
            'padding-left:12px;">%s</div>' % (zz(14), SANS, MUTE, STONE, txt))

P = S["pulse"]
pmax = max(p["h"] for p in P) or 1
prior = sum(p["h"] for p in P[:7])
week = S["week_h"]
drop = round(100 * (prior - week) / prior) if prior else 0

B = []
B.append('<table%s width="100%%" style="background:%s;"><tr><td align="center" '
         'style="padding:0;"><table%s width="640" style="max-width:640px;width:100%%;">'
         % (T, BONE, T))

# masthead
B.append('<tr><td style="background:%s;padding:26px 30px;">'
  '<table%s width="100%%"><tr>'
  '<td style="font:bold 17px %s;letter-spacing:3px;color:#FFFFFF;">KIJAMII</td>'
  '<td align="right" style="font:normal 10px %s;letter-spacing:1.4px;'
  'text-transform:uppercase;color:%s;">Timesheet &middot; week to %s</td>'
  '</tr></table></td></tr>' % (INK, T, GEO, SANS, STONE, S["asof"][:10]))

# hero
B.append('<tr><td style="background:%s;padding:30px 30px 26px 30px;">'
  '<div style="font:bold 11px %s;letter-spacing:2px;text-transform:uppercase;'
  'color:%s;">This week</div>%s'
  '<table%s width="100%%"><tr>'
  '<td style="font:bold 52px/1 %s;color:%s;white-space:nowrap;">%s<span '
  'style="font-size:22px;color:%s;"> h</span></td>'
  '<td align="right" style="font:bold 15px %s;color:%s;white-space:nowrap;">&darr; %d%%</td>'
  '</tr></table>%s'
  '<div style="font:normal 14px/1.6 %s;color:%s;">against <b style="color:%s">%s h</b> '
  'the week before. Only <b style="color:%s">%d of %d</b> people logged anything at all.</div>'
  '%s<div style="font:italic 11px/1.5 %s;color:%s;">Recent days always read light &mdash; '
  'people backfill later in the week.</div>'
  '</td></tr>' % (BONE, SANS, TORCH, zz(10), T, GEO, INK, h(week), MUTE,
                  SANS, TORCH, drop, zz(14), SANS, INK, INK, h(prior),
                  TORCH, S["week_people"], S["people"], zz(10), SANS, MUTE))

B.append('<tr><td style="height:10px;font-size:0;line-height:0;background:%s;">&nbsp;</td></tr>' % BONE)

# ------------------------------------------------------------- Entries
B.append('<tr><td>' + sec_open("Entries", "Fourteen days of logging",
    "Each bar is one day. The working week runs Sunday to Thursday."))
cells = []
for p in P:
    bar = max(3, int(round(66.0 * p["h"] / pmax)))
    weekend = p["dow"] in ("Fri", "Sat")
    cells.append(
      '<td width="7.14%%" valign="bottom" style="padding:0 2px;">'
      '<table%s width="100%%">'
      '<tr><td height="%d" style="font-size:0;line-height:0;">&nbsp;</td></tr>'
      '<tr><td height="%d" style="background:%s;border-radius:3px 3px 0 0;'
      'font-size:0;line-height:0;">&nbsp;</td></tr>'
      '<tr><td align="center" style="padding-top:6px;font:normal 9px %s;color:%s;">%s</td></tr>'
      '</table></td>' % (T, 66 - bar, bar, NEUT if weekend else TORCH,
                         SANS, MUTE, p["dow"][0]))
B.append('<table%s width="100%%"><tr>%s</tr></table>' % (T, "".join(cells)))
B.append(insight('Peak day <b style="color:%s">%s h</b>. The sheet holds '
                 '<b style="color:%s">%s</b> entries in all.'
                 % (INK, h(pmax), INK, "{:,}".format(S["entries"]))))
B.append(sec_close() + '</td></tr>')
B.append('<tr><td style="height:10px;font-size:0;line-height:0;background:%s;">&nbsp;</td></tr>' % BONE)

# -------------------------------------------------- Account x person
ta = S["top_accounts"]
B.append('<tr><td>' + sec_open("Account x person", "Where the hours actually went",
    "Eight biggest accounts of %d. On the right, how many people touched each." % S["n_accounts"]))
B.append(bars([(a["name"], a["h"], "%d people" % a["people"]) for a in ta], ta[0]["h"]))
arla = next((a["h"] for a in ta if a["name"] == "Arla"), 0)
B.append(insight('<b style="color:%s">Arla sits third at %s h</b> and was invisible until '
                 'this week &mdash; typed by hand nine different ways and counted as nine '
                 'different things. %s h were typed rather than picked from the list.'
                 % (INK, h(arla), h(S["typed_h"]))))
B.append(sec_close() + '</td></tr>')
B.append('<tr><td style="height:10px;font-size:0;line-height:0;background:%s;">&nbsp;</td></tr>' % BONE)

# ------------------------------------------------------------ Master data
mk = S["markets"]
cmap = {"EG": TORCH, "UAE": TEAL, "KSA": OCHRE, "Unattributed": NEUT}
B.append('<tr><td>' + sec_open("Master data", "Which market the work belongs to",
    "Every hour in the sheet, by the market on the entry."))
B.append(bars([(m["m"], m["h"], "%s%%" % pc(m["pct"])) for m in mk], mk[0]["h"],
              colors=[cmap.get(m["m"], NEUT) for m in mk], namew=104))
una = next((m["h"] for m in mk if m["m"] == "Unattributed"), 0)
B.append(insight('A quarter of the agency&rsquo;s time &mdash; <b style="color:%s">%s h</b> '
                 '&mdash; carries no market, so it sits outside every percentage. Nine people '
                 'account for all of it, and for four of them it is most of what they log.'
                 % (ST["critical"], h(una))))
B.append(sec_close() + '</td></tr>')
B.append('<tr><td style="height:10px;font-size:0;line-height:0;background:%s;">&nbsp;</td></tr>' % BONE)

# ----------------------------------------------- Dedication vs plan
D = S["dedication"]
mv = max(abs(x["var"]) for x in D) or 1
B.append('<tr><td>' + sec_open("Dedication vs plan",
    "%d of %d people are more than 15 points off plan" % (S["ded_off"], S["ded_total"]),
    "Share of each person&rsquo;s attributable hours that went to Egypt, against the share "
    "the OPS list says should. Right of the line is more Egypt than planned."))
dr = []
for x in D:
    v, w = x["var"], max(2.0, 100.0 * abs(x["var"]) / mv)
    col = TORCH if v > 0 else TEAL
    L = ('<table%s width="100%%"><tr><td style="font-size:0;line-height:0;">&nbsp;</td>'
         '<td width="%.2f%%" style="background:%s;border-radius:3px 0 0 3px;height:15px;'
         'font-size:0;line-height:0;">&nbsp;</td></tr></table>') % (T, w, col)
    R = ('<table%s width="100%%"><tr><td width="%.2f%%" style="background:%s;'
         'border-radius:0 3px 3px 0;height:15px;font-size:0;line-height:0;">&nbsp;</td>'
         '<td style="font-size:0;line-height:0;">&nbsp;</td></tr></table>') % (T, w, col)
    dr.append(
      '<tr><td width="122" style="padding:0 8px 7px 0;font:normal 12px %s;color:%s;'
      'white-space:nowrap;">%s</td>'
      '<td width="118" style="padding:0 0 7px 0;font-size:0;line-height:0;">%s</td>'
      '<td width="1" style="padding:0;background:%s;font-size:0;line-height:0;">&nbsp;</td>'
      '<td width="118" style="padding:0 0 7px 0;font-size:0;line-height:0;">%s</td>'
      '<td align="right" style="padding:0 0 7px 10px;font:normal 11px %s;color:%s;'
      'white-space:nowrap;">%d%% &rarr; <b style="color:%s">%d%%</b></td></tr>'
      % (SANS, INK, esc(x["name"]), L if v < 0 else "&nbsp;", STONE,
         R if v > 0 else "&nbsp;", SANS, MUTE, x["planned_eg"], INK, x["actual_eg"]))
B.append('<table%s width="100%%">%s</table>' % (T, "".join(dr)))
B.append('%s<table%s><tr>'
  '<td style="font-size:0;"><span style="display:inline-block;width:10px;height:10px;'
  'background:%s;border-radius:2px;"></span></td>'
  '<td style="padding:0 16px 0 7px;font:normal 11px %s;color:%s;">More Egypt than planned</td>'
  '<td style="font-size:0;"><span style="display:inline-block;width:10px;height:10px;'
  'background:%s;border-radius:2px;"></span></td>'
  '<td style="padding:0 0 0 7px;font:normal 11px %s;color:%s;">Less Egypt than planned</td>'
  '</tr></table>' % (zz(8), T, TORCH, SANS, MUTE, TEAL, SANS, MUTE))
B.append(insight('The plan comes from the OPS employee list. Where someone sits at the '
                 'extremes, <b style="color:%s">check the plan on file before you check the '
                 'person</b> &mdash; one here is planned 0%% Egypt and logs 100%%.' % INK))
B.append(sec_close() + '</td></tr>')
B.append('<tr><td style="height:10px;font-size:0;line-height:0;background:%s;">&nbsp;</td></tr>' % BONE)

# -------------------------------------------------------------- By account
B.append('<tr><td>' + sec_open("By account", "Still nothing to compare the hours against",
    "The scope columns sit empty and highlighted, waiting on the SAMs."))
B.append('<table%s width="100%%"><tr>'
  '<td width="50%%" style="background:%s;border-radius:3px;padding:16px 18px;">'
  '<div style="font:bold 30px/1 %s;color:%s;">%d</div>'
  '<div style="font:normal 11px %s;color:%s;padding-top:5px;">accounts with hours</div></td>'
  '<td width="10">&nbsp;</td>'
  '<td width="50%%" style="background:%s;border-radius:3px;padding:16px 18px;">'
  '<div style="font:bold 30px/1 %s;color:%s;">0</div>'
  '<div style="font:normal 11px %s;color:%s;padding-top:5px;">with scope on file</div></td>'
  '</tr></table>' % (T, BONE, GEO, INK, S["n_accounts"], SANS, MUTE,
                     BONE, GEO, ST["critical"], SANS, MUTE))
B.append(insight('Every hour in this report is what was <i>spent</i>. Until scope per account '
                 'per month arrives there is no over-servicing figure to be had &mdash; the '
                 'variance columns calculate themselves the moment a number is pasted in.'))
B.append(sec_close() + '</td></tr>')
B.append('<tr><td style="height:10px;font-size:0;line-height:0;background:%s;">&nbsp;</td></tr>' % BONE)

# ------------------------------------------------------------- Not logging
B.append('<tr><td>' + sec_open("Not logging",
    "%d people have not logged in a week or more" % S["chase_n"], "Longest silences first."))
cr = []
for c in S["chase"]:
    d = c["days"]
    sev = "critical" if d and d >= 21 else "serious" if d and d >= 14 else "warning"
    cr.append(
      '<tr><td width="18" style="padding:0 0 8px 0;font-size:0;">'
      '<span style="display:inline-block;width:10px;height:10px;background:%s;'
      'border-radius:5px;"></span></td>'
      '<td style="padding:0 0 8px 0;font:normal 12px %s;color:%s;">%s</td>'
      '<td align="right" style="padding:0 0 8px 10px;font:bold 12px %s;color:%s;'
      'white-space:nowrap;">%s</td>'
      '<td align="right" width="96" style="padding:0 0 8px 12px;font:normal 11px %s;'
      'color:%s;white-space:nowrap;">%s h on file</td></tr>'
      % (ST[sev], SANS, INK, esc(c["name"]), SANS, ST[sev],
         "never" if d is None else "%d days" % d, SANS, MUTE, h(c["h"])))
B.append('<table%s width="100%%">%s</table>' % (T, "".join(cr)))
B.append(sec_close() + '</td></tr>')
B.append('<tr><td style="height:10px;font-size:0;line-height:0;background:%s;">&nbsp;</td></tr>' % BONE)

# ----------------------------------------------------------- Data quality
B.append('<tr><td>' + sec_open("Data quality",
    "What is making the numbers less than whole", "Hours at stake, worst first."))
qr = []
for q in S["quality"]:
    if q["h"] <= 0:
        continue
    qr.append(
      '<tr><td width="18" valign="top" style="padding:0 0 10px 0;font-size:0;">'
      '<span style="display:inline-block;width:10px;height:10px;background:%s;'
      'border-radius:2px;"></span></td>'
      '<td valign="top" style="padding:0 0 10px 0;font:normal 12px/1.45 %s;color:%s;">%s</td>'
      '<td valign="top" align="right" style="padding:0 0 10px 10px;font:bold 12px %s;'
      'color:%s;white-space:nowrap;">%s h</td>'
      '<td valign="top" align="right" width="48" style="padding:0 0 10px 8px;'
      'font:normal 11px %s;color:%s;white-space:nowrap;">%s%%</td></tr>'
      % (ST[q["sev"]], SANS, INK, esc(q["what"]), SANS, INK, h(q["h"]),
         SANS, MUTE, pc(q["pct"])))
B.append('<table%s width="100%%">%s</table>' % (T, "".join(qr)))
B.append(sec_close() + '</td></tr>')

# footer
B.append('<tr><td style="background:%s;padding:26px 30px;">'
  '<div style="font:normal 11px/1.6 %s;color:%s;">Every chart above links to its tab in the '
  'mastersheet. Eight tabs: Read me &middot; Entries &middot; Account x person &middot; '
  'Master data &middot; Dedication vs plan &middot; By account &middot; Not logging &middot; '
  'Data quality.<br>Figures read live from the timesheet database at %s Cairo.</div>'
  '</td></tr>' % (INK.replace(INK, "#111113"), SANS, STONE, S["asof"]))
B.append('</table></td></tr></table>')

open("weekly.html", "w", encoding="utf-8").write(
  '<!doctype html><html><head><meta charset="utf-8">'
  '<meta name="viewport" content="width=device-width"></head>'
  '<body style="margin:0;padding:0;background:%s;">%s</body></html>' % (BONE, "".join(B)))
print("weekly.html written")
for k in GID:
    pass
print("sections:", ", ".join(GID))
