# How far is rural Spain from a city?

A map of every Spanish municipality coloured by how long it takes to reach the
nearest **main city by public transport**, taking the best connection of a weekday.

The question "what is a main city?" has no single answer, so the map lets you
switch between three definitions:

| Tier                              | Definition                                                                                                  | Why                                                                                                                   |
| --------------------------------- | ----------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| **Metros**                  | The 6 municipalities over 500k people: Madrid, Barcelona, València, Sevilla, Zaragoza, Málaga             | "How far from a big city?"                                                                                            |
| **Regional hubs** (default) | The 50 provincial capitals + Ceuta, Melilla, Mérida, Santiago de Compostela + every municipality over 100k | Where hospitals, universities, courts and administration are. Teruel (36k) counts because it serves a whole province. |
| **All urban**               | Regional hubs + every municipality over 50k                                                                 | 50k is the core-city threshold Eurostat uses for Functional Urban Areas                                               |

Tiers are nested, so a municipality's time can only drop as the definition widens.
Main-city municipalities themselves are shown in grey; everything else gets a colour.
Suburbs over 100k (Getafe, L'Hospitalet, Dos Hermanas...) remain destinations
but are labelled with their metro.

## How it works

```
data/es/municipalities_base.json   8,132 INE municipalities (codes, names, islands, centroids)
        │
        ▼  pipeline/build_places.py
        │    + INE table 29005 (latest padrón)      → population, >100k / >50k tiers
        │    + OpenStreetMap admin_centre nodes     → town-centre point per municipality
        ▼
data/places.json
        │
        ▼  pipeline/compute_times.py  (TravelTime /v4/time-filter)
        │    many-to-one searches per city: "arrive at city X next Tuesday at
        │    08:30 / 11:30 / 14:30 from every municipality in the same zone
        │    within 300 km", 2,000 origins per search, best time kept, capped at 3 h
        ▼
web/public/data/es/remoteness.json  → per municipality and tier: minutes + nearest city
web/public/data/es/remoteness.csv   → same, flat table for QGIS (see below)
        │
        ▼  web/ (Vite + TypeScript + MapLibre)
Docker image (nginx, static) → Coolify
```

Details worth knowing:

- **Zones.** Travel never crosses the sea: every island, Ceuta and Melilla are their own
  zone. Menorca, Formentera, La Gomera or El Hierro, for example, have no main city and
  read "3h+ / no service".
- **Origins are town centres,** not geometric centroids. Large municipalities like Lorca or
  Cáceres have centroids far out in the countryside, which would add a long walk.
  If OSM has no `admin_centre` for a municipality, the centroid is used.
- **Why several arrival times.** Rural lines may run two or three times a day. Benavente to Zamora
  has no trip arriving at 08:30 but a 97 min one arriving at 11:30, so the map keeps the best of the three.
  Edit `ARRIVAL_TIMES` in `pipeline/compute_times.py` to change this.
- **Why not the fast endpoint.** `/time-filter/fast` only has a generic "weekday morning" profile and missed
  many regional trips (La Rinconada to Sevilla, Avinyó to Barcelona). `pipeline/diagnose.py` compares both
  endpoints on known commuter trips; `--endpoint fast` is still available.
- **Known gaps.** Some local bus networks are absent from TravelTime's data (Alcantarilla to Murcia,
  Petrer to Elda come out unreachable on every endpoint).
- **Fallbacks.** If the INE download fails, the >100k list in `pipeline/cities.py` is used
  and "All urban" equals "Regional hubs".
- **Cost.** About 775 searches (~80 requests) per full run, ~7 min at the free-key pace of
  ~110 searches/min. Per-city results are cached in `.cache/times/<method>/`, so an interrupted
  run resumes where it stopped.

## Airports map

The same page has an **Airports** view (`#airports`): public transport time from each
municipality to the nearest airport, with the same method as the cities map (best of
08:30 / 11:30 / 14:30 Tuesday arrivals, 3 h cap, islands on their own).

