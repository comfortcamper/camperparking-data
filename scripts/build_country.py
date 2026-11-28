"""Leest een gefilterd OSM-bestand (.osm.pbf) en schrijft alle bruikbare rijen als JSON.

Gebruik: python scripts/build_country.py gefilterd.osm.pbf uit.json
"""
import json
import os
import sys

import osmium

sys.path.insert(0, os.path.dirname(__file__))
from encode import encode  # noqa: E402


def centroid(points):
    pts = [(p.lat, p.lon) for p in points if p.location.valid()]
    if not pts:
        return None, None
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def main(src, dst):
    rows, stats = [], {"node": 0, "way": 0, "relation": 0}
    for o in osmium.FileProcessor(src).with_locations().with_areas():
        if not o.tags:
            continue
        tags = {t.k: t.v for t in o.tags}
        if o.is_node():
            lat, lon, kind = o.location.lat, o.location.lon, "node"
        elif o.is_way():
            lat, lon = centroid(o.nodes)
            kind = "way"
        elif o.is_area() and not o.from_way():
            pts = [n for ring in o.outer_rings() for n in ring]
            lat, lon = centroid(pts)
            kind = "relation"
        else:
            continue
        row = encode(tags, lat, lon)
        if row:
            rows.append(row)
            stats[kind] += 1
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"{dst}: {len(rows)} rijen {stats}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
