"""Curated airports of Greece (same rules as Spain's and France's lists).

Tier 1  Intercontinental: at least one scheduled route longer than 4,000 km.
Tier 2  Europe: at least one scheduled route to another European country.
Tier 3  Any airport: any scheduled passenger flight (mostly Athens, often public-service routes).
tier_year counts routes operated in both IATA seasons; tier_summer also counts summer-only ones:
most island airports are international in summer only.

No foreign airport is listed: TravelTime has no cross-border public transport for Greece, and
Sofia, Skopje and Tirana are beyond 3 hours from almost everywhere by bus. TravelTime does route
the ferries, so island villages reach their island's airport, or one on the mainland, by sea.

Coordinates are approximate terminal points; compute_airports' pre-check and the stop/nudge step
move them where TravelTime can't attach (see README). Routes checked December 2026 from airport
and airline announcements and press; Ryanair suspended its winter 2026-27 flying from
Thessaloniki, Chania and Heraklion and cut other Greek winter routes. "verify" marks a tier set
from incomplete evidence.
"""

# iata, name, country, lat, lng, tier_year, tier_summer, zone, note
AIRPORTS = [
    # --- mainland -------------------------------------------------------
    ("ATH", "Athens Eleftherios Venizelos", "GR", 37.9364, 23.9445, 1, 1, "mainland", "year: Emirates Newark, Scoot Singapore"),
    ("SKG", "Thessaloniki Makedonia", "GR", 40.5197, 22.9709, 2, 2, "mainland", "year: Aegean and network carriers to Europe"),
    ("KLX", "Kalamata", "GR", 37.0683, 22.0255, 3, 2, "mainland", "year: Athens/Thessaloniki (verify); summer: Europe"),
    ("KVA", "Kavala Alexander the Great", "GR", 40.9133, 24.6192, 3, 2, "mainland", "year: Athens; summer: Europe (verify winter)"),
    ("PVK", "Aktion (Preveza/Lefkada)", "GR", 38.9255, 20.7653, 3, 2, "mainland", "year: Athens (verify); summer: Europe"),
    ("VOL", "Volos Nea Anchialos", "GR", 39.2196, 22.7943, None, 2, "mainland", "summer: Europe, Tel Aviv (verify)"),
    ("GPA", "Araxos (Patras)", "GR", 38.1511, 21.4256, None, 2, "mainland", "summer charters (verify)"),
    ("IOA", "Ioannina", "GR", 39.6964, 20.8225, 3, 3, "mainland", "year: Athens"),
    ("AXD", "Alexandroupoli", "GR", 40.8559, 25.9563, 3, 3, "mainland", "year: Athens"),
    ("KZI", "Kozani", "GR", 40.2861, 21.8408, 3, 3, "mainland", "year: public-service route (verify)"),
    ("KSO", "Kastoria", "GR", 40.4463, 21.2822, 3, 3, "mainland", "year: public-service route (verify)"),
    # --- Crete ------------------------------------------------------------
    ("HER", "Heraklion Nikos Kazantzakis", "GR", 35.3397, 25.1803, 2, 2, "mainland", "year: Aegean to Europe/Cyprus (verify winter)"),
    ("CHQ", "Chania Ioannis Daskalogiannis", "GR", 35.5317, 24.1497, 3, 2, "mainland", "year: Athens/Thessaloniki; Ryanair winter suspended 2026-27"),
    ("JSH", "Sitia", "GR", 35.2161, 26.1013, 3, 3, "mainland", "year: Athens (verify)"),
    # --- Ionian islands ---------------------------------------------------
    ("CFU", "Corfu Ioannis Kapodistrias", "GR", 39.6019, 19.9117, 2, 2, "mainland", "year: UK winter routes (verify)"),
    ("EFL", "Kefalonia", "GR", 38.1201, 20.5005, 3, 2, "mainland", "year: Athens; summer: Europe"),
    ("ZTH", "Zakynthos Dionysios Solomos", "GR", 37.7509, 20.8843, 3, 2, "mainland", "year: Athens; summer: Europe"),
    # --- Dodecanese -------------------------------------------------------
    ("RHO", "Rhodes Diagoras", "GR", 36.4054, 28.0862, 3, 2, "mainland", "year: Athens; summer: Europe (verify winter)"),
    ("KGS", "Kos Hippocrates", "GR", 36.7933, 27.0917, 3, 2, "mainland", "year: Athens; summer: Europe"),
    ("AOK", "Karpathos", "GR", 35.4214, 27.1460, 3, 2, "mainland", "year: Athens/Rhodes; summer: Europe"),
    ("LRS", "Leros", "GR", 37.1849, 26.8003, 3, 3, "mainland", "year: Athens"),
    ("JKL", "Kalymnos", "GR", 36.9633, 26.9406, 3, 3, "mainland", "year: Athens (verify)"),
    ("JTY", "Astypalaia", "GR", 36.5799, 26.3758, 3, 3, "mainland", "year: public-service route"),
    ("KSJ", "Kasos", "GR", 35.4214, 26.9100, 3, 3, "mainland", "year: public-service route"),
    ("KZS", "Kastellorizo", "GR", 36.1417, 29.5764, 3, 3, "mainland", "year: Rhodes"),
    # --- Cyclades ---------------------------------------------------------
    ("JTR", "Santorini (Thira)", "GR", 36.3992, 25.4793, 3, 2, "mainland", "year: Athens; summer: Europe"),
    ("JMK", "Mykonos", "GR", 37.4351, 25.3481, 3, 2, "mainland", "year: Athens; summer: Europe"),
    ("PAS", "Paros", "GR", 37.0103, 25.1281, 3, 3, "mainland", "year: Athens"),
    ("JNX", "Naxos", "GR", 37.0811, 25.3681, 3, 3, "mainland", "year: Athens"),
    ("MLO", "Milos", "GR", 36.6969, 24.4769, 3, 3, "mainland", "year: Athens"),
    ("JSY", "Syros", "GR", 37.4228, 24.9509, 3, 3, "mainland", "year: Athens"),
    # --- North and East Aegean, Sporades, Kythira -------------------------
    ("MJT", "Mytilene (Lesvos)", "GR", 39.0567, 26.5983, 3, 2, "mainland", "year: Athens/Thessaloniki; summer: Europe"),
    ("JKH", "Chios", "GR", 38.3432, 26.1406, 3, 3, "mainland", "year: Athens"),
    ("SMI", "Samos", "GR", 37.6900, 26.9117, 3, 2, "mainland", "year: Athens; summer: Europe"),
    ("LXS", "Lemnos", "GR", 39.9171, 25.2363, 3, 3, "mainland", "year: Athens"),
    ("JIK", "Ikaria", "GR", 37.6827, 26.3471, 3, 3, "mainland", "year: Athens"),
    ("JSI", "Skiathos", "GR", 39.1771, 23.5037, 3, 2, "mainland", "year: Athens (verify); summer: Europe"),
    ("SKU", "Skyros", "GR", 38.9676, 24.4872, 3, 3, "mainland", "year: public-service route"),
    ("KIT", "Kythira", "GR", 36.2742, 23.0170, 3, 3, "mainland", "year: Athens"),
]

FIELDS = ("iata", "name", "country", "lat", "lng", "tier_year", "tier_summer", "zone", "note")

NOTES = [
    "Ferries count as public transport: island villages reach their island's airport, or one across the water, by "
    "boat where TravelTime has the sailing. Winter sailings are fewer than summer ones.",
    "Most island airports are international in summer only; year-round they connect to Athens, often on "
    "public-service routes. Ryanair suspended its winter 2026-27 flying from Thessaloniki, Chania and Heraklion.",
    "No foreign airport is listed: there is no cross-border public transport in TravelTime's data for Greece.",
]

BORDER_CHECKS = []


def destinations():
    out = []
    for a in AIRPORTS:
        d = dict(zip(FIELDS, a))
        if d["tier_year"] is None and d["tier_summer"] is None:
            continue
        d["code"] = "AIR:" + d["iata"]
        out.append(d)
    return out