| Category                   | Rule                                                                     |
| -------------------------- | ------------------------------------------------------------------------ |
| **Intercontinental** | at least one scheduled route longer than 4,000 km (Americas, Gulf, Asia) |
| **Europe** (default) | at least one scheduled route to another European country                 |
| **Any airport**      | any scheduled passenger flight, domestic included                        |

Categories are nested. Each airport has two of them: counting **year-round** routes only, or
also **seasonal** ones (summer-only, or winter-only in the Canaries). The page's
"Include seasonal routes" checkbox switches between them. Málaga, for example, is intercontinental
all year (Air Transat to Montréal); Bilbao and Palma only with seasonal routes (United to Newark).

The list lives in `pipeline/airports.py`, with the deciding route and its source in each note.
Tiers marked "verify" were set from incomplete schedule information (checked November 2026).
Airports with no scheduled flights (Teruel, Huesca, Ciudad Real, Burgos, Albacete) are listed
but excluded.

Details worth knowing:

- **Arrival points are the airport's bus/rail stop** from OpenStreetMap, not the terminal:
  TravelTime cannot attach a point inside a terminal to its walking network and returned every
  terminal as unreachable. Four stops still did not attach and were moved 300–600 m (noted per airport).
- **Foreign airports are in the list but never win.** Lisbon, Porto, Faro, Biarritz, Perpignan,
  Toulouse, Tarbes and Pau were included for border areas, but TravelTime has no cross-border buses or trains:
  no Spanish municipality reaches them (November 2026 check, `--only OPO,LIS,...`). Gibraltar works
  on foot from La Línea and San Roque.
- **Coverage gaps.** Murcia-Corvera, Lleida-Alguaire, Castellón, Salamanca, El Hierro, La Gomera and
  Melilla airports (and Tarbes and Pau across the border) are not reachable in TravelTime's data. Each
  airport's `reach` (municipalities that get there) is stored in `airports.json`; the page fades
  unreachable airports, leaves them out of the counts and names them in the tooltip of nearby places. Where an airport bus
  is missing, the time is mostly walking (Maó to Menorca airport: 86 min).
- **Timetables are a November weekday's.** Summer-only airport shuttles are not reflected, even
  with seasonal routes counted.

```bash
export TRAVELTIME_APP_ID=... TRAVELTIME_API_KEY=...
python3 pipeline/compute_airports.py --only OPO,MAD   # test a few airports, writes nothing
python3 pipeline/compute_airports.py                  # everything (~50 requests, a few minutes)
```

Output: `web/public/data/es/airports.json` and `airports.csv`. Per-airport results are cached in
`.cache/airports/`; delete an airport's file there after changing its coordinates.

## Internet map

The **Internet** view (`#internet`) answers "could I work remotely from here?" with the speeds people
actually measure: average download, upload and latency per municipality, for fixed broadband and
(with the checkbox) mobile.

- **Source:** Speedtest® by Ookla® Global Fixed and Mobile Network Performance Maps, CC BY-NC-SA 4.0.
  The internet data derived here is shared under the same licence.
  Ookla publishes ~600 m tiles per quarter, with average speeds and the number of tests and devices behind them.
- **Period:** the last 4 published quarters, pooled (currently 2025-Q4 to 2026-Q3).
- **Method:**
  - Each tile goes to the municipality containing its centre (point in polygon on the map's own
    boundaries, `pipeline/geo.py`).
  - Values are test-weighted means over all tiles and quarters.
  - A value is published only with at least **20 tests** over the 4 quarters and **5 devices within one
    quarter**; otherwise the municipality is grey ("not enough speed tests") and only the counts are given.
    Ookla counts devices per tile and quarter, so devices are summed over a municipality's tiles but not
    over quarters (one household testing every quarter is still one device). `*_devices` in the CSV is
    the busiest quarter's count.
