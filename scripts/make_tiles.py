"""Voegt de landbestanden samen en knipt ze in tegels van 0,1 bij 0,1 graad.

Gebruik: python scripts/make_tiles.py map_met_landbestanden uitvoermap
Schrijft uitvoermap/t/<latkey>/<lonkey>.json en uitvoermap/index.json.
"""
import datetime
import glob
import json
import math
import os
import sys


def tile_key(lat5, lon5):
    return math.floor(lat5 / 1e4), math.floor(lon5 / 1e4)


def main(src, dst):
    tiles, seen, countries = {}, set(), []
    for path in sorted(glob.glob(os.path.join(src, "**", "*.json"), recursive=True)):
        countries.append(os.path.splitext(os.path.basename(path))[0])
        with open(path, encoding="utf-8") as fh:
            for row in json.load(fh):
                ident = (row[0], row[1], row[2])
                if ident in seen:          # grensstreken overlappen tussen landbestanden
                    continue
                seen.add(ident)
                tiles.setdefault(tile_key(row[0], row[1]), []).append(row)
    index = {}
    for (la, lo), rows in tiles.items():
        d = os.path.join(dst, "t", str(la))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, f"{lo}.json"), "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False, separators=(",", ":"))
        index.setdefault(str(la), []).append(lo)
    for v in index.values():
        v.sort()
    meta = {
        "built": datetime.date.today().isoformat(),
        "countries": countries,
        "tile": 0.1,
        "rows": len(seen),
        "index": index,
    }
    with open(os.path.join(dst, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, separators=(",", ":"))
    with open(os.path.join(dst, ".nojekyll"), "w") as fh:
        fh.write("")
    with open(os.path.join(dst, "index.html"), "w", encoding="utf-8") as fh:
        fh.write("<!doctype html><meta charset=utf-8><title>Camperparking data</title>"
                 f"<p>Parkingdata voor de comfortcamper.be Parkingzoeker. {len(seen)} objecten, "
                 f"{len(tiles)} tegels, opgebouwd op {meta['built']}. "
                 "Bron: &copy; OpenStreetMap-bijdragers (ODbL).</p>")
    print(f"{len(seen)} rijen in {len(tiles)} tegels, landen: {', '.join(countries)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
