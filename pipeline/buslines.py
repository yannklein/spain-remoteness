"""Village buses missing from TravelTime, estimated along OpenStreetMap bus lines (Greece).

TravelTime has almost none of the Greek regional KTEL buses: outside Attica, Thessaloniki and Corfu
hardly any village reaches a city, even where a bus runs every hour (Kritsá and Eloúnda to Agios
Nikolaos). No KTEL publishes GTFS, but OpenStreetMap maps many of the lines (route=bus relations).

A place lying within ATTACH_KM of a line (its stops or its path) is served by it. A trip by bus costs
the walk to the line and from it at the other end, a wait, and a ride timed from the straight-line
distance. Calibration (December 2026): the 47 Greek OSM lines that carry a timetabled duration
(KTEL Chania-Rethymno, Heraklion-Rethymno, Rhodes, Corfu, Kos, Thiva...) give a ride of about 10 min
+ 1.5 min per km; checked against the villages TravelTime does reach, the estimate is about 10 min
slower than measured (median, 1,018 rural village-city pairs): on the safe side for buses that may run
only a few times a day. KTEL Heraklion-Lasithi publishes departure times only (no durations).

Estimates only fill gaps: a place keeps its measured time whenever TravelTime has one. From the
destination, every measured place (and the destination's own municipality, at 0) is a starting point;
a shortest-path search through the lines reaches the places that have no time, changing lines (one
more wait) if needed. via records the line boarded first, so outputs mark those times as estimates.
"""

import heapq
import json
import math
import urllib.parse

from common import http, load_json, dump_json

ATTACH_KM = 0.5
WALK_MIN_PER_KM = 15.6    # 5 km/h, paths 30% longer than the straight line
WAIT_MIN = 15             # at every boarding
RIDE_BASE_MIN = 10
RIDE_MIN_PER_KM = 1.5     # straight-line km between the two places

OVERPASS_URLS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]
AREA = '[out:json][timeout:380];area["ISO3166-1"="{iso}"][admin_level=2]->.g;rel["route"="bus"](area.g)->.r;'
ROUTES_QUERY = AREA + ".r out body;node(r.r);out skel qt;"
WAYS_QUERY = AREA + "way(r.r);out geom qt;"
COUNTRIES = {"gr": "GR"}   # only Greece: TravelTime has the Spanish and French regional buses
SOURCE = "Bus lines © OpenStreetMap contributors (ODbL)"
NOTE = ("TravelTime is missing most village buses (the regional KTEL lines). A place with no time is estimated "
        "along the bus lines mapped in OpenStreetMap: walk to the line, a 15 min wait, then 10 min + 1.5 min per km; "
        "these times are hatched (\"via bus ...\"). Lines not mapped in OpenStreetMap, mostly on the mainland, "
        "stay missing.")


def km(a, b):
    """Straight-line km between two {lat, lng} (equirectangular: fine at these distances)."""
    c = math.cos(math.radians((a["lat"] + b["lat"]) / 2))
    return math.hypot((a["lat"] - b["lat"]) * 111.2, (a["lng"] - b["lng"]) * 111.2 * c)


def ride_min(km_):
    return RIDE_BASE_MIN + RIDE_MIN_PER_KM * km_


def line_name(tags):
    """"bus <name>": the English or international name, else the name, else from – to, else the ref."""
    name = tags.get("name:en") or tags.get("int_name") or tags.get("name")
    if name:
        return "bus " + (name[4:] if name.lower().startswith("bus ") else name)
    if tags.get("from") and tags.get("to"):
        return f"bus {tags['from']} – {tags['to']}"
    return f"bus line {tags.get('ref', '?')}"


def parse_lines(raw, ways):
    """[{id, name, paths}] from Overpass elements: paths are the ways' geometries and the stops (one point each)."""
    nodes = {e["id"]: (e["lat"], e["lon"]) for e in raw if e["type"] == "node"}
    geom = {w["id"]: [(p["lat"], p["lon"]) for p in w["geometry"]] for w in ways if w.get("geometry")}
    out = []
    for r in raw:
        if r["type"] != "relation" or r.get("tags", {}).get("route") != "bus":
            continue
        paths = []
        for m in r["members"]:
            if m["type"] == "way" and m["ref"] in geom:
                paths.append(geom[m["ref"]])
            elif m["type"] == "node" and m["ref"] in nodes:
                paths.append([nodes[m["ref"]]])
        if paths:
            out.append({"id": r["id"], "name": line_name(r["tags"]), "paths": paths})
    return out


def _dist_to_path(p, path, c):
    """km from point p (lat, lng) to a polyline (or a single point); c = cos(latitude)."""
    def xy(q):
        return q[1] * 111.2 * c, q[0] * 111.2
    px, py = xy(p)
    if len(path) == 1:
        x, y = xy(path[0])
        return math.hypot(px - x, py - y)
    best = math.inf
    for a, b in zip(path, path[1:]):
        (ax, ay), (bx, by) = xy(a), xy(b)
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
        best = min(best, math.hypot(px - ax - t * dx, py - ay - t * dy))
    return best


