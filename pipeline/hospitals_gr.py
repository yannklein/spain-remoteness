"""Greece: hospitals with tiers, from the Greek Wikipedia list of hospitals.

Greece publishes no open hospital register with coordinates (geodata.gov.gr unresponsive, Dec 2026), so the
list is the Greek Wikipedia's "Κατάλογος νοσοκομείων της Ελλάδας" (CC BY-SA), by region. Each hospital is
placed at its article's coordinates, else where Nominatim (OpenStreetMap) finds a hospital of that name in
its town, else at the town's coordinates ("commune": times to it may be slightly short).

Tiers (nested)
  1 Major:  university hospitals and the big tertiary referral centres of Athens and Thessaloniki
  2 Public: ESY general hospitals, including the island "general hospital - health centres"; children's,
            maternity, psychiatric, cancer, chest, eye, skin, rehabilitation and military hospitals left out
            (no general emergency department open to all)
  3 Any:    also private general clinics

Usage: python pipeline/place_hospitals.py --country gr   (writes data/gr/hospitals.json)
"""

import hashlib
import json
import re
import time
import urllib.parse

from common import dump_json, http, load_json, paths

LIST_PAGE = "Κατάλογος νοσοκομείων της Ελλάδας"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
UA = {"User-Agent": "remoteness-map-pipeline/1.0 (open data)"}

# Tier 1 without "Πανεπιστημιακό" in the name: the main tertiary referral hospitals (university clinics inside)
MAJOR = ("Ευαγγελισμός", "Αττικό", "Λαϊκό", "Ιπποκράτει", "Παπαγεωργίου", "Γεννηματάς")
# Specialised, or not open to all for emergencies
NOT_GENERAL = re.compile(r"Παίδων|Παιδιατρ|Μαιευτ|Ψυχιατρ|Αντικαρκινικ|Θώρακος|Οφθαλμ|Αφροδισ|Συγγρός|Αποκατάστασ|"
                         r"Ημερήσιας|Κέντρο Υγείας Πατησίων|Καρδιοχειρουργ|Αιγινήτειο|Αρεταίειο|Μεταξά|Άγιος Σάββας|"
                         r"Στρατιωτικ|Ναυτικό|Αεροπορίας|Κινητό Χειρουργικό|Ν\.Ι\.Μ\.Τ\.Σ|Νοσηλευτικό Ίδρυμα|"
                         r"Ευγενίδειο|Λοιμωδ|υπό ανέγερση|Αλεξάνδρα|Έλενα Βενιζέλου")
# Missing from the list (Dec 2026): (name, town article)
EXTRA = [("Γενικό Νοσοκομείο Μολάων", "Μολάοι")]
# Towns whose article has no coordinates, or whose article is the whole island
TOWN_POINTS = {"Λακκί Λέρου": (37.1300, 26.8500),
               "Ρόδος": (36.4341, 28.2176), "Κως": (36.8932, 27.2877)}   # the island articles: use the towns


def _link(cell):
    """(target, text) of the first wiki link in a cell, or (None, plain text)."""
    m = re.search(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]*))?\]\]", cell)
    if not m:
        return None, cell.strip()
    return m.group(1).strip(), (m.group(2) or m.group(1)).strip()


