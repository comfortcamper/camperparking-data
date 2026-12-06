"""Vult ontbrekende landbestanden aan met de versie die nu online staat.

Gebruik: python scripts/fill_missing.py map_met_landbestanden https://.../camperparking-data/

Lukte de download of opbouw van een land niet, dan nemen we de vorige versie van dat
land (site/parts/<land>.json.gz, mee gepubliceerd door make_tiles.py). Zo houdt één
mislukt land de rest niet meer tegen. De lijst met landen komt uit de online index.json,
aangevuld met de landen die nu wel gelukt zijn.

Schrijft de namen van de aangevulde landen naar <map>/_oud.txt.
Stopt met een fout als een land nergens te vinden is: dan blijft de vorige versie online.
"""
import glob
import gzip
import json
import os
import sys
import urllib.request


def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def main(parts, base):
    os.makedirs(parts, exist_ok=True)
    have = {os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(parts, "*.json"))}
    try:
        live = json.loads(fetch(base + "index.json")).get("countries", [])
    except Exception as e:  # noqa: BLE001
        print(f"Online index.json niet leesbaar ({e}); geen aanvulling mogelijk.")
        live = []
    wanted = sorted(set(live) | have)
    missing = [c for c in wanted if c not in have]
    restored, failed = [], []
    for c in missing:
        try:
            rows = json.loads(gzip.decompress(fetch(f"{base}parts/{c}.json.gz")))
            with open(os.path.join(parts, c + ".json"), "w", encoding="utf-8") as fh:
                json.dump(rows, fh, ensure_ascii=False, separators=(",", ":"))
            restored.append(c)
        except Exception as e:  # noqa: BLE001
            failed.append(f"{c} ({e})")
    with open(os.path.join(parts, "_oud.txt"), "w") as fh:
        fh.write("\n".join(restored))
    print(f"Nieuw: {', '.join(sorted(have)) or '-'}")
    print(f"Vorige versie gebruikt: {', '.join(restored) or '-'}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as fh:
            fh.write(f"**Nieuw opgebouwd:** {', '.join(sorted(have)) or '-'}\n\n"
                     f"**Vorige versie gebruikt:** {', '.join(restored) or '-'}\n\n")
            if failed:
                fh.write(f"**Niet gevonden:** {', '.join(failed)}\n")
    if not have and not restored:
        sys.exit("Geen enkel landbestand: niets gepubliceerd, de vorige versie blijft online.")
    if failed:
        sys.exit("Niet gevonden: " + ", ".join(failed) + ". Niets gepubliceerd, de vorige versie blijft online.")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