- **Estimates for places without enough local tests:** the tests of every tile within **10 km** of the
  village's town centre are pooled, with the same evidence rule and weighting. Only tiles located in Spain
  count. No fixed-broadband estimate is made where official coverage says **fewer than 50%** of households
  can get 100 Mbps (e.g. Renieblas, 8 km from Soria: 0%), because the nearby tests then describe the next
  town. Estimates fill ~3,250 municipalities for fixed broadband and ~4,400 for mobile; they are drawn hatched (true colour,
  white diagonal lines) on the map and kept in separate `*_est_*` CSV columns. Measured values are never replaced.
- **Official coverage (every municipality):** the share of households that *can* get ≥ 100 Mbps, ≥ 1 Gbps
  and 5G, latest year (2025, situation at 30 June). Source: Ministerio para la Transformación Digital y de
  la Función Pública (SETID), "Cobertura de banda ancha en España 2021–2025" (municipal file, downloaded
  once into `.cache/internet/`). Shown in the tooltip and in `coverage_*_pct`; not used for colours.
  It is often the more telling figure for villages: ~700 municipalities have under half of households
  able to get 100 Mbps.
- **What it shows:** wherever there are enough tests, fixed internet is fast. Practically nobody lives where
  measured fixed upload is under 10 Mbps. The gap is evidence: most municipalities under 1,000 people
  have too few tests.
