#!/usr/bin/env python3
"""Resolve a free-text person name to somebody on the roster.

The Manager column is typed by People & Culture, the Person column comes from
the timesheet, and the two disagree about almost everybody. One human reads as
several: Menna Essam manages under both "MennaT-Allah Ahmed Essam El-Din
Elsayed Elmahllawy" and "Mennatallah Ahmed Essamaldin Alsayed Elmahalawy",
Shahira under two spellings differing only in capital letters, and Ramy Kamel
appears as "Ramy Kamel Mohamed Taher Omar" next to his own timesheet rows,
which say "Ramy Kamel Omar". Forty-nine manager strings stand for far fewer
people, so a reader counting teams counts wrong.

The hard part is that these are transliterations from Arabic, where one name
has many defensible spellings: Abd Elwahab and Abdelwahab, Hussein and Hussien,
Mohamed and Mohammed. Ordinary string distance treats those as different people
and treats two genuinely different people who share a first name as the same.

So this normalises the transliteration first and only then compares, and it
refuses to guess: a match has to be clearly better than the runner-up, and the
first name has to agree. Anything short of that is returned unresolved for a
human to settle, because an unmerged name is a visible oddity and a wrongly
merged one is an invisible lie about who manages whom.
"""
import re
import unicodedata
from difflib import SequenceMatcher

# Accept at or above this, and only when it beats the runner-up by GAP.
ACCEPT, GAP, FIRST = 0.86, 0.03, 0.80
# A token counts as the same word at or above this. Arabic transliterations
# swap ei and ie freely -- Hussein and Hussien, Husein and Husien -- which
# costs about .83, so the bar sits just under that.
TOKEN = 0.80

# Particles that attach or detach freely: "Abd El Wahab", "Abdel Wahab",
# "Abdelwahab" are one name.
PARTICLE = re.compile(r"\b(?:abd|abdel|abdul|abed)\s*(?:el|al)?\s*", re.I)
ARTICLE = re.compile(r"\b(?:el|al)\s+", re.I)


def norm(s):
    """One spelling for one name, as far as transliteration allows."""
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[^a-z\s]+", " ", s)
    s = PARTICLE.sub("abd", s)
    s = ARTICLE.sub("el", s)
    # Doubled letters carry no information here: Mohammed and Mohamed are one
    # name, and so are Elsayed and Elsayyed.
    s = re.sub(r"(.)\1+", r"\1", s)
    return " ".join(s.split())


def ratio(a, b):
    return SequenceMatcher(None, a, b).ratio()


def score(a, b):
    """How alike two normalised names are, by tokens and as whole strings.

    Tokens matter because the middle of an Arabic full name is often dropped:
    "Marina Youssef" against "Marina Youssef Youhana Melika" shares every token
    it has, while the strings themselves are only two-thirds alike.
    """
    ta, tb = a.split(), b.split()
    if not ta or not tb:
        return 0.0
    hit = 0.0
    spare = list(tb)
    for t in ta:
        best, which = 0.0, None
        for u in spare:
            r = ratio(t, u)
            if r > best:
                best, which = r, u
        if best >= TOKEN:
            hit += best
            spare.remove(which)
    covered = hit / len(ta)                      # how much of the shorter name lands
    return max(covered * 0.75 + ratio(a, b) * 0.25, ratio(a, b))


# Settled by hand, because no comparison of the strings should join them.
# Each is a person whose typed name carries parts their record does not.
ALIASES = {
    # The CEO signs off as Bahy Aboelezz; People & Culture hold two more of
    # his names, which drags the match below anything safe to automate.
    "bahy aly elsayed aboelez": "bahy@kijamii.com",
    # Since every timesheet name became the legal name, these two managers are
    # typed far shorter than the record they mean -- "Emad Mutter" against
    # "Emad El-din Mohamed Mutter Abdel Khalek Mutter" shares two tokens of
    # seven, well under anything that should match on its own.
    # Keys here are the normalised spelling, which squeezes doubled letters:
    # "Emad Mutter" normalises to "emad muter", "Menna Essam" to "mena esam".
    "emad muter": "emad.mutter@kijamii.com",
    "mena esam": "menna.essam@kijamii.com",
}


def resolve(typed, people):
    """Best match for `typed` among `people` ({name: key}), or None.

    `people` maps every spelling worth matching -- display name and the legal
    name from the directory -- to the key they both mean.
    """
    n = norm(typed)
    if not n:
        return None
    if n in ALIASES:
        return ALIASES[n]
    ranked = []
    for name, key in people.items():
        ranked.append((score(n, norm(name)), name, key))
    ranked.sort(key=lambda r: -r[0])
    if not ranked:
        return None
    best = ranked[0]
    if best[0] < ACCEPT:
        return None
    # The runner-up has to be a different person, not another spelling of the
    # same one, or two colleagues who share a first name decide it between them.
    rival = next((r for r in ranked[1:] if r[2] != best[2]), None)
    if rival and best[0] - rival[0] < GAP:
        return None
    if not first_agrees(n.split()[0], norm(best[1]).split()[0]):
        return None
    return best[2]


def first_agrees(a, b):
    """Whether two first names are the same first name.

    A shortened one counts: "MennaT-Allah" loses its hyphen and arrives as
    "menat", which is how Mennatallah is written when somebody is in a hurry.
    Letting a prefix through is safe here only because the caller has already
    required the match to beat every other person by a clear margin -- Sara
    prefixes Sarah, and the two of them cancel each other out there rather than
    here.
    """
    if ratio(a, b) >= FIRST:
        return True
    lo, hi = sorted((a, b), key=len)
    return len(lo) >= 4 and hi.startswith(lo)
