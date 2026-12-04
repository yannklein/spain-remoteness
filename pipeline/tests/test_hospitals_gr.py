"""Greece: hospitals from the Greek Wikipedia list, with tiers."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import hospitals_gr as hg  # noqa: E402

WIKI = """intro
== Αττική ==
{| class="wikitable"
! Ονομασία
! Περιοχή
|-
|[[Γενικό Νοσοκομείο Αθηνών «Ο Ευαγγελισμός»]]
|[[Αθήνα]]
|1884
|-
|[[Γενικό Νοσοκομείο - Κέντρο Υγείας Κυθήρων «Τριφύλλειο»|Γενικό Νοσοκομείο Κυθήρων «Τριφύλλειο»]]
|[[Κύθηρα (πόλη)|Κύθηρα]]
|1953
|-
|[[Γενικό Νοσοκομείο Παίδων «Η Αγία Σοφία»]]
|[[Αθήνα]]
|1901
|}
== Ιδιωτικές κλινικές ==
{| class="wikitable"
|-
|[[Νοσοκομείο Υγεία|Γενική Κλινική Αθηνών "Υγεία"]] (ιδιωτικό)
|[[Μαρούσι]]
|-
|[[Ρέα (Μαιευτήριο)|Μαιευτική Κλινική "Ρέα"]] (ιδιωτικό)
|[[Παλαιό Φάληρο]]
|}
== Πρώην νοσοκομεία ==
{| class="wikitable"
|-
|[[Πολυκλινική Αθηνών]]
|[[Αθήνα]]
|}
== Κρήτη ==
{| class="wikitable"
|-
| Γενικό Νοσοκομείο Ιεράπετρας
| [[Ιεράπετρα]]
|-
|[[Πανεπιστημιακό Νοσοκομείο Ηρακλείου|Πανεπιστημιακό Γενικο Νοσοκομείο Ηρακλείου]] (ΠΑΓΝΗ)
|[[Ηράκλειο Κρήτης|Ηράκλειο]]
|}
"""


def test_parse_list_reads_rows_and_skips_former_hospitals():
    rows = hg.parse_list(WIKI)
    assert [r["name"] for r in rows] == [
        "Γενικό Νοσοκομείο Αθηνών «Ο Ευαγγελισμός»", "Γενικό Νοσοκομείο Κυθήρων «Τριφύλλειο»",
        "Γενικό Νοσοκομείο Παίδων «Η Αγία Σοφία»", "Γενική Κλινική Αθηνών \"Υγεία\"", "Μαιευτική Κλινική \"Ρέα\"",
        "Γενικό Νοσοκομείο Ιεράπετρας", "Πανεπιστημιακό Γενικο Νοσοκομείο Ηρακλείου"]
    assert rows[1]["title"] == "Γενικό Νοσοκομείο - Κέντρο Υγείας Κυθήρων «Τριφύλλειο»"
    assert rows[1]["town"] == "Κύθηρα (πόλη)"
    assert rows[5]["title"] is None and rows[5]["town"] == "Ιεράπετρα"
    assert rows[3]["private"] and not rows[0]["private"]


def test_tiers():
    rows = {r["name"]: r for r in hg.parse_list(WIKI)}
    tier = lambda n: hg.tier_of(rows[n])  # noqa: E731
    assert tier("Πανεπιστημιακό Γενικο Νοσοκομείο Ηρακλείου") == 1
    assert tier("Γενικό Νοσοκομείο Αθηνών «Ο Ευαγγελισμός»") == 1        # tertiary referral centre
    assert tier("Γενικό Νοσοκομείο Κυθήρων «Τριφύλλειο»") == 2
    assert tier("Γενικό Νοσοκομείο Ιεράπετρας") == 2
    assert tier("Γενική Κλινική Αθηνών \"Υγεία\"") == 3                  # private general clinic
    assert tier("Γενικό Νοσοκομείο Παίδων «Η Αγία Σοφία»") is None      # children only
    assert tier("Μαιευτική Κλινική \"Ρέα\"") is None                     # maternity only


def test_query_variants_drop_quotes_and_name_the_unit_town():
    assert hg.query_variants('Νοσοκομείο Αθηνών "Αττικό"') == [
        "Νοσοκομείο Αθηνών Αττικό", "Νοσοκομείο Αθηνών", "Αττικό νοσοκομείο"]
    assert hg.query_variants("Γενικό Νοσοκομείο Μεσσηνίας - Νοσηλευτική Μονάδα Καλαμάτας") == [
        "Γενικό Νοσοκομείο Μεσσηνίας - Νοσηλευτική Μονάδα Καλαμάτας", "Νοσοκομείο Καλαμάτας"]
    assert hg.query_variants("Γενικό Νοσοκομείο Σαντορίνης") == ["Γενικό Νοσοκομείο Σαντορίνης"]


def test_name_matches_needs_a_distinctive_word():
    assert hg.name_matches('Νοσοκομείο Αθηνών "Αττικό"', 'Πανεπιστημιακό Γενικό Νοσοκομείο "Αττικόν"')
    assert not hg.name_matches('Νοσοκομείο Αθηνών "Αττικό"', "Γενικό Νοσοκομείο Αθηνών Ο Ευαγγελισμός")
    assert hg.name_matches("Γενικό Νοσοκομείο Κέρκυρας «Αγία Ειρήνη»", "Γενικό Νοσοκομείο Κέρκυρας")
    assert hg.name_matches("Γενικό Νοσοκομείο Μεσσηνίας - Νοσηλευτική Μονάδα Καλαμάτας", "Νοσοκομείο Καλαμάτας")
    assert not hg.name_matches("Γενικό Νοσοκομείο Σαντορίνης", "Γενικό Νοσοκομείο Νάξου")


def test_name_matches_tells_attikon_from_attica():
    assert not hg.name_matches('Νοσοκομείο Αθηνών "Αττικό"', "Γενικό Νοσοκομείο Αττικής ΚΑΤ")


def test_name_matches_strict_in_towns_with_several_hospitals():
    ven = "Γενικό Νοσοκομείο Ηρακλείου «Βενιζέλειο-Πανάνειο»"
    assert hg.name_matches(ven, "Πανεπιστημιακό Γενικό Νοσοκομείο Ηρακλείου")              # one hospital in town
    assert not hg.name_matches(ven, "Πανεπιστημιακό Γενικό Νοσοκομείο Ηρακλείου", strict=True)
    assert hg.name_matches(ven, "Βενιζέλειο Νοσοκομείο", strict=True)
    assert hg.name_matches('Νοσοκομείο Αθηνών "Αττικό"', "ΑΤΤΙΚΟ ΝΟΣΟΚΟΜΕΙΟ", strict=True)


def test_university_word_is_distinctive_within_a_town():
    assert hg.name_matches("Πανεπιστημιακό Γενικο Νοσοκομείο Ηρακλείου", "Πανεπιστημιακό Γενικό Νοσοκομείο Ηρακλείου",
                           strict=True)


def test_overrides_keep_nudged_points():
    hs = [{"codcnh": "GRa", "lat": 1.0, "lng": 2.0, "point_source": "osm"},
          {"codcnh": "GRb", "lat": 3.0, "lng": 4.0, "point_source": "commune"}]
    ov = {"GRa": {"lat": 1.001, "lng": 2.002, "exact": True, "source": "osm+nudged200"},
          "GRb": {"unattachable_at": [3.0, 4.0]}}
    got = hg.apply_overrides(hs, ov)
    assert (got[0]["lat"], got[0]["lng"], got[0]["point_source"]) == (1.001, 2.002, "osm+nudged200")
    assert (got[1]["lat"], got[1]["lng"], got[1]["point_source"]) == (3.0, 4.0, "commune")


UNITS = """== Δυτική Ελλάδα ==
{| class="wikitable"
|-
|[[Γενικό Νοσοκομείο Αγρινίου|Γενικό Νοσοκομείο Αιτωλοακαρνανίας]] - Νοσηλευτική μονάδα Αγρινίου
|[[Αγρίνιο]]
|-
|[[Γενικό Νοσοκομείο Αιτωλοακαρνανίας]] - Νοσηλευτική μονάδα Μεσολογγίου
|[[Μεσολόγγι]]
|}
"""


def test_units_of_one_regional_hospital_keep_their_own_name_and_id():
    rows = hg.parse_list(UNITS)
    assert [r["name"] for r in rows] == [
        "Γενικό Νοσοκομείο Αιτωλοακαρνανίας - Νοσηλευτική Μονάδα Αγρινίου",
        "Γενικό Νοσοκομείο Αιτωλοακαρνανίας - Νοσηλευτική Μονάδα Μεσολογγίου"]
    assert hg.code_of(rows[0]["name"]) != hg.code_of(rows[1]["name"])


def test_place_refuses_two_hospitals_with_one_id():
    import pytest
    rows = [{"title": None, "name": "Γενικό Νοσοκομείο Χ", "town": t, "private": False} for t in ("Α", "Β")]
    coords = {"Α": (38.0, 21.0), "Β": (38.5, 21.5)}
    places = [{"code": "1", "lat": 38.0, "lng": 21.0}]
    with pytest.raises(ValueError, match="Γενικό Νοσοκομείο Χ"):
        hg.place(rows, coords, lambda lng, lat: "1", places, {"Γενικό Νοσοκομείο Χ": []})
