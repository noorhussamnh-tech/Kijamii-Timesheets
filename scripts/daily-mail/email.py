#!/usr/bin/env python3
"""The daily timesheet mail: the mastersheet's tabs, told as a story.

Email has no JavaScript, no hover and no SVG in most clients, so every chart
here is table cells with a background colour -- the one chart technique that
renders the same in Gmail, Outlook and on a phone. Colour still follows the
rules: one hue for magnitude, a validated warm/cool pair for variance, and
status colours that never carry meaning alone.
"""
import json

S = json.load(open("stats.json"))
SHEET = ("https://docs.google.com/spreadsheets/d/"
         "1aZyYJCwkrnlp7WjAGhKpHjVbsvYY6rhrtEiR_f0XpVA/edit")

INK, MUTE, LINE = "#1D1D1F", "#6B6B70", "#E2DDD8"
PAPER, CARD = "#F2EFEC", "#FFFFFF"
TORCH = "#CC4221"            # magnitude, one hue
COOL = "#1D7FA3"             # the other pole of the variance pair
NEUT = "#C9C4BE"
ST = {"critical": "#8E1F12", "serious": "#CC4221",
      "warning": "#B4700E", "good": "#2E7D4F"}

SERIF = "Georgia,'Times New Roman',serif"
SANS = "Arial,Helvetica,sans-serif"

STYLE = (
 "<style>"
 "body{margin:0;padding:0;background:#F2EFEC;}"
 ".s{font-family:Arial,Helvetica,sans-serif;}"
 ".g{font-family:Georgia,'Times New Roman',serif;}"
 ".ink{color:#1D1D1F;}.mu{color:#6B6B70;}"
 ".lab{font:bold 10px Arial,Helvetica,sans-serif;letter-spacing:1.6px;"
 "text-transform:uppercase;color:#CC4221;}"
 ".h2{font:normal 19px/1.35 Georgia,'Times New Roman',serif;color:#1D1D1F;}"
 ".sub{font:normal 13px/1.55 Arial,Helvetica,sans-serif;color:#6B6B70;}"
 ".nm{font:normal 12px/1.3 Arial,Helvetica,sans-serif;color:#1D1D1F;"
 "vertical-align:middle;}"
 ".val{font:bold 12px Arial,Helvetica,sans-serif;color:#1D1D1F;"
 "vertical-align:middle;white-space:nowrap;}"
 ".note{font:normal 11px Arial,Helvetica,sans-serif;color:#6B6B70;"
 "vertical-align:middle;white-space:nowrap;}"
 ".body{font:normal 12px/1.55 Arial,Helvetica,sans-serif;color:#6B6B70;}"
 ".fine{font:italic 11px/1.45 Arial,Helvetica,sans-serif;color:#6B6B70;}"
 ".z{font-size:0;line-height:0;}"
 "</style>")
T = ' role="presentation" cellpadding="0" cellspacing="0" border="0"'


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

def h(x):
    """Whole hours once a figure is big enough that the quarter-hour is noise."""
    x = float(x)
    if abs(x) >= 10:
        return "{:,.0f}".format(x)
    return ("%.2f" % x).rstrip("0").rstrip(".")

def pc(x):
    """A share that rounds to nothing is shown as a floor, not as zero."""
    x = float(x)
    return "&lt;0.1" if 0 < x < 0.05 else ("%.1f" % x).rstrip("0").rstrip(".")

def rule():
    return ('<tr><td style="padding:0;border-top:1px solid %s;'
            'font-size:0;line-height:0;">&nbsp;</td></tr>' % LINE)

def section(label, head, sub=""):
    """A tab's name, then the sentence that says why it matters."""
    s = ('<tr><td style="padding:30px 28px 0 28px;">'
         '<div class="lab">%s</div>'
         '<div class="z" style="height:7px">&nbsp;</div>'
         '<div class="h2">%s</div>'
         % (esc(label), esc(head)))
    if sub:
        s += ('<div class="z" style="height:6px">&nbsp;</div>'
              '<div class="sub">%s</div>'
              % (sub,))
    return s + "</td></tr>"

