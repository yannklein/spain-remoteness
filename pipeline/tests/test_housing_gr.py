"""Greece: price to buy from the objective values (tax value per zone)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from housing_gr import community_values, match, norm, parse_zones

# Rows as pdftotext -layout prints Annex A of the 2021 objective-values decision
TEXT = """
ΚΩΔΙΚΟΣ                          ΠΕΡΙΦΕΡΕΙΑΚΗ             ΔΗΜΟΤΙΚΗ
         ΑΝΑΤΟΛΙΚΗΣ ΜΑΚΕΔΟΝΙΑΣ
      57 ΚΑΙ ΘΡΑΚΗΣ              ΔΡΑΜΑΣ         ΔΟΞΑΤΟΥ   ΔΟΞΑΤΟΥ       ΑΓΙΟΥ ΑΘΑΝΑΣΙΟΥ    ΑΓΙΟΥ ΑΘΑΝΑΣΙΟΥ       Α    ΚΥΚΛΙΚΗ     ΠΡΟΥΠΑΡΧΟΥΣΑ           700
      58 ΚΑΙ ΘΡΑΚΗΣ              ΔΡΑΜΑΣ         ΔΟΞΑΤΟΥ   ΔΟΞΑΤΟΥ       ΑΓΙΟΥ ΑΘΑΝΑΣΙΟΥ    ΑΓΙΟΥ ΑΘΑΝΑΣΙΟΥ       Β    ΚΥΚΛΙΚΗ     ΠΡΟΥΠΑΡΧΟΥΣΑ           650
      62 ΚΑΙ ΘΡΑΚΗΣ              ΔΡΑΜΑΣ         ΔΟΞΑΤΟΥ   ΔΟΞΑΤΟΥ       ΔΟΞΑΤΟΥ            ΔΟΞΑΤΟΥ               Α    ΚΥΚΛΙΚΗ     ΠΡΟΥΠΑΡΧΟΥΣΑ           700
      63 ΚΑΙ ΘΡΑΚΗΣ              ΔΡΑΜΑΣ         ΔΟΞΑΤΟΥ   ΔΟΞΑΤΟΥ       ΚΥΡΙΩΝ             ΚΥΡΓΙΩΝ               Α    ΚΥΚΛΙΚΗ     ΠΡΟΥΠΑΡΧΟΥΣΑ           600
      64 ΚΑΙ ΘΡΑΚΗΣ              ΔΡΑΜΑΣ         ΔΟΞΑΤΟΥ   ΔΟΞΑΤΟΥ ΚΥΡΙΩΝ       ΒΑΘΥΣΠΗΛΟΥ               Α    ΚΥΚΛΙΚΗ     ΠΡΟΥΠΑΡΧΟΥΣΑ           500
      70 ΑΤΤΙΚΗΣ     ΑΘΗΝΩΝ         ΑΘΗΝΑΙΩΝ   ΑΘΗΝΑΙΩΝ   ΔΙΑΜΕΡΙΣΜΑ)   1ο ΑΘΗΝΑΙΩΝ     Α    ΓΡΑΜΜΙΚΗ     ΠΡΟΥΠΑΡΧΟΥΣΑ      10.200
      71 ΑΤΤΙΚΗΣ     ΑΘΗΝΩΝ         ΑΘΗΝΑΙΩΝ   ΑΘΗΝΑΙΩΝ   ΔΙΑΜΕΡΙΣΜΑ)   2ο ΑΘΗΝΑΙΩΝ     Β    ΚΥΚΛΙΚΗ     ΠΡΟΥΠΑΡΧΟΥΣΑ       1.800
      72 ΑΤΤΙΚΗΣ     ΑΘΗΝΩΝ         ΓΑΛΑΤΣΙΟΥ   ΓΑΛΑΤΣΙΟΥ   ΓΑΛΑΤΣΙΟΥ   ΓΑΛΑΤΣΙΟΥ     Α    ΚΥΚΛΙΚΗ     ΠΡΟΥΠΑΡΧΟΥΣΑ       2.000
      80 ΔΥΤΙΚΗΣ ΕΛΛΑΔΑΣ   ΑΙΤΩΛΟΑΚΑΡΝΑΝΙΑΣ ΑΓΡΙΝΙΟΥ   ΑΓΡΙΝΙΟΥ ΑΓΓΕΛΟΚΑΣΤΡΟΥ   ΑΓΓΕΛΟΚΑΣΤΡΟ   Α    ΚΥΚΛΙΚΗ     ΝΕΑ ΕΝΤΑΞΗ    450
      81 ΔΥΤΙΚΗΣ ΕΛΛΑΔΑΣ   ΑΙΤΩΛΟΑΚΑΡΝΑΝΙΑΣ   ΑΓΡΙΝΙΟΥ   ΑΓΡΙΝΙΟΥ   ΚΑΛΥΒΙΩΝ   ΚΑΛΥΒΙΑ   Α    ΚΥΚΛΙΚΗ     ΝΕΑ ΕΝΤΑΞΗ    400
      89 ΚΑΙ ΘΡΑΚΗΣ              ΔΡΑΜΑΣ         ΔΡΑΜΑΣ    ΔΡΑΜΑΣ        ΔΡΑΜΑΣ             ΔΡΑΜΑΣ                Α    ΚΥΚΛΙΚΗ     ΠΡΟΥΠΑΡΧΟΥΣΑ           900
      90 ΚΑΙ ΘΡΑΚΗΣ              ΔΡΑΜΑΣ         ΔΡΑΜΑΣ    ΔΡΑΜΑΣ        ΚΥΡΙΩΝ             ΚΥΡΙΑ                 Α    ΚΥΚΛΙΚΗ     ΠΡΟΥΠΑΡΧΟΥΣΑ           550
     Α - ΚΥΚΛΙΚΗ      Μ.ΑΛΕΞΑΝΔΡΟΥ - ΠΕΡΙΚΛΕΟΥΣ - ΠΑΛΑΙΟΛΟΓΟΥ            950€
