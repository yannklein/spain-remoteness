"""Greece step 1: data/gr/places.json and web/public/data/gr/municipalities.topo.json.

- Units: the 6,142 local communities (Eurostat GISCO LAU 2024; population = 2021 census).
- Village centre and name: the main GeoNames populated place inside each community (seat codes first, then the
  name that matches the community's, then population), else the polygon's representative point.
- Province: the NUTS-3 region containing the centre (Eurostat GISCO NUTS 2024, 52 regions).
- City tiers (nested): 1 Athens and Thessaloniki; 2 + regional and prefecture seats (GeoNames PPLC/PPLA/PPLA2),
  the main town (5,000+) of every regional unit without one,
  the largest community of a NUTS-3 region that has no seat, and communities over 100k; 3 + communities over 50k.

Usage: python pipeline/build_places_gr.py
"""

import csv
import io
import json
import subprocess
import sys
import unicodedata
import zipfile
from datetime import datetime, timezone

from common import dump_json, http, paths
from countries import gr

P = paths("gr")
LAU_URL = "https://gisco-services.ec.europa.eu/distribution/v2/lau/geojson/LAU_RG_01M_2024_4326.geojson"
NUTS_URL = "https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/NUTS_RG_01M_2024_4326_LEVL_3.geojson"
GEONAMES_URL = "https://download.geonames.org/export/dump/GR.zip"
RU_HUB_MIN_POP = 5000   # main town of a regional unit without a seat: a hub from this size
SEATS = {"PPLC": 5, "PPLA": 4, "PPLA2": 3, "PPLA3": 2}
NO_RESIDENTS = {"99010000"}   # Mount Athos: a self-governing monastic area nobody can settle in
PREFIXES = ("δημοτικη κοινοτητα ", "τοπικη κοινοτητα ")


def _plain(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode() if s.isascii() else s
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()
    for p in PREFIXES:
        if s.startswith(p):
            s = s[len(p):]
    return s.strip()


def same_name(a, b):
    """Greek names in different cases ("Παλαιοχωρίου" / "Παλαιοχώρι"): same first letters, endings aside."""
    na, nb = _plain(a), _plain(b)
    k = min(6, min(len(na), len(nb)) - 1)
    return k >= 2 and na[:k] == nb[:k] and abs(len(na) - len(nb)) <= 4


def main_settlement(places, community):
    """The settlement that stands for the community: seats first, then a matching name, then population."""
    if not places:
        return None
    def key(p):
        named = any(same_name(community, n) for n in [p["name"]] + p["alt"])
        seat = SEATS.get(p["code"], 0) if (p["pop"] or 0) > 0 else 0   # a seat with no people is a GeoNames error
        return (seat, named, p["pop"] or 0)
    return max(places, key=key)


def tiers(comms):
    """{code: tier} for city communities (see the module docstring)."""
    out = {}
    seated = {c["province"] for c in comms if c["seat"] in ("PPLC", "PPLA", "PPLA2")}
    largest = {}
    for c in comms:
        if c["province"] not in seated and (c["province"] not in largest or c["pop"] > largest[c["province"]]["pop"]):
            largest[c["province"]] = c
    for c in comms:
        if c["tier1"]:
            out[c["code"]] = 1
        elif c["seat"] in ("PPLC", "PPLA", "PPLA2") or c["pop"] > 100_000 or largest.get(c["province"]) is c:
            out[c["code"]] = 2
        elif c["pop"] > 50_000:
            out[c["code"]] = 3
    # Regional units (code[:2], since 2011) without a hub: their main town is one (Kos, Naxos, Ierapetra...)
    hubs = {code[:2] for code, t in out.items() if t <= 2}
    main_town = {}
    for c in comms:
        ru = c["code"][:2]
        if ru not in hubs and c["pop"] >= RU_HUB_MIN_POP and c["pop"] > main_town.get(ru, {"pop": 0})["pop"]:
            main_town[ru] = c
    for c in main_town.values():
        out[c["code"]] = 2
    return out


def cached_json(url, dest, keep):
    """Download a (big) GISCO GeoJSON once and keep only Greek features."""
    if dest.exists():
        return json.loads(dest.read_text(encoding="utf-8"))
    print(f"downloading {url}")
    d = json.loads(http(url, timeout=900))
    d = {"type": "FeatureCollection", "features": [f for f in d["features"] if keep(f["properties"])]}
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(d), encoding="utf-8")
    return d


def geonames():
    f = P.cache / "GR.txt"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(http(GEONAMES_URL, timeout=300))) as z:
            f.write_bytes(z.read("GR.txt"))
    csv.field_size_limit(sys.maxsize)
    out = []
    for r in csv.reader(f.open(encoding="utf-8"), delimiter="\t"):
        # historical, abandoned and destroyed places left out, and multi-name entries (ancient sites)
        if r[6] == "P" and r[7] not in ("PPLH", "PPLQ", "PPLW") and "," not in r[1]:
            out.append({"name": r[1], "alt": [a for a in r[3].split(",") if a], "code": r[7], "pop": int(r[14] or 0),
                        "lat": float(r[4]), "lng": float(r[5])})
    return out