def hbar(rows, maxv, color=TORCH, unit="h", namew=132, greys=()):
    """Horizontal bars. One hue: a single series needs no legend, the row
    label carries identity, and the value is written out so colour is never
    the only thing saying how big it is."""
    out = ['<table role="presentation" cellpadding="0" cellspacing="0" '
           'border="0" width="100%" style="border-collapse:separate;">']
    for name, val, note in rows:
        pct = max(1.5, 100.0 * float(val) / maxv) if maxv else 1.5
        fill = NEUT if name in greys else color
        out.append(
          '<tr>'
          '<td width="%d" class="nm" style="padding:0 10px 6px 0">%s</td>'
          '<td style="padding:0 0 6px 0;vertical-align:middle;">'
            '<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%%">'
            '<tr><td width="%.2f%%" style="background:%s;border-radius:3px;'
            'height:13px" class="z">&nbsp;</td>'
            '<td class="z">&nbsp;</td></tr></table></td>'
          '<td width="74" align="right" class="val" style="padding:0 0 6px 10px">%s%s</td>'
          '<td width="58" align="right" class="note" style="padding:0 0 6px 8px">%s</td>'
          '</tr>' % (namew, esc(name), pct, fill, h(val), unit, esc(note)))
    out.append("</table>")
    return "".join(out)

# ----------------------------------------------------------------- the mail
P = S["pulse"]
pmax = max(p["h"] for p in P) or 1
prior = sum(p["h"] for p in P[:7])
week = S["week_h"]
drop = round(100 * (prior - week) / prior) if prior else 0

B = []
B.append('<div style="display:none;max-height:0;overflow:hidden;opacity:0;">'
         '%s h logged this week, down %d%% on last week. %d of %d people logged.'
         '</div>' % (h(week), drop, S["week_people"], S["people"]))
B.append('<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
         'width="100%%" style="background:%s;"><tr><td align="center" '
         'style="padding:26px 12px;">' % PAPER)
B.append('<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
         'width="640" style="max-width:640px;width:100%%;background:%s;'
         'border:1px solid %s;border-radius:4px;">' % (CARD, LINE))

# masthead
B.append('<tr><td style="padding:30px 28px 0 28px;">'
         '<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" border="0"><tr>'
         '<td style="font:normal 23px/1.2 %s;color:%s;">Kijamii timesheet</td>'
         '<td align="right" style="font:normal 11px %s;color:%s;">%s Cairo</td>'
         '</tr></table></td></tr>' % (SERIF, INK, SANS, MUTE, esc(S["asof"])))

# the lead
B.append('<tr><td style="padding:22px 28px 0 28px;">'
  '<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" border="0" '
  'style="background:%s;border-radius:4px;"><tr><td style="padding:18px 20px;">'
  '<div style="font:bold 34px/1 %s;color:%s;">%s h</div>'
  '<div class="z" style="height:5px">&nbsp;</div>'
  '<div style="font:normal 13px/1.5 %s;color:%s;">logged in the last seven days, '
  'against <b style="color:%s">%s h</b> the week before &mdash; a fall of %d%%. '
  'Only <b style="color:%s">%d of %d</b> people logged anything at all.</div>'
  '<div class="z" style="height:9px">&nbsp;</div>'
  '<div style="font:italic 11px/1.45 %s;color:%s;">Some of that gap closes by itself: '
  'people backfill days later in the week, so the most recent days always read light.</div>'
  '</td></tr></table></td></tr>'
  % (PAPER, SERIF, INK, h(week), SANS, INK, INK, h(prior), drop,
     TORCH, S["week_people"], S["people"], SANS, MUTE))

# ---------------------------------------------------------------- Entries
B.append(section("Entries", "Fourteen days of logging, day by day",
                 "Each bar is one day&rsquo;s hours. The working week runs Sunday to Thursday."))
