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
# balken zijn geen losse rijen meer: ze zitten in de hoogte van hun parking
assert encode({"barrier": "height_restrictor", "maxheight": "2.1"}, 51.2, 3.2) is None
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

# --- koppeling balken/toegangswegen aan parkings ---
from encode import restriction_point, way_height  # noqa: E402
from geo import PointIndex, match  # noqa: E402

assert restriction_point({"barrier": "height_restrictor"}) == (True, None)
assert restriction_point({"barrier": "height_restrictor", "maxheight": "2"}) == (True, 200)
assert restriction_point({"barrier": "height_restrictor", "maxheight": "none"}) == (False, None)
assert restriction_point({"amenity": "parking_entrance"}) == (False, None)
assert way_height({"highway": "service", "maxheight": "2.2"}) == 220
assert way_height({"highway": "service", "maxheight": "default"}) is None
assert way_height({"amenity": "parking", "maxheight": "2"}) is None

# grote parking van ± 200 x 150 m; middelpunt (44.7500, 1.8100)
sq = [(44.7493, 1.8088), (44.7493, 1.8112), (44.7507, 1.8112), (44.7507, 1.8088), (44.7493, 1.8088)]
idx = PointIndex()
idx.add(44.7500, 1.8088, None, "b")        # balk zonder hoogte op de rand, ± 95 m van het midden
assert match(idx, 44.75, 1.81, [sq]) == (None, True)
assert match(idx, 44.75, 1.81) == (None, False)   # zonder omtrek: te ver van het punt (vroegere fout)

idx = PointIndex()
idx.add(44.74985, 1.8115, 200, "b")       # balk ± 30 m buiten de rand: telt niet
assert match(idx, 44.75, 1.81, [sq]) == (None, False)
idx.add(44.7493, 1.81135, 200, "b")       # balk ± 12 m buiten de rand: telt wel
assert match(idx, 44.75, 1.81, [sq]) == (200, False)

idx = PointIndex()
for p in [(44.7480, 1.8100), (44.7487, 1.8100), (44.7494, 1.8100)]:   # toegangsweg met maxheight 2,0 die in de parking eindigt
    idx.add(p[0], p[1], 200, "w")
assert match(idx, 44.75, 1.81, [sq]) == (200, False)

n = encode({"amenity": "parking", "fee": "no"}, 44.75, 1.81, (200, False))
assert n == [4475000, 181000, 0, 200, "", 0, 32], n
n = encode({"amenity": "parking"}, 44.75, 1.81, (None, True))
assert n == [4475000, 181000, 0, None, "", 0, 1024], n
n = encode({"amenity": "parking", "maxheight": "none"}, 44.75, 1.81, (210, False))
assert n == [4475000, 181000, 0, 210], n
n = encode({"tourism": "camp_site"}, 44.75, 1.81, (200, True))   # campings: niet gekoppeld
assert n == [4475000, 181000, 4], n
print("koppeling balken geslaagd")

# --- ontbrekend land aanvullen met de online versie ---
import gzip, http.server, threading, functools  # noqa: E402,E401
with tempfile.TemporaryDirectory() as d:
    web = os.path.join(d, "web"); os.makedirs(os.path.join(web, "parts"))
    json.dump({"countries": ["belgium", "netherlands"]}, open(os.path.join(web, "index.json"), "w"))
    open(os.path.join(web, "parts", "netherlands.json.gz"), "wb").write(gzip.compress(b'[[5200000,500000,0]]'))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=web))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}/"
    parts = os.path.join(d, "parts"); os.makedirs(parts)
    json.dump([[5093000, 533800, 0]], open(os.path.join(parts, "belgium.json"), "w"))
    fm = os.path.join(os.path.dirname(__file__), "..", "scripts", "fill_missing.py")
    r = subprocess.run([sys.executable, fm, parts, base], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.load(open(os.path.join(parts, "netherlands.json"))) == [[5200000, 500000, 0]]
    subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "..", "scripts", "make_tiles.py"), parts, os.path.join(d, "site")], check=True, capture_output=True)
    meta = json.load(open(os.path.join(d, "site", "index.json")))
    assert meta["old"] == ["netherlands"] and meta["countries"] == ["belgium", "netherlands"], meta
    assert os.path.exists(os.path.join(d, "site", "parts", "belgium.json.gz"))
    # land dat nergens te vinden is: fout, niets publiceren
    json.dump({"countries": ["belgium", "netherlands", "norway"]}, open(os.path.join(web, "index.json"), "w"))
    os.remove(os.path.join(parts, "netherlands.json"))
    r = subprocess.run([sys.executable, fm, parts, base], capture_output=True, text=True)
    assert r.returncode != 0 and "norway" in r.stderr, r.stdout + r.stderr
    srv.shutdown()
print("aanvullen met vorige versie geslaagd")
