"""Greece: incentives by community code (regional unit, municipality, unit, community)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from countries import gr_incentives as gi  # noqa: E402


def test_enfia_limit():
    assert gi.enfia_limit("45010000") is None       # Athens: mainland Attica excluded
    assert gi.enfia_limit("50040101") is None       # Mégara, West Attica
    assert gi.enfia_limit("52040101") == 1500       # Kythira: islands of Attica included
    assert gi.enfia_limit("14010101") == 1700       # Kozani, Western Macedonia
    assert gi.enfia_limit("03040000") == 1700       # Samothraki, Evros
    assert gi.enfia_limit("74010101") == 1500       # Chania


def test_relocation_areas():
    assert gi.in_relocation_area("03010101")              # Evros
    assert gi.in_relocation_area("18010101")              # Ioannina
    assert gi.in_relocation_area("20030101")              # Filiates, Thesprotia
    assert not gi.in_relocation_area("20010101")             # Igoumenitsa: not in the call
    assert not gi.in_relocation_area("07010100")             # Thessaloniki


def test_islands_group_touching_communities():
    sq = lambda x, y: [[[(x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1), (x, y)]]]  # noqa: E731
    polys = {"a": sq(0, 0), "b": sq(1, 0), "c": sq(5, 5)}
    pops = {"a": 10, "b": 5, "c": 3}
    assert gi.island_population(polys, ["a", "b", "c"], pops) == {"a": 15, "b": 15, "c": 3}


def test_vat_islands():
    assert gi.vat_island("55010101", 16000)          # Lemnos
    assert gi.vat_island("03040000", 2600)           # Samothraki
    assert not gi.vat_island("03010101", 2600)       # elsewhere in Evros
    assert not gi.vat_island("53010101", 83000)      # Lesvos: over 20,000
    assert not gi.vat_island("58010101", 2000)       # Cyclades: not covered