cells = []
for p in P:
    ph = p["h"]
    bar = max(2, int(round(58.0 * ph / pmax)))
    pad = 58 - bar
    weekend = p["dow"] in ("Fri", "Sat")
    col = NEUT if weekend else TORCH
    cells.append(
      '<td width="7.14%%" valign="bottom" style="padding:0 2px;">'
      '<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%%">'
      '<tr><td height="%d" class="z">&nbsp;</td></tr>'
      '<tr><td height="%d" style="background:%s;border-radius:3px 3px 0 0;'
      'font-size:0;line-height:0;">&nbsp;</td></tr>'
      '<tr><td align="center" style="padding-top:5px;font:normal 9px %s;color:%s;">%s</td></tr>'
      '</table></td>' % (pad, bar, col, SANS, MUTE, p["dow"][0]))
B.append('<tr><td style="padding:16px 28px 0 28px;">'
         '<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%%">'
         '<tr>%s</tr></table>'
         '<div class="z" style="height:8px">&nbsp;</div>'
         '<div style="font:normal 11px %s;color:%s;">Grey bars are Friday and Saturday. '
         'Peak day %s h &middot; %s entries in the sheet all told.</div>'
         '</td></tr>' % ("".join(cells), SANS, MUTE, h(pmax), "{:,}".format(S["entries"])))

B.append(rule())

# -------------------------------------------------- Account x person
ta = S["top_accounts"]
B.append(section("Account x person",
                 "Where the hours actually went",
                 "Eight biggest accounts of %d. The count on the right is how many "
                 "people touched it." % S["n_accounts"]))
B.append('<tr><td style="padding:16px 28px 0 28px;">%s</td></tr>'
         % hbar([(a["name"], a["h"], "%d people" % a["people"]) for a in ta],
                ta[0]["h"]))
B.append('<tr><td style="padding:12px 28px 0 28px;">'
         '<div style="font:normal 12px/1.55 %s;color:%s;">'
         '<b style="color:%s">Arla is third at %s h</b> and was invisible until this week &mdash; '
         'it had been typed by hand nine different ways and counted as nine different things. '
         '%s h in total were typed rather than picked from the list.</div></td></tr>'
         % (SANS, MUTE, INK, h([a for a in ta if a["name"] == "Arla"][0]["h"])
            if any(a["name"] == "Arla" for a in ta) else "0", h(S["typed_h"])))

B.append(rule())

# ------------------------------------------------------------ Master data
mk = S["markets"]
B.append(section("Master data", "Which market the work belongs to",
                 "Every hour in the sheet, by the market on the entry."))
mrows = [(m["m"], m["h"], "%s%%" % pc(m["pct"])) for m in mk]
B.append('<tr><td style="padding:16px 28px 0 28px;">%s</td></tr>'
         % hbar(mrows, mk[0]["h"], namew=108, greys={"Unattributed"}))
una = [m for m in mk if m["m"] == "Unattributed"]
if una:
    B.append('<tr><td style="padding:12px 28px 0 28px;">'
      '<div style="font:normal 12px/1.55 %s;color:%s;">'
      'A quarter of the agency&rsquo;s time &mdash; <b style="color:%s">%s h</b> &mdash; '
      'carries no market, so it sits outside every percentage below. It is not spread '
      'thinly either: nine people account for all of it, and for four of them it is '
      'most of what they log.</div></td></tr>'
      % (SANS, MUTE, ST["critical"], h(una[0]["h"])))

B.append(rule())

# ----------------------------------------------- Dedication vs plan
D = S["dedication"]
B.append(section("Dedication vs plan",
                 "%d of %d people are more than 15 points off their plan" % (S["ded_off"], S["ded_total"]),
                 "Share of each person&rsquo;s attributable hours that went to Egypt, against the "
                 "share the OPS list says should. Right of centre is more Egypt than planned."))
