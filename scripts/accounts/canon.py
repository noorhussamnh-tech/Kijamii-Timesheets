#!/usr/bin/env python3
"""
Fold the free-text "Other" account names into canonical accounts.

    python3 canon.py --init typed-names.tsv        # build accounts.json from scratch
    python3 canon.py typed-names.tsv               # what is new or unresolved today

People typing an account name by hand produce one account under many spellings:
Arla arrived eleven ways and Suez Canal Bank seven. Reporting on the raw strings
splits a 520-hour account into eleven slivers, none of which looks important.

So each typed string is matched to a canonical account. The map is additive and
reversible -- nothing anyone typed is overwritten, and the raw string stays on
the entry. Re-running after a correction re-folds history as well as new work,
which is the point: new pitch names arrive every month and should land without
anybody doing anything.

What it will NOT do is guess when guessing is dangerous. Two names that are
merely similar ("Noodles" against "Yoodles") are flagged for a human rather than
quietly merged, because an unmerged account is a visible gap and a wrongly
merged one is an invisible lie.
"""
import json, os, re, sys, unicodedata
from difflib import SequenceMatcher

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = os.path.join(HERE, "accounts.json")

# Merge without asking at or above this similarity; flag for review above FLAG.
MERGE, FLAG = 0.88, 0.78

# Acronyms and local shorthand no string comparison can connect. Seeded by hand,
# extended whenever a daily run turns one up.
ALIASES = {
    "scb": "suez canal bank", "scbank": "suez canal bank",
    "bank suez": "suez canal bank",
    "elarbia": "al arabia",
    "at": "american tourister",
    "myf kijami": "myf",
}

# Words that carry no identity. "Arla Pitch" and "Arla" are the same client, and
# a pitch that converts should not rename itself in the history.
NOISE = {"pitch", "foods", "food", "foos", "post", "wellness", "group", "the"}

# Time that is real work but belongs to no client. It needs its own bucket, not
# an account: billing a flight to Arla would be worse than not knowing.
INTERNAL = re.compile(
    r"\b(all hands|team meetings?|internal|studio weekly|induction|interviews?|"
    r"handover|introduction|networking|flight|visit|meeting with|"
    r"\w+/\w+ meeting|and myself meeting)\b|^(meetings?|sports)$|"
    r"^(mahira|omar|marina)/", re.I)

SPLIT = re.compile(r"\s*(?:/|\+|&|\band\b)\s*")


def norm(s):
    """Lowercase, unaccent, drop punctuation and noise words, collapse spaces."""
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    kept = [w for w in s.split() if w not in NOISE]
    return " ".join(kept or s.split())


def alias(n):
    """Resolve shorthand, including when it leads a longer string."""
    if n in ALIASES:
        return ALIASES[n]
    first = n.split()[0] if n else ""
    # Three characters before trusting a prefix: "at" would swallow too much.
    if len(first) >= 3 and first in ALIASES:
        return ALIASES[first]
    return n


def ratio(a, b):
    return SequenceMatcher(None, a, b).ratio()


def same(a, b):
    """Confident that two normalised names are one account."""
    if a == b:
        return True
    # A prefix that long is a spelling, not a coincidence: Arla / Arla Foods.
    if (a.startswith(b) or b.startswith(a)) and min(len(a), len(b)) >= 4:
        return True
    # Shared stem with both names about as long: Himalia / Himalaya.
    p = os.path.commonprefix([a, b])
    if len(p) >= 5 and max(len(a), len(b)) <= len(p) + 3:
        return True
    # One name's words contained in the other's: Bank Suez / Suez Canal Bank.
    ta, tb = set(a.split()), set(b.split())
    if len(ta & tb) >= 2 and (ta <= tb or tb <= ta):
        return True
    return ratio(a, b) >= MERGE


def tidy(label):
    """Presentable canonical name: ARLA and arla both become Arla."""
    small = {"and", "of", "for"}
    out = []
    for w in str(label).split():
        if w.isupper() and len(w) > 1:        # ADNOC, SCB, AUD stay as typed
            out.append(w)
        elif w.lower() in small and out:
            out.append(w.lower())
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out)