- **Limitations:**
  - Speed tests measure the plans people have, not what could be installed.
  - Tiles straddling a border count for one municipality.
  - The boundaries are simplified (~200 m), so some seafront tiles fall "in the sea" and are dropped
    (e.g. ~16% of Cádiz's tests). Snapping them to the nearest municipality would also pull in
    Portuguese or Gibraltar tiles, so they are left out.

```bash
pip install -r pipeline/requirements.txt          # DuckDB (Ookla Parquet on S3), openpyxl (coverage file)
python3 pipeline/compute_internet.py              # latest 4 quarters; no API key needed (~4 min)
python3 pipeline/compute_internet.py --quarters 2025-1,2025-2,2025-3,2025-4
```

Quarter extracts for Spain are cached in `.cache/internet/`.

## Hospitals map

The **Hospitals** view (`#hospitals`) answers "if I work remotely here and need a hospital, how far is it?",
with the same public transport method as the cities and airports maps.

| Category                   | Rule (Catálogo Nacional de Hospitales 2025, Ministerio de Sanidad)                                                                                                            |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Major**            | public general hospital with a cardiac cath lab (`HEM` > 0) and ≥ 100 beds                                                                                                  |
| **Public** (default) | public general hospital: run by a public body, or in the public network by agreement ("Red de utilización pública", "Concierto sustitutorio": e.g. Figueres, Olot, Palamós) |
| **Any**              | any general hospital, private clinics included                                                                                                                                 |

Specialised, long-stay, mental-health and other inpatient centres are left out. Currently 106 major,
321 public and 549 general hospitals.

- **Placing hospitals** (`pipeline/place_hospitals.py` → `data/es/hospitals.json`): the catalogue has addresses,
  not coordinates. Each hospital is matched by name to an OpenStreetMap hospital in the same municipality
  (Basque/Galician name forms handled); its arrival point is the nearest bus/rail stop within 400 m (TravelTime
  can't attach points inside a campus), else an entrance, else the OSM centre. Unmatched hospitals are placed
  from their address or postcode with Nominatim; `data/es/hospital_overrides.json` (keyed by CODCNH) fixes the rest
  by hand. `point_source` in `data/es/hospitals.json` says how each was placed.
- **Complexes:** the catalogue reports equipment once per hospital complex; its cath lab is assigned to the
  complex's largest site only. Formentera's 13-bed hospital reports a cath lab and is excluded from "major" by
  the 100-bed rule.
- **Points that don't attach** (`pipeline/nudge_hospitals.py`): hospitals nobody reaches are probed on rings of
  200/400/600 m from their own town; the first reachable point is kept as an exact override in
  `data/es/hospital_overrides.json` (16 hospitals moved). Positions already probed without success are recorded so
  they aren't probed again.
- **Coverage gaps:** 30 hospitals stay unreachable in TravelTime's data even after that, mostly where local
  buses are missing (e.g. Virgen de la Arrixaca in Murcia, Costa del Sol in Marbella, Ceuta's hospital).
  Places near them fall back to the next hospital; the list is in `hospitals.json` `params.notes` and on the page.
- **Hospital in town counts as close:** a municipality containing a hospital of the category gets 0 min to it
  ("in town"), even when TravelTime has no transit from the town centre to it (e.g. Marbella, Ceuta, Cuenca).
- **Caveat:** the catalogue doesn't say which private clinics have a 24 h emergency department.

```bash
python3 pipeline/place_hospitals.py      # catalogue + OSM + Nominatim -> data/es/hospitals.json (a few minutes)
python3 pipeline/compute_hospitals.py    # TravelTime, ~2,700 searches (~25 min), cached in .cache/hospitals/
python3 pipeline/nudge_hospitals.py      # move points of unreached hospitals, then run compute_hospitals.py again
```

## France (metropolitan)

The same four maps exist for metropolitan France (incl. Corsica): pick **France** at the top of the panel
(`#fr/cities`, `#fr/airports`, `#fr/internet`, `#fr/hospitals`).

**Each country is self-contained.** Everything a country reads and writes lives in its own folders:

```
data/es/  data/fr/                         inputs and curated lists (places.json, hospitals.json, overrides…)
web/public/data/es/  web/public/data/fr/   outputs: remoteness / airports / internet / hospitals .json .csv .csvt + boundaries
.cache/es/  .cache/fr/                     caches
```

Every pipeline takes `--country es|fr` (default `es`); Spain's outputs are checked to regenerate byte for byte.

| Map       | France specifics                                                                                                                                                                                                                                                                           |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Base      | ~34,700 communes from geo.api.gouv.fr (INSEE populations légales); origin = town hall (*mairie*); Etalab 2026 commune boundaries, simplified. Corsica is its own zone.                                                                                                                  |
| Cities    | 1 central communes of the 22 *métropoles* · 2 + every *préfecture* + communes > 100k · 3 + communes > 50k                                                                                                                                                                          |
| Airports  | `pipeline/countries/fr_airports.py`, same rules as Spain. Points snapped to the airport's stop (`place_airports.py`, `data/fr/airport_points.json`). Cross-border links (Geneva, Luxembourg…) are mostly missing from TravelTime; 10 regional airports have no transit in the data. |
| Internet  | Ookla as for Spain; official coverage from Arcep *Ma connexion internet* (share of premises ≥ 100 Mbps / 1 Gbps; no 5G per commune).                                                                                                                                                    |
| Hospitals | Only sites with a general emergency department (DREES SAE, table URGENCES2), positioned with FINESS coordinates (Lambert-93) and snapped to stops. 1 CHU/CHR · 2 public (incl. ESPIC, army hospitals) · 3 any. Search radius 150 km (300 km for CHU/CHR).                                |

```bash
python3 pipeline/build_places_fr.py                       # communes, city tiers, boundaries (npx mapshaper)
python3 pipeline/compute_times.py --country fr            # ~3,200 searches
python3 pipeline/compute_internet.py --country fr         # no API key
python3 pipeline/place_airports.py --country fr           # snap airports to stops (Overpass)
python3 pipeline/compute_airports.py --country fr
python3 pipeline/place_airports.py --country fr --nudge   # move points nobody reaches, then compute again
python3 pipeline/place_hospitals.py --country fr          # FINESS + SAE, snap to stops
python3 pipeline/compute_hospitals.py --country fr        # ~5,000 searches
python3 pipeline/nudge_hospitals.py --country fr          # then compute_hospitals again
```

## Greece

Every map also exists for Greece: pick **Greece** at the top of the panel (`#gr/cities`, `#gr/gems`…). Folders follow
the same pattern (`data/gr/`, `web/public/data/gr/`, `.cache/gr/`); arrival times are local (Europe/Athens).

| Map              | Greece specifics                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Base             | The 6,141 local communities (Eurostat GISCO LAU 2024, 2021 census population; Mount Athos left out). Village centre and Latin name from GeoNames (seat first, then population); province = NUTS-3. One zone: TravelTime routes the ferries. Cities: 1 Athens, Thessaloniki · 2 + regional and prefecture seats, the main town (5,000+) of every regional unit without one (Kos, Kalymnos, Naxos, Mykonos, Paros…), communities > 100k · 3 + > 50k.                                                                                                                                                                                                                                                              |
| Cities, airports | **TravelTime misses much of the Greek network** (Dec 2026 probe): the Proastiakos suburban rail and many KTEL intercity and village buses. Trips into Athens, Thessaloniki and Athens airport are also estimated through 18 stations of those lines (`pipeline/countries/gr_crossborder.py`, same machinery as border stations, hatched). Village buses are estimated along the bus lines mapped in OpenStreetMap (`pipeline/buslines.py`, cities, airports and hospitals): a place with no measured time gets walk to the line + 15 min wait + 10 min + 1.5 min per km (calibrated on the 47 Greek OSM lines that carry a timetabled duration; about 10 min slower than TravelTime where both exist), hatched and named "via bus …". This brings 191 more communities within 3 h of a regional city (Kritsá, Eloúnda, Mália, Ístro to Agios Nikolaos), mostly on Crete and the islands; much of the mainland has no mapped lines and still looks more cut off than it is. Airports: `countries/gr_airports.py` (39; most island airports are international in summer only); 18 small island airports have no bus at all in the data. |
| Internet         | Ookla only: Greece publishes no open coverage per community.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| Hospitals        | `pipeline/hospitals_gr.py`: the Greek Wikipedia list of hospitals (no open register with coordinates), placed from article coordinates, else Nominatim (name and town checked), else the town. 1 university and main referral hospitals · 2 ESY general hospitals · 3 + private general clinics. Specialised and military hospitals left out.                                                                                                                                                                                                                                                                 |
| Housing          | Buy only: the official objective values (tax value per zone, 2021), median per community. No rent figures exist. |
| Incentives       | `countries/gr_incentives.py`: ENFIA (property tax) −50% in 2026 and abolished from 2027 for main homes in settlements up to 1,500 inhabitants (1,700 in Western Macedonia and Evros; not mainland Attica) · VAT 30% lower on North Aegean and Dodecanese islands up to 20,000 inhabitants and Samothraki · €10,000 relocation grant in 11 border regional units. The nationwide 50% income-tax break for new residents (art. 5C) is not mapped.                                                                                                                                                             |
| Setting          | Nature and relief as elsewhere. Character: the designated traditional settlements of the Greek Wikipedia list (772, located through each article) and Wikidata monuments (protected buildings, archaeological sites, ancient monuments).                                                                                                                                                                                                                                                                                                                                                                          |

```bash
python3 pipeline/build_places_gr.py                       # communities, tiers, boundaries (npx mapshaper)
python3 pipeline/compute_times.py --country gr            # ~100 searches (78 cities + 18 stations)
python3 pipeline/compute_internet.py --country gr
python3 pipeline/compute_climate.py --country gr          # ~/.cdsapirc
python3 pipeline/compute_setting.py --country gr
python3 pipeline/compute_airports.py --country gr
python3 pipeline/place_airports.py --country gr --nudge   # then compute_airports again
python3 pipeline/place_hospitals.py --country gr          # Wikipedia list + Nominatim
python3 pipeline/compute_hospitals.py --country gr
python3 pipeline/nudge_hospitals.py --country gr          # then compute_hospitals again
python3 pipeline/compute_incentives.py --country gr
```

## Housing map

Rent and purchase prices per m² per municipality (`pipeline/compute_housing.py --country es|fr|gr`, no API key):

|        | Rent (per month)                                                                                                | Buy                                                                                                                                                                   |
| ------ | --------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Spain  | SERPAVI (Ministry of Housing): median of declared leases, houses and flats, latest of 2022–2024 (≥ 10 leases) | Coarse: Ministry appraisal value for towns over 25,000, the province average elsewhere (no open per-village sale prices; the notaries' portal forbids redistribution) |
| France | ANIL "carte des loyers" 2025: advertised rents incl. charges; area-model predictions are marked                 | DVF statistics (Etalab): median €/m² of sales over 5 years (≥ 5 sales). None in Alsace-Moselle                                                                     |
| Greece | None (no rent figures per area are published)                                                                   | Objective values: the state's tax value per m² of every zone (decision 57732 ΕΞ 2021, ΦΕΚ Β' 2375/2021, in force since 2022), median of the community's zones. Tax values, below market prices: they rank places |

A municipality without its own figure gets the count-weighted mean of those within 10 km, marked "nearby". Every
figure carries its scope (own / nearby / province / area); anything but "own" is hatched on the map. Rents are not
comparable between the countries (declared leases vs listings with charges), so the colour bins are per country.
`housing.csv`: `rent_house`, `rent_flat`, `buy_house`, `buy_flat` (€/m²), `*_source` (own, nearby, province, area)
and `*_n` (leases, listings, sales or zones behind the figure).

Greece: `pipeline/housing_gr.py` downloads the decision (a 4,614-page PDF, 62 MB), reads its Annex A with
`pdftotext -layout` (poppler) and matches each zone row to a community: by name within the regional unit, the
municipality telling namesakes apart; city districts go to the city. 13,724 of the 13,808 zones match, giving
5,663 communities their own value (97% of people); 464 more are estimated from communities within 10 km (many
villages entered the system only in 2025). The colour steps are Greece's own (€450–1,000), because tax values sit
well below Spanish and French prices.

## Climate map

`pipeline/compute_climate.py --country es|fr` downloads five indicators from the Copernicus
[Climate indicators for Europe](https://cds.climate.copernicus.eu/datasets/sis-ecde-climate-indicators) (ERA5
reanalysis, 0.25° grid: hot days ≥ 35 °C, tropical nights, frost days per year; monthly mean daily highs and lows),
averages 2015–2024 and samples the cell at each town centre. It needs a free CDS account: accept the dataset licence
on its page and put the API token in `~/.cdsapirc` (`url: https://cds.climate.copernicus.eu/api`, `key: <token>`).
The downloads take seconds (pre-computed files; an earlier ERA5-Land daily approach queued for hours).

`climate.csv`: `hot_days`, `hot_nights`, `frost_days` per year, `july_high_c`, `january_low_c`. A 25 km grid smooths
mountains and valleys; coastal cells partly over the sea keep nights warmer. Contains modified Copernicus Climate
Change Service information (CC BY 4.0).

## Incentives map

`pipeline/compute_incentives.py --country es|fr` lists the offers in `pipeline/countries/{es,fr}_incentives.py`
(each with kind, amount, conditions, age limit, validity and source) and which municipalities they cover:

- **Spain, tax breaks:** regional income-tax deductions tied to the municipality, 2025 tax year, from the tax
  agency's *Manual práctico de Renta 2025, Parte 2* and the official lists it links (Aragón Rango X, Asturias
  concejos, Castilla-La Mancha zones, La Rioja's annex), Valencia's depopulation fund (open data), Cantabria's Orden
  PRE/1/2025; population thresholds use the current INE population.
- **Spain, grants:** Extremadura's digital-nomad grant and the national under-35 home-purchase grant (Real Decreto
  326/2026).
- **France, business:** FRR / FRR+ communes (ministry list of 10 July 2025): no profit tax for 5 years for a new
  business or freelance activity.

The PDFs are read with `pdftotext` (poppler). `incentives.csv`: `n_tax`, `n_grant`, `n_business` and the offer ids.
Offers change every year: re-check the sources before relying on them.

## Setting map (green and picturesque)

`pipeline/compute_setting.py --country es|fr` (no account; `rasterio` reads the cloud-optimised rasters remotely, tile by
tile, so nothing large is stored; each stage is cached in `.cache/<cc>/setting/stage_*.json`):

- **Nature**: *wild nature* = % of the land within 3 km (water left out) that is forest, shrubland, grassland, wetland,
  bare rock or snow (ESA WorldCover 2021, CC BY 4.0, read at 80 m from the 10 m tiles); *countryside* = % of the land
  that isn't built-up, farmland included; water % as a share of everything. **July greenness** (optional): mean NDVI
  within 3 km of the MODIS 500 m 16-day composites overlapping July 2021–2025 (NASA, via the Microsoft Planetary Computer).
- **Setting**: relief = highest minus lowest point within 5 km, and the village's elevation (Copernicus DEM GLO-90).
- **Character**: Spain: Los Pueblos más Bonitos de España (the association's list), conjuntos históricos and Bienes de
  Interés Cultural from Wikidata (CC0); France: Plus Beaux Villages de France, Petites Cités de Caractère (2023), sites
  patrimoniaux remarquables (AC4 easements of the Géoportail de l'Urbanisme) and monuments historiques (Mérimée).

`setting.csv`: `wild_nature_pct`, `countryside_pct`, `water_pct`, `built_pct`, `ndvi_july`, `relief_m`, `elevation_m`, `label`
(`pmb`, `pbvf`, `pcc`), `historic_centre`, `listed_buildings`. Flower towns (Villes et Villages Fleuris) are left out:
the only national open list (2022) holds 404 of the 4,000+ labelled communes.

## Cities and airports across the border

A town near the border often uses the city or airport on the other side (Hendaye → San Sebastián, Annemasse →
Geneva, Tui → Viana do Castelo). TravelTime has almost no cross-border public transport (Nov 2026 probe: from Spain
no station across the border is reachable, not even Hendaye on foot from Irun; from France only Monaco works well),
so foreign destinations are reached through **border stations** ("gateways"):

- each gateway is a home-side stop with a scheduled cross-border service, computed like any destination
  (origins within 250 km);
- a hop adds the scheduled ride from the gateway to the foreign city's main station or the airport, plus 10 min to
  change (`pipeline/crossborder.py`);
- the estimate counts only where it beats the measured time and stays within 3 hours. On the cities map, a border
  station inside a home city that already counts at that category is not used (the trip passes through that city). Foreign cities are also measured
  directly within 60 km, for the few links TravelTime has.

Gateways, foreign cities (with tiers by each country's rule) and hops live in
`pipeline/countries/{es,fr}_crossborder.py`; "verify" marks ride times taken from general knowledge of the line
rather than a timetable checked in November 2026. Gateway results are cached without a position check: after
moving a gateway, delete its `GW:<id>.json` in `.cache/<cc>/times/…`. Estimated times are hatched on the map, say "via <station></station>" in
the tooltip, and fill the `*_via` columns of the CSVs. Gateway results share the cities cache, so
`compute_airports.py` reuses them.

## Using the data in QGIS

Both datasets come as a flat CSV, one row per municipality, next to the JSON:

- `web/public/data/es/remoteness.csv`: `t1_min`..`t3_min` minutes to the nearest metro / regional hub /
  urban area, `t*_city` its INE code.
- `web/public/data/es/airports.csv`: `y1_min`..`y3_min` (year-round) and `s1_min`..`s3_min` (with seasonal
  routes) minutes to the nearest intercontinental / Europe / any airport, `*_airport` its IATA code.
- `web/public/data/es/hospitals.csv`: `t1_min`..`t3_min` minutes to the nearest major / public / any hospital,
  `t*_hospital` its catalogue code (CODCNH, see `data/es/hospitals.json`).
- `web/public/data/es/internet.csv`: `fixed_down_mbps`, `fixed_up_mbps`, `fixed_latency_ms`, `fixed_tests`,
  `fixed_devices` and the same for `mobile_*` (measured; empty = not enough local tests), then
  `fixed_est_*` / `mobile_est_*` (estimated from tests within 10 km, only where there is no measured value)
  and `coverage_100mbps_pct`, `coverage_1gbps_pct`, `coverage_5g_pct` (official 2025 coverage).

Empty cells in the first two mean over 3 hours or no airport/city reachable. A filled `*_via` column (cities: `t1_via`..`t3_via`, airports: `y1_via`..`s3_via`) names the border station a time goes through: that time is an estimate and the destination code is foreign (`PT:porto`, or an IATA code). Load the CSV as a delimited text layer
without geometry and join it on `code` to a municipalities layer whose INE code is a 5-digit text field
(for example `web/public/data/es/municipalities.topo.json`, whose feature ids are those codes). The `.csvt` file next to each
CSV makes QGIS read `code` as text, so `01001` keeps its leading zero.
`python3 pipeline/compute_times.py --csv-only` rebuilds the cities CSV from the JSON without API calls.

## Running it

### Hosting on Coolify

The repo root has a `Dockerfile`: it builds `web/` with Node and serves the static
result with nginx (`nginx.conf`: gzip, long cache on hashed assets, data revalidated on every load).

1. Coolify → New resource → Public/GitHub repository → `yannklein/spain-remoteness`, branch `main`.
2. Build pack: **Dockerfile**. Ports exposes: **80**. No environment variables needed.
3. Set the domain and keep **auto deploy** on, so every data commit redeploys.

### Computing the data (GitHub Actions)

1. Add repo secrets `TRAVELTIME_APP_ID` and `TRAVELTIME_API_KEY`
   (Settings → Secrets and variables → Actions).
2. Actions → **Compute travel times** → Run workflow. Put `5` in *limit* first for a smoke test
   (it prints a sample and does not commit), then run it with *limit* empty.
3. The workflow commits `web/public/data/es/remoteness.json`; Coolify picks up the push and redeploys.

The compute workflow also runs quarterly, since timetables change.

### Locally

```bash
python3 pipeline/build_places.py            # needs internet (INE + Overpass)
export TRAVELTIME_APP_ID=... TRAVELTIME_API_KEY=...
python3 pipeline/compute_times.py --limit 5 # smoke test
python3 pipeline/compute_times.py           # everything
python3 -m pytest -q pipeline/tests         # tests use a mocked API

cd web && npm install && npm run dev
```

## Sources & licences

- Municipality boundaries: IGN / CNIG via [es-atlas](https://github.com/martgnz/es-atlas) (MIT)
- Municipality list and island mapping: [spanish-cities-info](https://www.npmjs.com/package/spanish-cities-info) (ISC), verified against INE
- Population: INE, *Cifras oficiales de población de los municipios españoles* (table 29005)
- Town centres: © OpenStreetMap contributors (ODbL)
- Travel times: [TravelTime API](https://traveltime.com)
- Internet speeds: [Speedtest® by Ookla® Global Fixed and Mobile Network Performance Maps](https://github.com/teamookla/ookla-open-data) (CC BY-NC-SA 4.0)
- Hospitals: Ministerio de Sanidad, [Catálogo Nacional de Hospitales](https://www.sanidad.gob.es/estadEstudios/estadisticas/sisInfSanSNS/ofertaRecursos/hospitales/home.htm) (2025); hospital positions © OpenStreetMap contributors (ODbL) and Nominatim
- Broadband coverage: Ministerio para la Transformación Digital y de la Función Pública (SETID), [Información de cobertura](https://digital.gob.es/telecomunicaciones-infraestructuras-digitales/areas-interes/banda-ancha/informacion-cobertura)
- France: communes and populations © INSEE via [geo.api.gouv.fr](https://geo.api.gouv.fr); boundaries © IGN / Etalab [contours administratifs](https://etalab-datasets.geo.data.gouv.fr/contours-administratifs/); hospitals: FINESS (Ministère de la Santé) and [DREES SAE](https://data.drees.solidarites-sante.gouv.fr); internet coverage © [Arcep](https://data.arcep.fr) Ma connexion internet
- Greece: communities and populations © EuroGeographics (Eurostat GISCO LAU 2024, ELSTAT census 2021); places © [GeoNames](https://www.geonames.org) (CC BY 4.0); hospitals and traditional settlements from the Greek Wikipedia (CC BY-SA); hospital positions © OpenStreetMap contributors via Nominatim; monuments © Wikidata (CC0)
- Basemap: [OpenFreeMap](https://openfreemap.org) Positron
