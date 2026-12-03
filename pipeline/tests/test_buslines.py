"""Village buses missing from TravelTime, estimated along OpenStreetMap bus lines."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import buslines
from buslines import (RIDE_BASE_MIN, RIDE_MIN_PER_KM, WAIT_MIN, WALK_MIN_PER_KM, apply, attach, build_graph,
                      fill, gateway_entries, line_name, merge_via, parse_lines)

# One line along latitude 35 from lng 25.0 to 25.2 (about 18 km), a second one north from B
RAW = [
    {"type": "relation", "id": 1, "tags": {"route": "bus", "int_name": "Bus TOWN => COAST"},
     "members": [{"type": "way", "ref": 10, "role": ""}, {"type": "node", "ref": 100, "role": "stop"}]},
    {"type": "relation", "id": 2, "tags": {"route": "bus", "from": "Β", "to": "Δ"},
     "members": [{"type": "node", "ref": 200, "role": "stop"}, {"type": "node", "ref": 201, "role": "stop"}]},
    {"type": "relation", "id": 3, "tags": {"route": "bus", "ref": "7"},
     "members": [{"type": "node", "ref": 300, "role": "stop"}]},
    {"type": "node", "id": 100, "lat": 35.0, "lon": 25.0},
    {"type": "node", "id": 200, "lat": 35.0, "lon": 25.1},
    {"type": "node", "id": 201, "lat": 35.2, "lon": 25.1},
    {"type": "node", "id": 300, "lat": 36.0, "lon": 26.0},
]
WAYS = [{"type": "way", "id": 10, "geometry": [{"lat": 35.0, "lon": 25.0}, {"lat": 35.0, "lon": 25.2}]}]
MUNIS = [
    {"code": "A", "lat": 35.0, "lng": 25.0},      # the town, at the terminus
    {"code": "B", "lat": 35.0, "lng": 25.1},      # on both lines
    {"code": "C", "lat": 35.003, "lng": 25.2},    # 330 m off the end of line 1
    {"code": "D", "lat": 35.2, "lng": 25.1},      # end of line 2
    {"code": "F", "lat": 35.1, "lng": 25.15},     # 11 km from any line
]
BY = {m["code"]: m for m in MUNIS}


def graph():
    return build_graph(attach(parse_lines(RAW, WAYS), MUNIS), BY)


def ride(a, b):
    return RIDE_BASE_MIN + RIDE_MIN_PER_KM * buslines.km(BY[a], BY[b])


def test_line_name():
    assert line_name({"int_name": "Bus CHANIA => RETHIMNO", "name": "Χανιά"}) == "bus CHANIA => RETHIMNO"
    assert line_name({"name": "Άγιος Νικόλαος - Κριτσά"}) == "bus Άγιος Νικόλαος - Κριτσά"
    assert line_name({"from": "Β", "to": "Δ"}) == "bus Β – Δ"
    assert line_name({"ref": "7"}) == "bus line 7"


def test_parse_lines_reads_ways_and_stops():
    lines = {ln["id"]: ln for ln in parse_lines(RAW, WAYS)}
    assert lines[1]["name"] == "bus TOWN => COAST"
    assert [(35.0, 25.0), (35.0, 25.2)] in lines[1]["paths"]
    assert lines[2]["paths"] == [[(35.0, 25.1)], [(35.2, 25.1)]]


def test_attach_takes_places_within_half_a_km():
    got = attach(parse_lines(RAW, WAYS), MUNIS)
    assert set(got[1]) == {"A", "B", "C"}
    assert got[1]["C"] == pytest.approx(0.33, abs=0.02)
    assert set(got[2]) == {"B", "D"}
    assert 3 not in got        # a line serving fewer than two places is dropped
    assert not any("F" in v for v in got.values())


def test_fill_reaches_a_village_with_no_measured_time():
    walk_c = attach(parse_lines(RAW, WAYS), MUNIS)[1]["C"] * WALK_MIN_PER_KM
    got = fill({"A": 0}, graph(), 180)
    assert got["C"][0] == pytest.approx(walk_c + WAIT_MIN + ride("C", "A"))
    assert got["C"][1] == 1


def test_fill_never_replaces_a_measured_time():
    got = fill({"A": 0, "B": 90}, graph(), 180)
    assert "B" not in got
    # C rides to whichever seed is quicker: A by bus, not B and its slow measured time
    assert got["C"][0] < 90


def test_fill_changes_lines_with_a_second_wait():
    got = fill({"A": 0}, graph(), 180)
    assert got["D"][0] == pytest.approx(2 * WAIT_MIN + ride("D", "B") + ride("B", "A"))
    assert got["D"][1] == 2    # the line boarded first


def test_fill_respects_the_cap():
    assert "D" not in fill({"A": 0}, graph(), 60)


def test_apply_fills_copies_and_marks():
    cached = {"B": 600}
    results = {"A": cached}
    via = apply(results, [{"code": "A"}], graph(), 3 * 3600)
    assert cached == {"B": 600}                      # the cached dict is not changed
    assert results["A"]["B"] == 600
    assert results["A"]["C"] == round(fill({"A": 0, "B": 10}, graph(), 180)["C"][0] * 60)
    assert via == {"A": {"C": "bus:1", "D": "bus:2"}}


def test_apply_seeds_the_home_of_a_hospital():
    results = {"HOS:1": {}}
    via = apply(results, [{"code": "HOS:1", "muni": "A"}], graph(), 3 * 3600)
    assert set(results["HOS:1"]) == {"B", "C", "D"}  # its own municipality keeps no time: counted as 0 elsewhere
    assert via["HOS:1"]["B"] == "bus:1"


def test_merge_via_lets_the_later_estimate_win():
    assert merge_via({"X": {"a": "bus:1", "b": "bus:2"}}, {"X": {"b": "megara"}, "Y": {"c": "kiato"}}) == \
        {"X": {"a": "bus:1", "b": "megara"}, "Y": {"c": "kiato"}}


def test_gateway_entries_only_for_lines_used():
    lines = parse_lines(RAW, WAYS)
    assert gateway_entries(lines, {"A": {"C": "bus:1"}}) == [["bus:1", "bus TOWN => COAST", 35.0, 25.1]]


def test_cities_index_bus_lines_after_the_stations(monkeypatch):
    import compute_times
    import geo
    munis = [{"code": "L", "name": "Lille", "tier": 1, "lat": 0, "lng": 0, "pop": 1},
             {"code": "V", "name": "Village", "tier": None, "lat": 0, "lng": 0, "pop": 1}]
    foreign = [{"code": "BE:tournai", "name": "Tournai", "tier": 2, "lat": 0, "lng": 0, "pop": 1}]
    cfg = type("Cfg", (), {"GATEWAYS": {"lille": ("Lille station", 50.6, 3.07), "bridge": ("Bridge", 1.0, 1.0)},
                           "HOPS": [("bridge", "BE:tournai", 50, "bus", "test")]})
    monkeypatch.setattr(geo, "load_municipalities", lambda path=None: None)
    monkeypatch.setattr(geo, "MuniIndex", lambda _m: type("I", (), {"locate": staticmethod(lambda lng, lat: None)})())
    # V reaches Lille in 50 min by a bus estimate; Tournai through the bridge takes 600 s + 60 min
    results = {"L": {"L": 0, "V": 3000}, "BE:tournai": {}, "GW:bridge": {"V": 600}}
    cities, rows, slots = compute_times.aggregate_with_border(munis, [munis[0]] + foreign, results, cfg,
                                                              {"L": {"V": "bus:9"}}, ["bus:9"])
    assert rows["V"][:2] == [50, 0]
    assert slots["V"] == [2, 2, 2]      # gateways first (lille 0, bridge 1), then the bus line


def test_cities_mark_bus_estimates_without_stations():
    import compute_times
    munis = [{"code": "L", "name": "Town", "tier": 1, "lat": 0, "lng": 0, "pop": 1},
             {"code": "V", "name": "Village", "tier": None, "lat": 0, "lng": 0, "pop": 1}]
    cities, rows, slots = compute_times.aggregate_with_border(munis, [munis[0]], {"L": {"L": 0, "V": 3000}}, None,
                                                              {"L": {"V": "bus:9"}}, ["bus:9"])
    assert slots == {"L": None, "V": [0, 0, 0]}


def test_hospitals_mark_bus_estimates():
    import compute_hospitals
    munis = [{"code": "A", "pop": 10}, {"code": "V", "pop": 5}]
    hs = [{"code": "HOS:1", "codcnh": "1", "name": "H", "muni": "A", "tier": 1, "lat": 0, "lng": 0}]
    ordered, rows = compute_hospitals.aggregate_hospitals(munis, hs, {"HOS:1": {"V": 3000}})
    slots = compute_hospitals.via_slots(rows, ordered, {"HOS:1": {"V": "bus:9"}}, ["bus:9"])
    assert slots == {"A": None, "V": [0, 0, 0]}