def build_topology(features, dest):
    tmp = P.cache / "communities.geojson"
    tmp.write_text(json.dumps({"type": "FeatureCollection", "features": features}), encoding="utf-8")
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["npx", "--yes", "mapshaper@0.6", "-i", str(tmp), "name=municipalities",
                    "-simplify", "40%", "keep-shapes",
                    "-dissolve", "prov", "+", "name=provinces",
                    "-target", "municipalities,provinces",
                    "-o", "format=topojson", "quantization=30000", "id-field=id", str(dest)], check=True)


def main():
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    lau = cached_json(LAU_URL, P.cache / "lau_el.geojson", lambda p: p.get("CNTR_CODE") == "EL")["features"]
    nuts = cached_json(NUTS_URL, P.cache / "nuts3_el.geojson", lambda p: p.get("CNTR_CODE") == "EL")["features"]
    nuts_polys = [(shape(f["geometry"]), f["properties"]["NAME_LATN"]) for f in nuts]
    gn = geonames()
    gn_tree = STRtree([Point(p["lng"], p["lat"]) for p in gn])
    tier1_points = {n: Point(lng, lat) for n, (lat, lng) in gr.TIER1.items()}
    lau = [f for f in lau if f["properties"]["GISCO_ID"].split("_", 1)[1] not in NO_RESIDENTS]
    polys = [shape(f["geometry"]) for f in lau]
    # each GeoNames place goes to the community containing it, else (coast cut by the simplified boundary) to the
    # nearest community within ~2 km
    lau_tree = STRtree(polys)
    owner = {}
    for i, p in enumerate(gn):
        pt = Point(p["lng"], p["lat"])
        hit = lau_tree.query(pt, predicate="within")
        if len(hit):
            owner.setdefault(int(hit[0]), []).append(p)
        else:
            near = lau_tree.query_nearest(pt, max_distance=0.02)
            if len(near):
                owner.setdefault(int(near[0]), []).append(p)
    comms, feats = [], []
    for fi, f in enumerate(lau):
        props = f["properties"]
        code = props["GISCO_ID"].split("_", 1)[1]
        poly = polys[fi]
        inside = owner.get(fi, [])
        main = main_settlement(inside, props["LAU_NAME"])
        if main:
            lat, lng, name, point, seat = main["lat"], main["lng"], main["name"], "geonames", main["code"]
        else:
            rp = poly.representative_point()
            lat, lng, name, point, seat = rp.y, rp.x, props["LAU_NAME"].replace("Δημοτική Κοινότητα ", "").replace(
                "Τοπική Κοινότητα ", ""), "centroid", None
        pt = Point(lng, lat)
        prov = next((n for g, n in nuts_polys if g.covers(pt)), None) or min(nuts_polys, key=lambda x: x[0].distance(pt))[1]
        comms.append({"code": code, "name": name, "province": prov, "lat": round(lat, 5), "lng": round(lng, 5),
                      "point": point, "pop": int(props.get("POP_2024") or 0), "seat": seat,
                      "tier1": any(poly.covers(p) for p in tier1_points.values()), "lau_name": props["LAU_NAME"]})
        feats.append({"type": "Feature", "geometry": f["geometry"], "properties": {"id": code, "name": name, "prov": prov}})
    t = tiers(comms)
    places = []
    for c in comms:
        tier = t.get(c["code"])
        places.append({k: c[k] for k in ("code", "name", "province", "lat", "lng", "point", "pop")} |
                      {"tier": tier, "urban": tier is not None, "zone": gr.zone_of(c["code"]), "community": c["lau_name"]})
    build_topology(feats, P.topo)
    meta = {"built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "country": "gr",
            "population_source": "Census 2021 (ELSTAT) via Eurostat GISCO LAU 2024", "population_year": 2021,
            "boundaries": "Eurostat GISCO LAU 2024 (1:1M), © EuroGeographics for the administrative boundaries",
            "destinations_per_tier": {k: sum(1 for p in places if p["tier"] and p["tier"] <= k) for k in (1, 2, 3)},
            "notes": ["Village centres and names from GeoNames (CC BY 4.0)."]}
    dump_json({"meta": meta, "municipalities": places}, P.places, compact=True)
    print(f"Wrote {P.places} ({len(places)} communities; tiers {meta['destinations_per_tier']}; "
          f"{sum(1 for p in places if p['point'] == 'centroid')} without a GeoNames place) and {P.topo}")


if __name__ == "__main__":
    main()
