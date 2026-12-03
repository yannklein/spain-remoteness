"""Greece base: settlement choice, names, tiers."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build_places_gr as bg  # noqa: E402


def test_same_name_across_genitive_and_nominative():
    assert bg.same_name("Δημοτική Κοινότητα Παλαιοχωρίου", "Παλαιοχώρι")
    assert bg.same_name("Τοπική Κοινότητα Ζαχάρως", "Ζαχάρω")
    assert bg.same_name("Τοπική Κοινότητα Ίου", "Ίος")
    assert not bg.same_name("Τοπική Κοινότητα Παλαιοχωρίου", "Νεοχώρι")


def test_main_settlement_prefers_seats_then_population_then_name():
    places = [
        {"name": "Small", "alt": [], "code": "PPL", "pop": 50, "lat": 1, "lng": 1},
        {"name": "Palaiochori", "alt": ["Παλαιοχώρι"], "code": "PPL", "pop": 0, "lat": 2, "lng": 2},
        {"name": "Big", "alt": [], "code": "PPL", "pop": 900, "lat": 3, "lng": 3},
    ]
    assert bg.main_settlement(places, "Δημοτική Κοινότητα Παλαιοχωρίου")["name"] == "Palaiochori"   # the name wins
    assert bg.main_settlement(places[:1] + places[2:], "Τοπική Κοινότητα Άλλου")["name"] == "Big"
    seat = {"name": "Seat", "alt": [], "code": "PPLA3", "pop": 10, "lat": 4, "lng": 4}
    assert bg.main_settlement(places + [seat], "Τοπική Κοινότητα Άλλου")["name"] == "Seat"
    assert bg.main_settlement([], "Τοπική Κοινότητα Άλλου") is None


def test_tiers():
    comms = [
        {"code": "A", "pop": 650000, "province": "Attiki", "seat": "PPLC", "tier1": True},
        {"code": "B", "pop": 120000, "province": "P1", "seat": None, "tier1": False},
        {"code": "C", "pop": 30000, "province": "P2", "seat": "PPLA2", "tier1": False},
        {"code": "D", "pop": 60000, "province": "P3", "seat": None, "tier1": False},
        {"code": "E", "pop": 9000, "province": "P4", "seat": None, "tier1": False},   # largest of a province without a seat
        {"code": "F", "pop": 2000, "province": "P4", "seat": None, "tier1": False},
    ]
    assert bg.tiers(comms) == {"A": 1, "B": 2, "C": 2, "D": 2, "E": 2}


def test_main_town_of_each_regional_unit_without_a_hub():
    """Regional units (code[:2]) since 2011: one without a hub gets its largest town, from 5,000 inhabitants."""
    c = lambda code, pop, seat=None: {"code": code, "pop": pop, "province": "Dodecanese", "seat": seat,  # noqa: E731
                                      "tier1": False}
    comms = [c("69010101", 56000, "PPLA2"),   # Rhodes: the province's seat
             c("64010101", 21000), c("64020101", 3000),   # Kos unit: Kos town becomes a hub
             c("56010101", 6000, "PPLA2"), c("56020101", 7000),   # Samos unit has its seat: Karlovasi stays
             c("62010101", 3000)]   # Karpathos: under 5,000
    assert bg.tiers(comms) == {"69010101": 2, "64010101": 2, "56010101": 2}


def test_gateway_hops_reach_known_destinations():
    """Greece's gateways patch rail and bus lines missing from TravelTime: every hop starts at a listed
    station and ends at Athens, Thessaloniki or Athens airport, within the 3 h cap."""
    import json
    from common import paths
    from countries import gr_airports, gr_crossborder as xb
    tier1 = {m["code"] for m in json.load(open(paths("gr").places))["municipalities"] if m["tier"] == 1}
    airports = {"AIR:" + a[0] for a in gr_airports.AIRPORTS}
    assert len(tier1) == 2
    for gw, dest, ride, service, source in xb.HOPS:
        assert gw in xb.GATEWAYS
        assert dest in tier1 | airports, dest
        assert 0 < ride + 10 < 180 and service and source
    assert xb.FOREIGN_CITIES == {}
    assert {h[0] for h in xb.HOPS} == set(xb.GATEWAYS)
    assert "station" in xb.NOTE
