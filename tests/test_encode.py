import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from encode import encode, parse_height  # noqa: E402

assert parse_height("2.1") == 210
assert parse_height("2,3 m") == 230
assert parse_height("210 cm") == 210
assert parse_height("6'6\"") == 198
assert parse_height("none") == -1
assert parse_height("abc") is None

assert encode({"amenity": "parking"}, 50.93, 5.338) == [5093000, 533800, 0]
assert encode({"amenity": "parking", "access": "private"}, 50.9, 5.3) is None
assert encode({"amenity": "parking", "parking": "underground", "maxheight": "1.9"}, 50.9, 5.3) == [5090000, 530000, 1, 190]
assert encode({"tourism": "caravan_site", "name": "Camperplaats Kanaal", "fee": "no"}, 51.2, 3.2) == [5120000, 320000, 2, None, "Camperplaats Kanaal", 0, 32]
assert encode({"barrier": "height_restrictor", "maxheight": "2.1"}, 51.2, 3.2) == [5120000, 320000, 3, 210]
assert encode({"barrier": "height_restrictor"}, 51.2, 3.2) is None
assert encode({"amenity": "parking", "motorhome": "no", "capacity": "40"}, 51.0, 4.0) == [5100000, 400000, 0, None, "", 40, 2]
assert encode({"amenity": "parking", "maxheight": "none"}, 51.0, 4.0) == [5100000, 400000, 0, -1]

with tempfile.TemporaryDirectory() as d:
    os.makedirs(os.path.join(d, "parts"))
    a = [[5093000, 533800, 0], [5093500, 534000, 3, 210]]
    b = [[5093000, 533800, 0], [5199999, 399999, 2]]
    for n, rows in (("belgium", a), ("netherlands", b)):
        with open(os.path.join(d, "parts", n + ".json"), "w") as fh:
            json.dump(rows, fh)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "..", "scripts", "make_tiles.py"),
                    os.path.join(d, "parts"), os.path.join(d, "site")], check=True)
    meta = json.load(open(os.path.join(d, "site", "index.json")))
    assert meta["rows"] == 3, meta
    assert meta["index"] == {"509": [53], "519": [39]}, meta["index"]
    t = json.load(open(os.path.join(d, "site", "t", "509", "53.json")))
    assert len(t) == 2, t
print("alle tests geslaagd")

# naam valt terug op andere tags
assert encode({"amenity": "parking", "official_name": "Parking Kolonel Dusart"}, 50.9, 5.3)[4] == "Parking Kolonel Dusart"
assert encode({"amenity": "parking", "addr:street": "Kempische Steenweg", "addr:housenumber": "12"}, 50.9, 5.3)[4] == "Kempische Steenweg 12"
assert encode({"amenity": "parking", "ref": "P3"}, 50.9, 5.3)[4] == "Parking P3"
print("naam-fallback geslaagd")

# extra soorten
assert encode({"tourism": "camp_site", "name": "Camping De Kempen"}, 51.0, 5.0)[2:5] == [4, None, "Camping De Kempen"]
assert encode({"amenity": "sanitary_dump_station"}, 51.0, 5.0)[2] == 5
assert encode({"amenity": "water_point"}, 51.0, 5.0)[2] == 6
assert encode({"highway": "rest_area", "name": "Aire de Wanlin"}, 51.0, 5.0)[2] == 7
assert encode({"amenity": "charging_station", "operator": "Allego"}, 51.0, 5.0)[4] == "Allego"
assert encode({"amenity": "charging_station", "access": "private"}, 51.0, 5.0) is None
assert encode({"tourism": "caravan_site", "sanitary_dump_station": "yes", "drinking_water": "yes"}, 51.0, 5.0)[6] == 128 | 256
print("extra soorten geslaagd")
