# Account names behind "Other"

When somebody picks **Other (please fill in)** they type the account name by hand,
and the same account arrives under many spellings. Arla came in nine ways, Suez
Canal Bank seven. Reported raw, a 516-hour account shows up as nine slivers and
reads as nothing.

`canon.py` folds the typed strings into canonical accounts.

    python3 canon.py --init typed-names.tsv   # rebuild the map from scratch
    python3 canon.py today.tsv                # what is new or unresolved

`accounts.json` is the map: one entry per account, its spellings, and the market
Noor assigns. Nothing anybody typed is overwritten — the raw string stays on the
entry, so a correction re-folds history as well as new work, and a bad merge can
be undone by editing one line.

## What it decides on its own, and what it refuses to

Spelling, case, and noise words it handles: `ARLA`, `arla`, `Arla Foods`,
`Arla Pitch` are one account. Acronyms it cannot infer, so `SCB` → Suez Canal
Bank is seeded by hand in `ALIASES` and grows as the daily run turns new ones up.

It deliberately does **not** merge on resemblance alone. `Noodles` against
`Yoodles` is 86% alike and may be a typo or may be a different client; it goes on
the review list instead. An account left unmerged is a visible gap, and a wrongly
merged one is an invisible lie.

Three other things it separates rather than guesses at:

- **Internal / non-client** — all-hands, inductions, interviews, a flight to UAE.
  Real work that belongs to no account, and must not be billed to one.
- **Rows naming two accounts** — `Arla/Puck`, `AT & AAST`. These cannot be
  assigned to either, so they are listed for a human to split.
- **New names** — every month brings new pitches. An unrecognised name matches an
  existing account if it plainly belongs to one, and otherwise appears on the
  daily list for Noor to place.