"""

COMMUNITIES = [
    {"code": "61010101", "community": "Δημοτική Κοινότητα Αγίου Αθανασίου"},   # Drama, Doxato
    {"code": "61010102", "community": "Δημοτική Κοινότητα Δοξάτου"},
    {"code": "61010103", "community": "Τοπική Κοινότητα Κυρίων"},
    {"code": "61010104", "community": "Τοπική Κοινότητα Βαθυσπηλίου"},   # not the settlement Vathyspilo
    {"code": "61020101", "community": "Τοπική Κοινότητα Κυρίων"},              # a namesake in Drama municipality
    {"code": "61020102", "community": "Δημοτική Κοινότητα Δράμας"},
    {"code": "45010000", "community": "Ψευδοδημοτική Κοινότητα Αθηναίων"},
    {"code": "45020000", "community": "Ψευδοδημοτική Κοινότητα Γαλατσίου"},
    {"code": "33010101", "community": "Δημοτική Κοινότητα Αγρινίου"},
    {"code": "33010102", "community": "Τοπική Κοινότητα Αγγελοκάστρου"},
    {"code": "33010103", "community": "Τοπική Κοινότητα Καλυβίων"},
    {"code": "54010101", "community": "Τοπική Κοινότητα Αγίου Αθανασίου"},   # a namesake in another unit
]


def test_parse_reads_zone_rows_only():
    zones = parse_zones(TEXT)
    assert [z["code"] for z in zones] == [57, 58, 62, 63, 64, 70, 71, 72, 80, 81, 89, 90]
    assert zones[0]["names"] == ["ΔΡΑΜΑΣ", "ΔΟΞΑΤΟΥ", "ΔΟΞΑΤΟΥ", "ΑΓΙΟΥ ΑΘΑΝΑΣΙΟΥ", "ΑΓΙΟΥ ΑΘΑΝΑΣΙΟΥ"]
    assert zones[0]["value"] == 700


def test_parse_reads_thousands():
    assert [z["value"] for z in parse_zones(TEXT) if z["code"] in (70, 71)] == [10200, 1800]


def test_parse_flags_names_run_together():
    assert next(z for z in parse_zones(TEXT) if z["code"] == 64)["names"] is None


def test_norm():
    assert norm("Ψευδοδημοτική Κοινότητα Αθηναίων") == "ΑΘΗΝΑΙΩΝ"
    assert norm("Τοπική Κοινότητα Βαθυσπηλίου") == "ΒΑΘΥΣΠΗΛΙΟΥ"
    assert norm("ΛΑΡΙΣΣΟΥ (ΛΑΡΙΣΟΥ)") == "ΛΑΡΙΣΣΟΥ"


def test_match():
    got, missed = match(parse_zones(TEXT), COMMUNITIES)
    assert got["61010101"] == [700, 650]        # not the namesake in another regional unit
    assert got["61010102"] == [700]
    # the namesake in the same municipality, not Drama's; the second zone's names run together
    # ("ΔΟΞΑΤΟΥ ΚΥΡΙΩΝ"): community Kyrion, settlement Vathyspilo
    assert got["61010103"] == [600, 500]
    assert "61010104" not in got
    assert got["61020101"] == [550]             # Drama's Kyrion: the municipality tells the namesakes apart
    assert got["45010000"] == [10200, 1800]     # city districts go to the city
    assert got["33010102"] == [450]             # regional unit run into the municipality
    assert got["33010103"] == [400]
    assert "54010101" not in got
    assert missed == []


def test_community_values_take_the_median():
    assert community_values({"a": [500, 700, 2000], "b": [600]}) == {"a": (700, 3), "b": (600, 1)}