def attach(lines, munis, max_km=ATTACH_KM):
    """{line id: {place code: km from the line}} for places within max_km; lines serving under two places dropped."""
    pad = max_km / 111.2 * 2
    out = {}
    for ln in lines:
        pts = [q for path in ln["paths"] for q in path]
        lo_lat, hi_lat = min(q[0] for q in pts) - pad, max(q[0] for q in pts) + pad
        lo_lng, hi_lng = min(q[1] for q in pts) - pad, max(q[1] for q in pts) + pad
        boxes = [(min(q[0] for q in p) - pad, max(q[0] for q in p) + pad, min(q[1] for q in p) - pad,
                  max(q[1] for q in p) + pad, p) for p in ln["paths"]]
        got = {}
        for m in munis:
            if not (lo_lat <= m["lat"] <= hi_lat and lo_lng <= m["lng"] <= hi_lng):
                continue
            c = math.cos(math.radians(m["lat"]))
            d = min((_dist_to_path((m["lat"], m["lng"]), path, c) for a, b, e, f, path in boxes
                     if a <= m["lat"] <= b and e <= m["lng"] <= f), default=math.inf)
            if d <= max_km:
                got[m["code"]] = d
        if len(got) >= 2:
            out[ln["id"]] = got
    return out


def build_graph(attached, by_code):
    """{place: [(other place, minutes, line id)]}: walk to the line, wait, ride, walk from the line."""
    g = {}
    for lid, served in attached.items():
        items = list(served.items())
        for i, (a, wa) in enumerate(items):
            for b, wb in items[i + 1:]:
                t = (wa + wb) * WALK_MIN_PER_KM + WAIT_MIN + ride_min(km(by_code[a], by_code[b]))
                g.setdefault(a, []).append((b, t, lid))
                g.setdefault(b, []).append((a, t, lid))
    return g


def fill(seeds, graph, cap_min):
    """{place: (minutes, line boarded first)} for places reached through the lines that have no seed.

    seeds: {place: minutes to the destination} (measured times, the destination's own place at 0).
    """
    best = dict(seeds)
    heap = [(t, p) for p, t in seeds.items() if p in graph]
    heapq.heapify(heap)
    out = {}
    while heap:
        t, p = heapq.heappop(heap)
        if t > best.get(p, math.inf):
            continue
        for q, cost, lid in graph.get(p, ()):
            if q in seeds:
                continue
            tq = t + cost
            if tq <= cap_min and tq < best.get(q, math.inf):
                best[q] = tq
                out[q] = (tq, lid)
                heapq.heappush(heap, (tq, q))
    return out


def apply(results, dests, graph, max_seconds):
    """Add bus estimates to results ({dest: {place: seconds}}) in place; return {dest: {place: "bus:<id>"}}.

    A destination's home is its "muni" (hospitals, airports) or its own code (cities). Cached result
    dicts are copied before being changed.
    """
    via = {}
    for d in dests:
        code = d["code"]
        measured = results.get(code, {})
        seeds = {m: t / 60 for m, t in measured.items()}
        home = d.get("muni") or code
        seeds.setdefault(home, 0)
        got = fill(seeds, graph, max_seconds / 60)
        if not got:
            continue
        results[code] = dict(measured)
        via[code] = {}
        for m, (t, lid) in got.items():
            results[code][m] = round(t * 60)
            via[code][m] = f"bus:{lid}"
    return via


def merge_via(first, later):
    """{dest: {place: gateway}}: later marks (a quicker estimate applied after) replace earlier ones."""
    out = {d: dict(v) for d, v in first.items()}
    for d, v in later.items():
        out.setdefault(d, {}).update(v)
    return out


def gateway_entries(lines, via):
    """[[id, name, lat, lng]] for the lines some estimate goes through (the centre of the line's extent)."""
    used = {g for v in via.values() for g in v.values()}
    out = []
    for ln in lines:
        gid = f"bus:{ln['id']}"
        if gid not in used:
            continue
        pts = [q for path in ln["paths"] for q in path]
        lat = (min(q[0] for q in pts) + max(q[0] for q in pts)) / 2
        lng = (min(q[1] for q in pts) + max(q[1] for q in pts)) / 2
        out.append([gid, ln["name"], round(lat, 4), round(lng, 4)])
    return out


def _overpass(query):
    last = None
    for url in OVERPASS_URLS:
        try:
            payload = json.loads(http(url, data=urllib.parse.urlencode({"data": query}).encode(), retries=2))
            if payload.get("elements"):
                return payload["elements"]
        except Exception as e:  # a mirror down or answering HTML: try the next one
            last = e
            print(f"  Overpass {url} failed: {e}")
    raise RuntimeError(f"no Overpass mirror answered: {last}")


def network(cc, cache_dir, munis):
    """(lines, graph) for the country, or (None, None) when it needs no bus estimates. OSM data is cached."""
    if cc not in COUNTRIES:
        return None, None
    cache_dir.mkdir(parents=True, exist_ok=True)
    raw_f, ways_f = cache_dir / "routes_raw.json", cache_dir / "route_ways.json"
    for f, q in ((raw_f, ROUTES_QUERY), (ways_f, WAYS_QUERY)):
        if not f.exists():
            print(f"Downloading OSM bus lines ({f.name})...")
            dump_json({"elements": _overpass(q.format(iso=COUNTRIES[cc]))}, f, compact=True)
    lines = parse_lines(load_json(raw_f)["elements"], load_json(ways_f)["elements"])
    attached = attach(lines, munis)
    print(f"Bus lines: {len(lines)} in OSM, {len(attached)} serving two places or more "
          f"({len({c for v in attached.values() for c in v})} places)")
    return lines, build_graph(attached, {m["code"]: m for m in munis})
