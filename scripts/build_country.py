"""Leest een gefilterd OSM-bestand (.osm.pbf) en schrijft alle bruikbare rijen als JSON.

Gebruik: python scripts/build_country.py gefilterd.osm.pbf uit.json

Twee rondes:
  1. hoogtebalken (ook zonder ingevulde hoogte) en wegen met een hoogtebeperking verzamelen;
  2. elke parking koppelen aan de balken en toegangswegen op of binnen zijn omtrek (geo.py).
"""
import json
import os
import sys

import osmium

sys.path.insert(0, os.path.dirname(__file__))
from encode import encode, restriction_point, way_height  # noqa: E402
from geo import PointIndex, match  # noqa: E402


def centroid(points):
    pts = [(p.lat, p.lon) for p in points if p.location.valid()]
    if not pts:
        return None, None
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ring(points):
    return [(p.lat, p.lon) for p in points if p.location.valid()]


def collect_restrictions(src):
    idx, barriers, ways = PointIndex(), 0, 0
    for o in osmium.FileProcessor(src).with_locations():
        if not o.tags:
            continue
        tags = {t.k: t.v for t in o.tags}
        if o.is_node():
            ok, h = restriction_point(tags)
            if ok and o.location.valid():
                idx.add(o.location.lat, o.location.lon, h, "b")
                barriers += 1
        elif o.is_way():
            h = way_height(tags)
            if h is not None:
                for p in ring(o.nodes):
                    idx.add(p[0], p[1], h, "w")
                ways += 1
    print(f"{barriers} hoogtebalken/inritten, {ways} wegen met hoogtebeperking")
    return idx


def main(src, dst):
    idx = collect_restrictions(src)
    rows, stats, linked = [], {"node": 0, "way": 0, "relation": 0}, 0
    for o in osmium.FileProcessor(src).with_locations().with_areas():
        if not o.tags:
            continue
        tags = {t.k: t.v for t in o.tags}
        rings = None
        if o.is_node():
            lat, lon, kind = o.location.lat, o.location.lon, "node"
        elif o.is_way():
            lat, lon = centroid(o.nodes)
            rings = [ring(o.nodes)]
            kind = "way"
        elif o.is_area() and not o.from_way():
            outer = list(o.outer_rings())
            pts = [n for r in outer for n in r]
            lat, lon = centroid(pts)
            rings = [ring(r) for r in outer]
            kind = "relation"
        else:
            continue
        near = None
        if lat is not None and (tags.get("amenity") == "parking" or tags.get("tourism") == "caravan_site"
                                or tags.get("highway") in ("rest_area", "services")):
            near = match(idx, lat, lon, rings)
            if near[0] is not None or near[1]:
                linked += 1
        row = encode(tags, lat, lon, near)
        if row:
            rows.append(row)
            stats[kind] += 1
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"{dst}: {len(rows)} rijen {stats}, {linked} plekken met een balk of toegangsweg met hoogte")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
