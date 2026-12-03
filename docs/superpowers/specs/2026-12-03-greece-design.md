# Greece: every map, self-contained like Spain and France

Date: 2026-12-03 · Status: approved 2026-12-03 ("A local unit", "ok go ahead")

## Base
- **Units:** the 6,142 local communities (Eurostat GISCO LAU 2024, 2021 census population, © EuroGeographics,
  non-commercial use with attribution). The 332 municipalities are too coarse for finding a village.
- **Village centre:** the main GeoNames populated place inside the community (seat codes first, then population, then
  the name closest to the community's), else the polygon's representative point.
- **Name:** that place's Latin-script name, else the community name.
- **Province:** the NUTS-3 region (52; Eurostat GISCO 2024).
- **Zones:** one for all of Greece. TravelTime routes Greek ferries (Aegina → Athens 1 h 45 in the probe).
- **City tiers:**
  - 1: Athens and Thessaloniki;
  - 2: + regional and regional-unit seats (GeoNames PPLC, PPLA, PPLA2), the largest community of any NUTS-3 region without one, and communities over 100k;
  - 3: + communities over 50k.
- **Probe (Dec 2026):** TravelTime has trains, ferries and most intercity buses, but not every local bus (Delphi, Archanes: no route). More villages look cut off than really are, and the page says so.

## Maps (as approved)
| Map | Greece |
|---|---|
| Cities, internet, climate, setting | As for Spain |
| Airports, hospitals | Curated lists, researched |
| Housing | Empty unless a per-area €/m² source exists (regional Bank of Greece figures at most) |
| Incentives | National remote-worker tax break shown as a note; island-specific offers (reduced VAT islands) |
| Setting character | Traditional settlements (if the designation list is open) and listed monuments |
| Cross-border | Only real bus or train links (Florina → Bitola, Thessaloniki → Skopje / Sofia) |

Views: Mainland, Crete, Aegean, Ionian.

## As built (2026-12-03)
- **Network gaps were bigger than the probe suggested.** The Proastiakos and many KTEL intercity lines are missing
  (Mégara, Kiato, Thiva: no route to Athens; Serres, Drama, Kozani: none to Thessaloniki). 18 stations patch trips into
  Athens, Thessaloniki and Athens airport through the border-station machinery (`gr_crossborder.py`, all times
  "verify"). Village buses stay unpatched: about 1,100 of 6,141 communities (78% of people) reach a city within 3 h.
- **Village buses (revised 2026-12-03, "option 3"):** no KTEL publishes GTFS, and KTEL Heraklion-Lasithi's timetables give
  departures only. OpenStreetMap maps 1,159 Greek bus lines (630 serving two communities or more). `buslines.py` fills
  only the gaps: a community within 500 m of a line, with no measured time, is reached by shortest path through the
  lines from every measured community (walk 15.6 min/km, 15 min wait per boarding, ride 10 min + 1.5 min per
  straight-line km, calibrated on the 47 OSM lines tagged with a duration; median 10 min slower than TravelTime on
  1,018 rural pairs). Hatched, "via bus <line>", in cities, airports and hospitals. Tier-2 cities within 3 h: 1,158 →
  1,349 communities (78.8% → 80.4% of people). Mainland lines are rarely mapped, so the mainland gains little.
- **Cross-border:** none. No foreign link is useful within 3 h, and TravelTime has none.
- **Hospitals:** the Greek Wikipedia list (112 kept: 14 major, 92 public, 6 private), placed by article
  coordinates or Nominatim with a name and 25 km check; 25 at town level, 4 still unattached after nudging.
- **Airports:** 39 curated; 18 small island airports have no public transport in the data.
- **Housing (revised 2026-12-03):** buy only, from the official objective values (tax value per zone, 2021 decision
  ΦΕΚ Β' 2375/2021): median of the community's zones, labelled as a tax value below market prices. No rent source exists
  (Spitogatos publishes regional asking rents only, and sells its data).
- **Incentives:** ENFIA cut in small settlements, island VAT, relocation grant (11 border regional units). Art. 5C
  income tax break is nationwide, so it is not mapped.
- **Character:** 772 traditional settlements (731 located, 547 communities) and Wikidata monuments.
- **Regional hubs (revised 2026-12-03):** GeoNames codes only the old prefecture capitals as seats, so island towns that
  became regional-unit capitals in 2011 (Kos, Kalymnos, Naxos…) were missing. A regional unit (code[:2]) without a hub
  now gets its largest town as one, from 5,000 inhabitants: 9 more hubs.