mv = max(abs(x["var"]) for x in D) or 1
drows = []
for x in D:
    v = x["var"]
    w = max(2.0, 100.0 * abs(v) / mv)
    col = TORCH if v > 0 else COOL
    # Two fixed halves with a hairline between them, so zero is a place on the
    # chart rather than something the reader has to infer from the bars.
    bar_l = ('<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
             'width="100%%"><tr><td class="z">&nbsp;</td>'
             '<td width="%.2f%%" style="background:%s;border-radius:3px;height:13px;'
             'font-size:0;line-height:0;">&nbsp;</td></tr></table>') % (w, col)
    bar_r = ('<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
             'width="100%%"><tr><td width="%.2f%%" style="background:%s;'
             'border-radius:3px;height:13px;font-size:0;line-height:0;">&nbsp;</td>'
             '<td class="z">&nbsp;</td></tr></table>') % (w, col)
    lefthalf = bar_l if v < 0 else "&nbsp;"
    righthalf = bar_r if v > 0 else "&nbsp;"
    drows.append(
      '<tr>'
      '<td width="126" style="padding:0 8px 6px 0;font:normal 12px %s;color:%s;'
      'white-space:nowrap;">%s</td>'
      '<td width="122" style="padding:0 0 6px 0;font-size:0;line-height:0;">%s</td>'
      '<td width="1" style="padding:0;background:%s;font-size:0;line-height:0;">&nbsp;</td>'
      '<td width="122" style="padding:0 0 6px 0;font-size:0;line-height:0;">%s</td>'
      '<td align="right" style="padding:0 0 6px 10px;font:normal 11px %s;'
      'color:%s;white-space:nowrap;">plan %d%% &rarr; <b style="color:%s">%d%%</b></td>'
      '</tr>' % (SANS, INK, esc(x["name"]), lefthalf, "#B9B3AC", righthalf,
                 SANS, MUTE, x["planned_eg"], INK, x["actual_eg"]))
B.append('<tr><td style="padding:16px 28px 0 28px;">'
         '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
         'width="100%%">%s</table>'
         '<div class="z" style="height:6px">&nbsp;</div>'
         '<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>'
         '<td style="font-size:0;"><span style="display:inline-block;width:9px;height:9px;'
         'background:%s;border-radius:2px;"></span></td>'
         '<td style="padding:0 14px 0 6px;font:normal 11px %s;color:%s;">More Egypt than planned</td>'
         '<td style="font-size:0;"><span style="display:inline-block;width:9px;height:9px;'
         'background:%s;border-radius:2px;"></span></td>'
         '<td style="padding:0 0 0 6px;font:normal 11px %s;color:%s;">Less Egypt than planned</td>'
         '</tr></table>'
         '<div class="z" style="height:10px">&nbsp;</div>'
         '<div style="font:italic 11px/1.45 %s;color:%s;">The plan side comes from the OPS '
         'employee list. Where someone is at the extremes, the plan on file is worth checking '
         'before the person is.</div>'
         '</td></tr>' % ("".join(drows), TORCH, SANS, MUTE, COOL, SANS, MUTE, SANS, MUTE))

B.append(rule())

# -------------------------------------------------------------- By account
B.append(section("By account", "Still no scope to compare any of it against",
                 "The scope columns sit empty and highlighted, waiting on the SAMs."))
B.append('<tr><td style="padding:14px 28px 0 28px;">'
  '<div style="font:normal 12px/1.55 %s;color:%s;">'
  'Every hour above is what was <i>spent</i>. Until scope per account per month arrives, '
  'there is no over-servicing figure to be had from any of it &mdash; the variance columns '
  'calculate themselves the moment a number is pasted in. '
  '<b style="color:%s">%d accounts</b> are waiting.</div></td></tr>'
  % (SANS, MUTE, INK, S["n_accounts"]))

B.append(rule())

