"""Incentives for setting up in a Greek community (checked December 2026).

Greece's place-based offers: the property tax (ENFIA) on your main home is halved in 2026 and abolished from
2027 in settlements of up to 1,500 inhabitants (AADE decision A.1063/2026); a €10,000 grant per household for
moving to border regional units (Demographic Development Programme, applications from 14 October 2026); and
VAT 30% lower on the small islands of the North Aegean and the Dodecanese since 1 January 2026 (VAT code
art. 26 par. 4A; AADE circular E.2113/2025). Not mapped, because they apply anywhere in Greece: the 50%
income-tax exemption for 7 years for new tax residents (art. 5C of the income tax code). The earlier
reduced VAT on Lesvos, Chios, Samos and Kos (islands with reception centres) is not shown: its 2026 status
is unclear. Community codes are ELSTAT's: regional unit (2 digits), municipality, unit, community.
"""

ENFIA_SRC = "AADE decision A.1063/2026; law 5246/2025"
GRANT_SRC = "Ministry of Social Cohesion and Family, Demographic Development Programme (gov.gr), Oct 2026 press"
VAT_SRC = "VAT code art. 26 par. 4A; AADE circular E.2113/2025 and press release on 1/1/2026"

MAINLAND_ATTICA = {"45", "46", "47", "48", "49", "50", "51"}      # 52: islands of Attica, included
HIGHER_LIMIT = {"03", "14", "15", "16", "17"}                     # Evros and Western Macedonia: 1,700
# Regional units of the relocation grant (Evros, then ten more in Oct 2026); Thesprotia: Souli and Filiates only
GRANT_UNITS = {"03", "02", "17", "09", "12", "10", "16", "14", "15", "18"}
GRANT_MUNICIPALITIES = {"2002", "2003"}
VAT_UNITS = {"53", "54", "55", "56", "57", "61", "62", "64", "69"}  # North Aegean and Dodecanese
VAT_MUNICIPALITIES = {"0304"}                                     # Samothraki (Evros)
VAT_MAX_POP = 20000

OFFERS = [
    dict(id="enfia", kind="tax", region="Greece", title="Property tax (ENFIA) on your main home in a small settlement",
         amount="−50% in 2026; no ENFIA from 2027",
         conditions="Main home in a settlement of up to 1,500 inhabitants (2021 census), 1,700 in Western Macedonia, "
                    "Evros and some border municipalities; not mainland Attica (its islands qualify). Mapped where "
                    "the whole community is under the limit: larger communities can contain qualifying villages.",
         age_max=None, valid="2026 bills reissued by AADE; exemption from 2027", source=ENFIA_SRC),
    dict(id="vat_islands", kind="tax", region="North Aegean, Dodecanese, Samothraki",
         title="Lower VAT on small islands", amount="VAT rates 30% lower (17%, 9%, 4%)",
         conditions="Islands of up to 20,000 inhabitants in the North Aegean and the Dodecanese, and Samothraki; "
                    "tobacco and some goods excluded.",
         age_max=None, valid="From 1 January 2026", source=VAT_SRC),
    dict(id="relocation", kind="grant", region="Border regional units", title="Relocation grant to border regions",
         amount="€10,000 per household, in two instalments of €5,000",
         conditions="Moving your main home here and staying 5 years; first 1,000 households. Who qualifies differs "
                    "between reports (e.g. recent graduates of local universities, Greeks returning from abroad): "
                    "check the call on gov.gr.",
         age_max=None, valid="Applications from 14 October 2026", source=GRANT_SRC),
]


def enfia_limit(code):
    """Settlement size limit for the ENFIA cut, or None where it does not apply (mainland Attica)."""
    ru = code[:2]
    if ru in MAINLAND_ATTICA:
        return None
    return 1700 if ru in HIGHER_LIMIT else 1500


def in_relocation_area(code):
    return code[:2] in GRANT_UNITS or code[:4] in GRANT_MUNICIPALITIES


def vat_island(code, island_pop):
    return (code[:2] in VAT_UNITS or code[:4] in VAT_MUNICIPALITIES) and island_pop <= VAT_MAX_POP


def island_population(polys, codes, pops):
    """{code: population of the landmass it lies on}, landmasses = touching community polygons."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    geoms = {c: unary_union([Polygon(p[0], p[1:]) for p in polys[c]]).buffer(0) for c in codes if c in polys}
    land = unary_union(list(geoms.values()))
    parts = list(getattr(land, "geoms", [land]))
    tree = STRtree(parts)
    which = {c: next(i for i in tree.query(g.representative_point()) if parts[i].covers(g.representative_point()))
             for c, g in geoms.items()}
    total = {}
    for c, i in which.items():
        total[i] = total.get(i, 0) + (pops.get(c) or 0)
    return {c: total[i] for c, i in which.items()}
