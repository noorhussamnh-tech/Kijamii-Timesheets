# The daily mail

Replaces the one-line-and-a-link mail with the mastersheet's own story, told
in the order of its tabs: **Entries**, **Account x person**, **Master data**,
**Dedication vs plan**, **By account**, **Not logging**, **Data quality**. The
section labels are the tab names deliberately -- whatever the mail raises, the
reader knows which tab to open.

    python3 stats.py     # the figures, from data.json + entries_live.json
    python3 email.py     # daily.html
    node shot.js         # daily.png -- look at it before sending

## Charts without JavaScript

Email has no JS, no hover, and most clients strip SVG. Every chart here is
table cells with a background colour, which is the one technique that renders
the same in Gmail, Outlook and on a phone. Bar widths are percentages so they
reflow at phone width; the 14-day strip is fixed-height cells.

The colour rules still apply:

- **Magnitude is one hue.** A single series needs no legend; the row label
  carries identity and the value is written out, so colour is never the only
  thing saying how big something is.
- **"Unattributed" is grey, not torch.** The absence of a market is not a
  market, and giving it a market's colour implies it is one.
- **Variance is a validated diverging pair**, `#CC4221` against `#1D7FA3`,
  passing the lightness band, chroma floor, CVD separation and contrast checks
  (`dataviz/scripts/validate_palette.js`). The first cool candidate, `#2B6E8F`,
  failed the chroma floor and read grey; it was replaced, not argued with.
  A hairline sits between the two halves, so zero is a place on the chart
  rather than something the reader infers.
- **Status colours carry a label and a dot**, never colour alone.

## Figures that could accuse someone wrongly

The Dedication tab compares against the OPS employee list, and some of those
plans look wrong rather than the people do -- one person is planned 0% Egypt
and logs 100%. The mail says so in as many words. A chart that makes a person
look negligent when the plan on file is stale does real damage.

Likewise the lead figure notes that recent days always read light, because
people backfill. Without that line, "down 62%" reads as a collapse in work
rather than a lag in logging.

## Sending

`stats.py` reads the same payload the mastersheet is built from, so the mail
and the sheet can never disagree.

One wrinkle: the Gmail tool takes the body as a parameter, and the full inline
HTML is ~34 KB. The 6 Dec sample therefore went as the rendered PNG inline,
with the headline figures, every section's numbers and the link repeated as
live text above it, so it still reads with images blocked. For the version
that goes to the GM, send the HTML body itself -- corporate clients block
images by default, and an image-only mail would arrive blank.

## v2 — the weekly report

`email2.py` builds `weekly.html`; `slice.js` renders it at 3x and cuts one image
per section; `full.js` renders the whole thing for review.

### Clickable charts

Each section is wrapped in an element with an `id`, so the renderer can slice it
out and the mail can wrap that slice in a link to its own tab of the sheet
(`...#gid=<sheetId>`). Clicking the accounts chart opens **Account x person**;
clicking the market chart opens **Master data**. That is as interactive as email
gets: there is no JavaScript and no hover, so the chart's job is to make the
reader want the tab, and then take them to it in one click.

The slicing also keeps the mail's own HTML small enough to send without
retyping 34 KB of markup, which is how the body gets corrupted.

### Colour

Validated with `dataviz/scripts/validate_palette.js`, not judged by eye:

- **Magnitude is one hue.** The first draft ramped the account bars light-to-dark
  down the ranking. That is wrong twice over: it encodes size in both length and
  lightness, and it repaints every bar when the order changes. Colour follows the
  account, never its rank.
- **Markets are a three-colour categorical set**, `#CC4221` torch, `#1D7FA3`
  teal, `#B07C2A` ochre, passing the lightness band, chroma floor, CVD separation
  and contrast. Earlier candidates `#8A7B2F` and `#6F7B3F` failed the chroma
  floor and read grey.
- **Unattributed is stone**, because the absence of a market is not a market.
- **Variance** uses torch against teal either side of a hairline zero.

### Brand

Typography follows the Brand Guide's primary face, Futura Now, with a geometric
fallback stack for mail clients that lack it. The guide's colour pages are
images rather than text, so the exact swatch values could not be read out of the
PDF; the palette here is the one already in use across this project's Kijamii
work. **Confirm the hex values against page "2. Brand Assets / c. Colours"
before this goes to anyone outside.**