def parse_list(wikitext):
    """Rows of the list's tables: {"section", "title" (article or None), "name", "town" (article), "private"}.
    Former hospitals are skipped."""
    out, section, cells = [], "", []

    def flush():
        if len(cells) >= 2 and not section.lower().startswith("πρώην"):
            title, text = _link(cells[0])
            rest = re.sub(r"\[\[[^\]]*\]\]", "", cells[0])
            name = text if title else re.sub(r"\s*\(.*?\)\s*", " ", cells[0]).strip()
            name = re.sub(r"\s*\((?:ιδιωτικό|υπό ανέγερση)\)", "", name).strip()
            unit = re.search(r"Νοσηλευτική μονάδα (\S+)", rest, re.I) if title else None
            if unit:   # units of one regional hospital share its article: keep them apart
                name += f" - Νοσηλευτική Μονάδα {unit.group(1)}"
            town, _ = _link(cells[1])
            out.append({"section": section, "title": title, "name": name, "town": town or cells[1].strip(),
                        "private": "ιδιωτικ" in (section + rest + text).lower(),
                        "building": "υπό ανέγερση" in rest})

    for line in wikitext.split("\n"):
        if line.startswith("=="):
            section = line.strip("= \t")
            continue
        if line.startswith("|-") or line.startswith("|}"):
            flush()
            cells = []
        elif line.startswith("|") and not line.startswith("{|"):
            cells.append(line[1:].strip())
    return [r for r in out if not r["building"]]


def tier_of(row):
    """1 major, 2 public, 3 private general clinic, None when specialised or closed to general emergencies."""
    name = row["name"] + " " + (row["title"] or "")
    if NOT_GENERAL.search(name):
        return None
    if row["private"]:
        return 3 if re.search(r"Γενική|Κλινική|Hospital|Θεραπευτήριο|Νοσοκομείο", name) else None
    if "Πανεπιστημιακό" in name or any(k in name for k in MAJOR):
        return 1
    return 2 if "Νοσοκομείο" in name else None


def code_of(name):
    return "GR" + hashlib.md5(name.encode()).hexdigest()[:8]


QUOTED = re.compile(r'[«"“](.+?)[»"”]')


def query_variants(name):
    """Nominatim queries for a hospital: the name without quote marks, without its quoted part, the quoted part
    alone, and for a unit of a regional hospital ("... - Νοσηλευτική Μονάδα Καλαμάτας") the unit's town."""
    out = [re.sub(r"\s+", " ", QUOTED.sub(r"\1", name)).strip()]
    m = QUOTED.search(name)
    if m:
        out += [re.sub(r"\s+", " ", QUOTED.sub("", name)).strip(), f"{m.group(1)} νοσοκομείο"]
    unit = re.search(r"Νοσηλευτική Μονάδα (\S+)", name, re.I)
    if unit:
        out.append(f"Νοσοκομείο {unit.group(1)}")
    return list(dict.fromkeys(out))


def _words(text):
    """Accent-free lowercase 6-letter stems of a name's words (genitive and nominative mostly share them)."""
    import unicodedata
    plain = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")
    return {w[:6] for w in re.findall(r"\w{4,}", plain)}


GENERIC = _words("Γενικό Γενική Νοσοκομείο Νοσοκομείου Κρατικό Νοσηλευτική Μονάδα Κέντρο Υγείας "
                 "Κλινική Αθηνών Αθήνα Θεσσαλονίκης Άγιος Αγία Άγιοι Δημοτικό")


def name_matches(name, osm_name, strict=False):
    """True when the OSM name shares a distinctive word (not "general", "hospital", the city...) with ours.
    strict (a town with several listed hospitals): only the quoted proper name counts, not the town's."""
    m = QUOTED.search(name)
    own = _words(m.group(1)) if strict and m else _words(name)
    if strict and not m:
        own = own - _words(name.split()[-1])   # "Γενικό Νοσοκομείο Χανίων": the town word alone is not enough
    return bool((own - GENERIC) & _words(osm_name))


STOP_KINDS = ("bus_stop", "platform", "stop_position", "station")


def nominatim_hospital(name, near, cache, strict=False):
    """(lat, lng) of an OSM hospital found by name within 25 km of `near` (the town), or None. cache: {query: results}."""
    from common import haversine_km
    for v in query_variants(name):
        if v not in cache:
            time.sleep(1.1)  # Nominatim usage policy: max 1 request per second
            q = {"q": v, "format": "json", "limit": 5, "countrycodes": "gr"}
            cache[v] = [[r.get("type"), float(r["lat"]), float(r["lon"]), r.get("name") or r["display_name"]]
                        for r in json.loads(http(NOMINATIM + "?" + urllib.parse.urlencode(q), headers=UA, timeout=60))]
        for kind, lat, lng, osm_name in cache[v]:
            if (kind in ("hospital", "clinic") + STOP_KINDS and name_matches(name, osm_name, strict)
                    and (near is None or haversine_km(lat, lng, *near) <= 25)):
                return lat, lng
    return None