def read(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            parts = line.rstrip("\n").split("\t")
            name = parts[0]
            hours = float(parts[1]) if len(parts) > 1 and parts[1] else 0.0
            people = int(parts[2]) if len(parts) > 2 and parts[2] else 0
            rows.append({"typed": name, "hours": hours, "people": people})
    return rows


def cluster(rows):
    """Union-find over the typed names, plus the pairs a human should settle."""
    keys, flagged, shared = [], [], []

    for r in rows:
        n = norm(r["typed"])
        r["norm"] = n
        # Internal time first: "Mahira and Myself meeting" is a meeting, not two
        # accounts sharing a row.
        r["internal"] = bool(INTERNAL.search(r["typed"]))
        # Split on the raw string -- normalising has already eaten the slash in
        # "Arla/Puck", so testing the normalised form finds nothing.
        parts = [norm(x) for x in SPLIT.split(r["typed"])]
        parts = [x for x in parts if x]
        r["shared"] = (not r["internal"] and len(parts) > 1
                       and all(len(x) >= 2 for x in parts))
        r["key"] = alias(n)
        if not r["internal"] and not r["shared"]:
            keys.append(r["key"])

    uniq = sorted(set(keys))
    parent = {k: k for k in uniq}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for i, a in enumerate(uniq):
        for b in uniq[i + 1:]:
            if same(a, b):
                union(a, b)
            elif ratio(a, b) >= FLAG:
                flagged.append((a, b, round(ratio(a, b), 3)))

    groups = {}
    for r in rows:
        if r["internal"]:
            groups.setdefault("@internal", []).append(r)
        elif r["shared"]:
            shared.append(r)
        else:
            groups.setdefault(find(r["key"]), []).append(r)

    return groups, flagged, shared


def build(rows):
    groups, flagged, shared = cluster(rows)
    accounts, internal = {}, []

    for key, members in groups.items():
        if key == "@internal":
            internal = sorted(members, key=lambda m: -m["hours"])
            continue
        lead = max(members, key=lambda m: (m["hours"], len(m["typed"])))
        # "SCB" wins on hours but "Suez Canal Bank" is what a reader needs.
        label = key if key in set(ALIASES.values()) else lead["typed"]
        accounts[key] = {
            "name": tidy(label),
            "market": None,                   # Noor fills this in
            "kind": "account",
            "hours": round(sum(m["hours"] for m in members), 2),
            "variants": sorted({m["typed"] for m in members}),
        }

    return {
        "accounts": dict(sorted(accounts.items(), key=lambda kv: -kv[1]["hours"])),
        "internal": {
            "name": "Internal / non-client",
            "hours": round(sum(m["hours"] for m in internal), 2),
            "variants": sorted({m["typed"] for m in internal}),
        },
        "shared_rows": [
            {"typed": s["typed"], "hours": s["hours"]}
            for s in sorted(shared, key=lambda s: -s["hours"])
        ],
        "review": [{"a": a, "b": b, "similarity": r} for a, b, r in flagged],
    }


def match(typed, data):
    """Which canonical account a typed string belongs to, or None."""
    n = alias(norm(typed))
    for key, acct in data["accounts"].items():
        if n == key or typed in acct["variants"]:
            return key
        if same(n, key):
            return key
    return None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    init = "--init" in sys.argv
    src = args[0] if args else os.path.join(HERE, "typed-names.tsv")
    rows = read(src)

    if init:
        data = build(rows)
        with open(MAP, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        acc = data["accounts"]
        folded = sum(len(a["variants"]) for a in acc.values())
        print("%d typed names -> %d accounts (%d spellings folded)"
              % (len(rows), len(acc), folded))
        print("internal / non-client: %s hours across %d labels"
              % (data["internal"]["hours"], len(data["internal"]["variants"])))
        print("rows naming two accounts: %d" % len(data["shared_rows"]))
        print("pairs needing a human: %d\n" % len(data["review"]))
        print("%-26s %9s  %s" % ("ACCOUNT", "HOURS", "SPELLINGS"))
        for key, a in acc.items():
            print("%-26s %9.2f  %d" % (a["name"][:26], a["hours"], len(a["variants"])))
        return

    with open(MAP, encoding="utf-8") as fh:
        data = json.load(fh)
    new = [r for r in rows if not INTERNAL.search(r["typed"]) and not match(r["typed"], data)]
    for r in sorted(new, key=lambda r: -r["hours"]):
        print("NEW\t%s\t%.2f\t%d" % (r["typed"], r["hours"], r["people"]))
    if not new:
        print("nothing new")


if __name__ == "__main__":
    main()
