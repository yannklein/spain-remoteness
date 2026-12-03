"""Greece: price to buy per community from the official objective values ("αντικειμενικές αξίες").

Greece publishes no open sale or rent figures per area. The objective values are the state's tax values:
every zone of every settlement has a price per m² ("τιμή ζώνης"), used for property taxes. Source: the
decision 57732 ΕΞ 2021 (ΦΕΚ Β' 2375/2021, in force since 1 January 2022), Annex A, one row per zone:
code, region, regional unit, municipality, municipal unit, community, settlement, zone, zone type,
entry type, zone value. Only one zone changed since (Rafina, January 2026).

A community gets the median value of its zones. They are tax values set in 2021: market prices are
higher, much higher in Athens and on the popular islands, so the map ranks places rather than prices.
One value for any home (houses = flats). No rent.

Needs pdftotext (poppler) to read the 4,614-page PDF.
"""

import re
import statistics
import subprocess
import unicodedata
import urllib.parse
from collections import Counter, defaultdict

DECISION_URL = urllib.parse.quote("https://minfin.gov.gr/wp-content/uploads/2024/01/"
                                  "7-6-2021-57732.-2021-ΥΠΟΥΡΓΙΚΗ-ΑΠΟΦΑΣΗ-Α.Π.Α.Α.pdf.pdf", safe=":/")
SOURCE = "Objective values, decision 57732 ΕΞ 2021 (ΦΕΚ Β' 2375/2021)"

# A row ends with: zone letter(s), zone type, entry type, zone value (thousands with a dot)
ROW = re.compile(r"^\s*(\d+)\s+(.+?)\s+(\S{1,4})\s+(ΚΥΚΛΙΚΗ|ΓΡΑΜΜΙΚΗ)\s+(ΠΡΟΥΠΑΡΧΟΥΣΑ|ΝΕΑ ΕΝΤΑΞΗ|ΕΠΕΚΤΑΣΗ)"
                 r"\s+([\d.]+)\s*$")


def parse_zones(text):
    """Zone rows of Annex A (pdftotext -layout). names = [regional unit, municipality, municipal unit,
    community, settlement] when the columns came out apart, else None (two names only one space apart:
    match on head, the whole text before the zone letter)."""
    out = []
    for line in text.split("\n"):
        m = ROW.match(line)
        if not m:
            continue
        head = m.group(2)
        parts = re.split(r"\s{2,}", head)
        out.append({"code": int(m.group(1)), "head": head, "names": parts[-5:] if len(parts) >= 6 else None,
                    "value": float(m.group(6).replace(".", ""))})
    return out


def norm(name):
    """Upper case, no accents, no "Δημοτική/Τοπική/Ψευδοδημοτική Κοινότητα", no brackets, single spaces."""
    s = "".join(c for c in unicodedata.normalize("NFD", name.upper()) if unicodedata.category(c) != "Mn")
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"^\s*(ΤΟΠΙΚΗ |ΔΗΜΟΤΙΚΗ |ΨΕΥΔΟΔΗΜΟΤΙΚΗ )?ΚΟΙΝΟΤΗΤΑ ", "", s)
    return re.sub(r"[^Α-ΩA-Z0-9]+", " ", s).strip()


def _alternatives(name):
    """The name and the name in brackets: "ΛΑΡΙΣΣΟΥ (ΛΑΡΙΣΟΥ)"."""
    out = [norm(name)]
    out += [norm(b) for b in re.findall(r"\((.*?)\)", name)]
    return [a for a in out if a]


def match(zones, communities):
    """{community code: [zone values]}, plus the rows not matched.

    communities: [{"code", "community"}]; code[:2] is the regional unit, code[:4] the municipality.
    Regional units and municipalities are named differently in the decision: their codes come from the
    communities matched by a unique name. A row whose community is not one of ours (cities: districts
    instead of communities) goes to the community named like its municipal unit or municipality."""
    by_name = defaultdict(list)
    for c in communities:
        by_name[norm(c["community"])].append(c["code"])
    # regional unit codes by votes of unambiguous names: an old prefecture (Athens, Piraeus) spans several of
    # today's regional units, so every code with a real share of the votes counts
    ru_vote, muni_vote = defaultdict(Counter), defaultdict(Counter)
    for z in zones:
        if z["names"]:
            got = by_name.get(norm(z["names"][3]), [])
            if len(got) == 1:
                ru_vote[z["names"][0]][got[0][:2]] += 1
    ru_codes = {ru: {c for c, n in v.items() if n >= 0.05 * sum(v.values())} for ru, v in ru_vote.items()}
    for z in zones:
        if z["names"]:
            got = [c for c in by_name.get(norm(z["names"][3]), []) if c[:2] in ru_codes.get(z["names"][0], ())]
            if len(got) == 1:
                muni_vote[(z["names"][0], z["names"][1])][got[0][:4]] += 1
    muni_code = {k: v.most_common(1)[0][0] for k, v in muni_vote.items()}

    in_ru = defaultdict(list)
    for c in communities:
        in_ru[c["code"][:2]].append((norm(c["community"]), c["code"]))

    out, missed = defaultdict(list), []
    for z in zones:
        code = None
        if z["names"]:
            ru_name, muni_name, de, comm, settl = z["names"]
            rus, muni = ru_codes.get(ru_name, set()), muni_code.get((ru_name, muni_name))
            for name in (comm, de, muni_name):
                got = [c for a in _alternatives(name) for c in by_name.get(a, []) if c[:2] in rus]
                if len(set(got)) > 1:
                    got = [c for c in got if c[:4] == muni] or got
                if len(set(got)) == 1:
                    code = got[0]
                    break
        else:
            # names run together: the regional unit is the first column that is one; the community is the
            # one whose name ends last in the text (just before the settlement, which usually shares its
            # name), preferring the municipality named in the next column
            parts = re.split(r"\s{2,}", z["head"])
            hit = next(((i, ru) for i, x in enumerate(parts) for ru in ru_codes if x == ru or x.startswith(ru + " ")),
                       None)
            if hit is not None:
                i, ru_name = hit
                rus = ru_codes[ru_name]
                rest = parts[i][len(ru_name):].strip() or (parts[i + 1] if i + 1 < len(parts) else "")
                muni = next((m for (r, name), m in muni_code.items() if r == ru_name and rest.startswith(name)), None)
                head = " " + norm(z["head"]) + " "
                found = []
                for ru in rus:
                    for name, c in in_ru[ru]:
                        k = head.rfind(" " + name + " ")
                        if k >= 0:
                            found.append((c[:4] == muni, k + len(name), len(name), c))
                if found:
                    code = max(found)[3]
        if code:
            out[code].append(z["value"])
        else:
            missed.append(z)
    return out, missed


def community_values(matched):
    """{code: (median zone value, number of zones)}"""
    return {c: (statistics.median(v), len(v)) for c, v in matched.items()}


def pdf_text(pdf_path):
    return subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"], check=True, capture_output=True,
                          text=True).stdout