def place(rows, coords, locate, places, geocache):
    """Hospital dicts in compute_hospitals' format; coords = {article title: (lat, lng)}."""
    by = {m["code"]: m for m in places}
    from collections import Counter
    towns = Counter(r["town"] for r in rows if tier_of(r))
    out = []
    for r in rows:
        t = tier_of(r)
        if not t:
            continue
        got, source = coords.get(r["title"]) if r["title"] else None, "wikipedia"
        if not got:
            strict = towns[r["town"]] > 1
            got, source = nominatim_hospital(r["name"], coords.get(r["town"]), geocache, strict), "osm"
        if not got:
            got, source = coords.get(r["town"]), "commune"
        if not got:
            print(f"  not placed: {r['name']} ({r['town']})")
            continue
        lat, lng = got
        muni = locate(lng, lat)
        if not muni:   # on the coast, just outside the simplified outline
            muni = min(by, key=lambda c: (by[c]["lat"] - lat) ** 2 + (by[c]["lng"] - lng) ** 2)
        if any(h["codcnh"] == code_of(r["name"]) for h in out):   # ids key the caches and the overrides
            raise ValueError(f"two hospitals share one id: {r['name']}")
        out.append({"codcnh": code_of(r["name"]), "name": r["name"], "muni": muni, "beds": None,
                    "public": not r["private"], "cath_lab": False, "tier": t, "lat": round(lat, 6),
                    "lng": round(lng, 6), "point_source": source, "osm_id": None, "stop_name": None})
    return out


def apply_overrides(hospitals, overrides):
    """Exact positions recorded by nudge_hospitals.py (data/gr/hospital_overrides.json) win over placement."""
    for h in hospitals:
        o = overrides.get(h["codcnh"], {})
        if "lat" in o:
            h["lat"], h["lng"], h["point_source"] = o["lat"], o["lng"], o.get("source", "override")
    return hospitals


def main_gr():
    from compute_setting import wiki_coordinates, wiki_get
    from geo import MuniIndex, load_municipalities
    p = paths("gr")
    cache = p.hospitals_cache / "wikipedia_list.json"
    if not cache.exists():
        url = "https://el.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
            {"action": "parse", "page": LIST_PAGE, "prop": "wikitext", "format": "json"})
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(wiki_get(url)["parse"]["wikitext"]["*"])
    rows = parse_list(cache.read_text())
    rows += [{"section": "extra", "title": None, "name": n, "town": t, "private": False, "building": False}
             for n, t in EXTRA]
    titles = sorted({r["title"] for r in rows if r["title"]} | {r["town"] for r in rows})
    cfile = p.hospitals_cache / "coordinates.json"
    if not cfile.exists():
        dump_json({t: list(c) for t, c in wiki_coordinates(titles).items()}, cfile)
    coords = {t: tuple(c) for t, c in load_json(cfile).items()} | TOWN_POINTS
    index = MuniIndex(load_municipalities(p.topo))
    gfile = p.hospitals_cache / "nominatim.json"
    geocache = load_json(gfile) if gfile.exists() else {}
    try:
        out = place(rows, coords, index.locate, load_json(p.places)["municipalities"], geocache)
    finally:
        dump_json(geocache, gfile)
    out = apply_overrides(out, load_json(p.hospital_overrides) if p.hospital_overrides.exists() else {})
    dump_json(out, p.hospitals_placed)
    from collections import Counter
    print(f"placed {len(out)}: tiers {dict(Counter(h['tier'] for h in out))}, "
          f"points {dict(Counter(h['point_source'] for h in out))}")
