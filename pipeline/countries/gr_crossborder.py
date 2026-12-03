"""Greece: rail and bus lines missing from TravelTime's data, patched through stations ("gateways").

Greece has no useful cross-border public transport, but a December 2026 probe showed TravelTime
missing much of the domestic network: the Proastiakos suburban rail (Mégara, Kiato, Thiva and Oinoi
get no route to Athens) and many KTEL intercity buses (Argos, Tripoli and Loutraki to Athens; Serres,
Drama, Kozani and Naousa to Thessaloniki). The metro, city buses and ferries are there.

The cross-border machinery (pipeline/crossborder.py) handles this: TravelTime measures the trip to the
station, and a hop adds the scheduled ride to the city centre or the airport plus 10 min to change. Ride
times are the fastest regular weekday service, including the last metro or city-bus leg from the
terminus to the centre (Athens: Larissa station or the Kifissos/Liosion bus stations; Thessaloniki:
the Makedonia bus station). "verify" marks a time taken from general knowledge of the line or from
timetables older than 2026. Only links into Athens, Thessaloniki and Athens airport are patched: buses
from villages to their own regional capital stay as TravelTime has them.
"""

ATHENS, THESSALONIKI = "45010000", "07010100"

GATEWAYS = {
    # Proastiakos and regional trains into Athens
    "megara": ("Mégara station", 37.9989, 23.3523),
    "korinthos": ("Corinth station", 37.9227, 22.9300),
    "kiato": ("Kiato station", 38.0108, 22.7468),
    "oinoi": ("Oinoi station", 38.3086, 23.6922),
    "thiva": ("Thiva station", 38.3207, 23.3194),
    "chalkida": ("Chalkida station", 38.4626, 23.5948),
    "livadeia": ("Livadeia station", 38.4227, 22.8901),
    # KTEL buses into Athens
    "lavrio": ("Lavrio bus stop (KTEL Attikis)", 37.7145, 24.0565),
    "loutraki": ("Loutraki bus station", 37.9770, 22.9770),
    "argos": ("Argos bus station (KTEL Argolidas)", 37.6326, 22.7275),
    "nafplio": ("Nafplio bus station (KTEL Argolidas)", 37.5650, 22.8020),
    "tripoli": ("Tripoli bus station (KTEL Arkadias)", 37.5120, 22.3770),
    # KTEL buses into Thessaloniki
    "serres": ("Serres bus station", 41.0750, 23.5550),
    "drama": ("Drama bus station", 41.1480, 24.1440),
    "kavala": ("Kavala bus station", 40.9370, 24.4120),
    "veria": ("Veria bus station", 40.5230, 22.2010),
    "naousa": ("Naousa bus station", 40.6290, 22.0680),
    "kozani": ("Kozani bus station", 40.3000, 21.7880),
}

FOREIGN_CITIES = {}

# (gateway, destination code, ride minutes, service, source)
HOPS = [
    ("megara", ATHENS, 55, "Proastiakos to Larissa station + metro", "verify"),
    ("megara", "AIR:ATH", 75, "Proastiakos Kiato-Airport line", "verify"),
    ("korinthos", ATHENS, 75, "Proastiakos to Larissa station + metro", "verify"),
    ("korinthos", "AIR:ATH", 95, "Proastiakos Kiato-Airport line", "verify"),
    ("kiato", ATHENS, 100, "Proastiakos to Larissa station + metro", "verify"),
    ("kiato", "AIR:ATH", 115, "Proastiakos Kiato-Airport line", "verify"),
    ("oinoi", ATHENS, 65, "Proastiakos Chalkida line + metro", "verify"),
    ("thiva", ATHENS, 80, "regional train to Larissa station + metro", "verify"),
    ("chalkida", ATHENS, 90, "Proastiakos (78 min) + metro", "Wikipedia route table, 2022"),
    ("chalkida", "AIR:ATH", 105, "Proastiakos, change at SKA", "verify"),
    ("livadeia", ATHENS, 105, "regional train + metro", "verify"),
    ("lavrio", ATHENS, 100, "KTEL Attikis to Pedion Areos", "verify"),
    ("loutraki", ATHENS, 105, "KTEL to Kifissos + city bus", "verify"),
    ("argos", ATHENS, 135, "KTEL Argolidas to Kifissos + city bus", "verify"),
    ("nafplio", ATHENS, 160, "KTEL Argolidas to Kifissos + city bus", "verify"),
    ("tripoli", ATHENS, 145, "KTEL Arkadias to Kifissos + city bus", "verify"),
    ("serres", THESSALONIKI, 95, "KTEL Serron + city bus", "verify"),
    ("drama", THESSALONIKI, 140, "KTEL Dramas + city bus", "verify"),
    ("kavala", THESSALONIKI, 145, "KTEL Kavalas + city bus", "verify"),
    ("veria", THESSALONIKI, 90, "KTEL Imathias + city bus", "verify"),
    ("naousa", THESSALONIKI, 110, "KTEL Imathias + city bus", "verify"),
    ("kozani", THESSALONIKI, 130, "KTEL Kozanis + city bus", "verify"),
]

NOTE = ("TravelTime's data misses much of Greece's rail and intercity bus network (the Proastiakos suburban "
        "rail, many KTEL lines). Trips into Athens, Thessaloniki and Athens airport are also estimated through "
        "the main stations of those lines (time to the station + the scheduled ride + 10 min to change); those "
        "times are estimates. Local buses to the regional capitals are not patched: times there can be "
        "pessimistic, or missing.")