# ------------------------------------------------------------- Not logging
C = S["chase"]
B.append(section("Not logging", "%d people have not logged in a week or more" % S["chase_n"],
                 "Longest silences first."))
crows = []
for c in C:
    dys = c["days"]
    sev = "critical" if dys and dys >= 21 else "serious" if dys and dys >= 14 else "warning"
    lbl = "never" if dys is None else "%d days" % dys
    crows.append(
      '<tr>'
      '<td width="16" style="padding:0 0 7px 0;font-size:0;"><span style="display:inline-block;'
      'width:9px;height:9px;background:%s;border-radius:5px;"></span></td>'
      '<td style="padding:0 0 7px 0;font:normal 12px %s;color:%s;">%s</td>'
      '<td align="right" style="padding:0 0 7px 10px;font:bold 12px %s;color:%s;'
      'white-space:nowrap;">%s</td>'
      '<td align="right" width="92" style="padding:0 0 7px 12px;font:normal 11px %s;'
      'color:%s;white-space:nowrap;">%s h on file</td>'
      '</tr>' % (ST[sev], SANS, INK, esc(c["name"]), SANS, ST[sev], lbl,
                 SANS, MUTE, h(c["h"])))
B.append('<tr><td style="padding:16px 28px 0 28px;">'
         '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
         'width="100%%">%s</table></td></tr>' % "".join(crows))

B.append(rule())

# ----------------------------------------------------------- Data quality
B.append(section("Data quality", "What is making the numbers above less than whole"))
qrows = []
for q in S["quality"]:
    if q["h"] <= 0:
        continue
    qrows.append(
      '<tr>'
      '<td width="16" valign="top" style="padding:0 0 9px 0;font-size:0;">'
      '<span style="display:inline-block;width:9px;height:9px;background:%s;'
      'border-radius:2px;"></span></td>'
      '<td valign="top" style="padding:0 0 9px 0;font:normal 12px/1.45 %s;color:%s;">%s</td>'
      '<td valign="top" align="right" style="padding:0 0 9px 10px;font:bold 12px %s;'
      'color:%s;white-space:nowrap;">%s h</td>'
      '<td valign="top" align="right" width="44" style="padding:0 0 9px 8px;'
      'font:normal 11px %s;color:%s;white-space:nowrap;">%s%%</td>'
      '</tr>' % (ST[q["sev"]], SANS, INK, esc(q["what"]), SANS, INK, h(q["h"]),
                 SANS, MUTE, pc(q["pct"])))
B.append('<tr><td style="padding:16px 28px 0 28px;">'
         '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
         'width="100%%">%s</table></td></tr>' % "".join(qrows))

# button + footer
B.append('<tr><td style="padding:28px 28px 0 28px;">'
  '<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>'
  '<td style="background:%s;border-radius:4px;">'
  '<a href="%s" style="display:inline-block;padding:12px 22px;font:bold 13px %s;'
  'color:#FFFFFF;text-decoration:none;">Open the mastersheet &rarr;</a>'
  '</td></tr></table></td></tr>' % (INK, SHEET, SANS))
B.append('<tr><td style="padding:16px 28px 30px 28px;">'
  '<div style="font:normal 11px/1.5 %s;color:%s;">'
  'Eight tabs: Read me &middot; Entries &middot; Account x person &middot; Master data &middot; '
  'Dedication vs plan &middot; By account &middot; Not logging &middot; Data quality. '
  'Figures read live from the timesheet database at %s.</div></td></tr>'
  % (SANS, MUTE, esc(S["asof"])))

B.append("</table></td></tr></table>")

open("daily.html", "w", encoding="utf-8").write(
    '<!doctype html><html><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width">' + STYLE +
    '</head><body>' + "".join(B) + '</body></html>')
print("daily.html written, %d bytes" % len("".join(B)))
print("lead: %s h this week vs %s prior, -%d%%, %d/%d people"
      % (h(week), h(prior), drop, S["week_people"], S["people"]))
