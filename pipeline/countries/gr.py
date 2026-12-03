"""Greece: what differs from Spain and France.

Units are the 6,142 local communities (Eurostat LAU codes, 8 digits as strings, e.g. "05030403").
One zone for the whole country: TravelTime routes Greek ferries.
"""

NAME = "Greece"
BBOX = (19.3, 34.7, 29.7, 41.8)
VIEWS = {"mainland": [[19.3, 36.2], [26.7, 41.8]], "crete": [[23.4, 34.8], [26.4, 35.7]],
         "aegean": [[23.0, 35.3], [29.7, 40.5]], "ionian": [[19.3, 36.6], [21.3, 39.9]]}
TIER1 = {"Athens": (37.9838, 23.7275), "Thessaloniki": (40.6401, 22.9444)}   # located in their community


def zone_of(_code):
    return "mainland"
