"""Zet OpenStreetMap-tags om naar een compacte rij voor de kaarttegels.

Rij: [lat*1e5, lon*1e5, soort, hoogte_cm, naam, plaatsen, vlaggen]
  soort: 0 open parking, 1 overdekte/ondergrondse/verdiepingsparking,
         2 camperplaats, 3 hoogtebalk (vervallen: balken zitten nu in de hoogte
         van hun parking, zie geo.py), 4 camping, 5 lozingspunt,
         6 waterpunt, 7 rustplaats (snelweg), 8 laadpaal
  hoogte_cm: maximale hoogte in cm, -1 = uitdrukkelijk geen beperking, None = onbekend
  vlaggen (bits): 1 campers welkom, 2 campers verboden, 4 enkel klanten,
                  8 P+R, 16 langs de straat, 32 gratis, 64 betalend,
                  128 lozing aanwezig, 256 water aanwezig, 512 stroom aanwezig,
                  1024 hoogtebalk aanwezig waarvan de hoogte onbekend is
Achteraan staande standaardwaarden worden weggelaten om bestanden klein te houden.
"""
import math
import re

SKIP_ACCESS = {"private", "no", "permit", "residents", "delivery", "employees"}
NO_LIMIT = {"none", "no", "unsigned", "default", "no_sign", "no_indications",
            "unlimited", "below_default"}
COVERED = {"underground", "multi-storey", "rooftop", "garage", "garages",
           "garage_boxes", "carports", "sheds"}


def parse_height(v):
    """OSM-hoogte naar cm. -1 = geen beperking, None = onbekend of onleesbaar."""
    if v is None:
        return None
    v = str(v).strip().lower()
    if not v:
        return None
    if v in NO_LIMIT:
        return -1
    m = re.match(r"^(\d+)\s*'\s*(\d+)?\s*\"?$", v)
    if m:
        cm = (int(m.group(1)) * 12 + int(m.group(2) or 0)) * 2.54
    else:
        m = re.match(r"^(\d+(?:[.,]\d+)?)\s*(cm|m|ft)?$", v)
        if not m:
            return None
        n = float(m.group(1).replace(",", "."))
        unit = m.group(2)
        cm = n if unit == "cm" else n * 30.48 if unit == "ft" else n * 100
    cm = int(round(cm))
    return cm if 0 < cm < 2000 else None


def min_height(a, b):
    if a is None:
        return b
    if b is None:
        return a
    if a == -1:
        return b
    if b == -1:
        return a
    return min(a, b)


# Soorten waarbij hoogtebalken en hoogtes op toegangswegen meetellen.
HEIGHT_KINDS = (0, 1, 2, 7)


def tag_height(tags):
    g = tags.get
    return min_height(parse_height(g("maxheight")), parse_height(g("maxheight:physical")))


def restriction_point(tags):
    """Voor een knoop: (True, hoogte_cm of None) als het een hoogtebalk/inrit met hoogte is, anders (False, None)."""
    g = tags.get
    h = tag_height(tags)
    if g("barrier") == "height_restrictor":
        if h == -1:
            return False, None
        return True, h                      # None = balk zonder ingevulde hoogte
    if g("amenity") == "parking_entrance" and h is not None and h > 0:
        return True, h
    return False, None


def way_height(tags):
    """Hoogte in cm van een weg met een hoogtebeperking (bv. de toegangsweg), anders None."""
    if not tags.get("highway") or tags.get("highway") in ("rest_area", "services"):
        return None
    if tags.get("amenity") == "parking":
        return None
    h = tag_height(tags)
    return h if h is not None and h > 0 else None


def kind_of(tags):
    """Geeft de soort terug, of None als het object niet in de tegels hoort."""
    g = tags.get
    if g("barrier") == "height_restrictor" or g("amenity") == "parking_entrance":
        return None
    if g("access") in SKIP_ACCESS:
        return None
    if g("tourism") == "caravan_site":
        return 2
    if g("tourism") == "camp_site":
        return 4
    if g("amenity") == "sanitary_dump_station":
        return 5
    if g("amenity") == "water_point":
        return 6
    if g("highway") in ("rest_area", "services"):
        return 7
    if g("amenity") == "charging_station":
        return 8
    if g("amenity") != "parking":
        return None
    layer = g("layer")
    try:
        below = layer is not None and float(layer) < 0
    except ValueError:
        below = False
    if g("parking") in COVERED or g("covered") == "yes" or g("location") == "underground" or below:
        return 1
    return 0


def encode(tags, lat, lon, near=None):
    """Eén rij, of None als het object niet bewaard moet worden.

    near: (laagste hoogte in cm van balken/toegangswegen die bij deze plek horen of None,
           True als er een balk zonder ingevulde hoogte bij hoort) — zie geo.match.
    """
    k = kind_of(tags)
    if k is None or lat is None or lon is None or not (math.isfinite(lat) and math.isfinite(lon)):
        return None
    g = tags.get
    h = tag_height(tags)
    unknown_barrier = False
    if near and k in HEIGHT_KINDS:
        h = min_height(h, near[0])
        unknown_barrier = bool(near[1])
    name = (g("name") or g("name:nl") or g("official_name") or g("alt_name") or g("short_name") or "")
    if not name and g("addr:street"):
        name = (g("addr:street") + " " + (g("addr:housenumber") or "")).strip()
    if not name and g("ref") and len(g("ref")) <= 12 and k in (0, 1):
        name = "Parking " + g("ref")
    if not name and k == 8 and g("operator"):
        name = g("operator")
    name = name[:80]
    cap = g("capacity") or ""
    cap = int(cap) if cap.isdigit() and int(cap) < 100000 else 0
    f = 0
    if g("motorhome") in ("yes", "designated") or g("caravans") == "designated":
        f |= 1
    if g("motorhome") == "no":
        f |= 2
    if g("access") == "customers":
        f |= 4
    if g("park_ride") not in (None, "no") or name.upper().startswith("P+R"):
        f |= 8
    if g("parking") in ("street_side", "lane", "on_kerb", "half_on_kerb"):
        f |= 16
    if g("fee") == "no":
        f |= 32
    elif g("fee") not in (None, "no"):
        f |= 64
    if g("sanitary_dump_station") in ("yes", "customers", "public"):
        f |= 128
    if g("drinking_water") == "yes" or g("water_point") == "yes":
        f |= 256
    if g("power_supply") in ("yes", "customers") or g("power_supply:camping") == "yes":
        f |= 512
    if unknown_barrier:
        f |= 1024
    row = [round(lat * 1e5), round(lon * 1e5), k, h, name, cap, f]
    while len(row) > 4 and row[-1] in (0, ""):
        row.pop()
    if len(row) == 4 and row[3] is None:
        row.pop()
    return row
