"""Zoekt technische gegevens van campers op bij de fabrikanten en vult web/laadvermogen/campers.json aan.

Gebruikt de Claude API met websearch. Elke waarde moet bij een bron horen die echt in de
zoekresultaten zat; waarden zonder zo'n bron worden niet overgenomen. De workflow
.github/workflows/campers.yml zet het resultaat klaar als pull request, zodat een mens het
nakijkt voor het online komt.

Gebruik:
  python scripts/campers_zoek.py --max 15 --rapport rapport.md
  python scripts/campers_zoek.py --alleen "Knaus Van TI Plus"

Nodig: omgevingsvariabele ANTHROPIC_API_KEY.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HIER)
LIJST = os.path.join(ROOT, "web", "laadvermogen", "campers.json")
MODELLEN = os.path.join(ROOT, "laadvermogen", "modellen.txt")
GEZOCHT = os.path.join(ROOT, "laadvermogen", "gezocht.json")

MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
OPNIEUW_NA_DAGEN = 180

# Aanvaardbare waarden: alles daarbuiten is bijna zeker een leesfout
GRENZEN = {
    "mtm": (1500, 8000), "rijklaar": (1200, 7500), "lengte": (3.5, 12), "hoogte": (1.7, 4),
    "zitplaatsen": (1, 9), "brandstof": (30, 300), "water": (0, 400), "waterRijklaar": (0, 400),
    "vuilwater": (0, 400), "gasRijklaar": (0, 40),
}
TYPES = {"halfintegraal", "integraal", "buscamper", "campervan", "alkoof"}
# Advertentiesites: een gewicht daar is dat van één tweedehands camper met opties, geen fabriekswaarde
ADVERTENTIES = ("truckscout24", "campersite.nl", "marktnet.nl", "mobile-wohnmobile", "ypocamp", "wohnmobil-finder",
                "mobile.de", "autoscout24", "2dehands", "2ememain", "marktplaats", "leboncoin", "kleinanzeigen", "caravana.de")

INSTRUCTIE = """Je bent een technisch assistent van een Belgische camperverhuurder. Zoek op het internet de officiële technische gegevens van de gevraagde kampeerauto-serie, voor alle indelingen van het huidige of meest recente modeljaar.
Werkwijze:
- Zoek op de website, technische fiche of prijslijst van de fabrikant (bij voorkeur de Belgische of Nederlandse versie). Lukt dat niet, dan een officiële dealer of vakblad.
- Neem alleen waarden over die letterlijk in een gevonden bron staan. Verzin niets en schat niets.
- "rijklaar" is de massa in rijklare toestand volgens de EU-regels (met bestuurder 75 kg en 90% brandstof). Neem geen leeggewicht zonder bestuurder. Staat alleen het laadvermogen vermeld, laat rijklaar dan weg.
- Bij meerdere motor- of chassisvarianten: neem de basisversie.
- Eenheden: lengte en hoogte in meter, massa in kg, volumes in liter. "waterRijklaar" is het water dat in de rijklare massa zit (vaak 20 liter).
Antwoord op het einde met alleen dit JSON-object tussen <json> en </json>:
{"campers":[{"merk":"","model":"","jaar":2026,"type":"halfintegraal|integraal|buscamper|campervan|alkoof","chassis":"","waarden":{"mtm":{"w":3500,"b":1},"rijklaar":{"w":2890,"b":1},"lengte":{"w":6.36,"b":1},"hoogte":{"w":2.65,"b":1},"zitplaatsen":{"w":4,"b":1},"brandstof":{"w":90,"b":1},"water":{"w":100,"b":1},"waterRijklaar":{"w":20,"b":1},"vuilwater":{"w":70,"b":1}},"opties":281,"opmerking":""}],"bronnen":[{"nr":1,"url":"https://...","titel":""}]}
"model" is de serie plus de indeling, zoals de fabrikant ze schrijft (bv. "Twin Supreme 640 SLB"). Laat een waarde weg als je ze niet in een bron vond. "b" is het nummer van de bron. "opties" is de door de fabrikant voorziene maximale massa voor optionele uitrusting, indien vermeld. "opmerking" is hoogstens één korte zin in het Nederlands."""


def slug(s):
    s = s.lower()
    for a, b in (("ü", "u"), ("ö", "o"), ("ä", "a"), ("ë", "e"), ("é", "e"), ("è", "e")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def norm_url(u):
    m = re.match(r"https?://(?:www\.)?([^/?#]+)([^?#]*)", str(u).strip(), re.I)
    if not m:
        return str(u).lower()
    return (m.group(1) + m.group(2)).rstrip("/").lower()


def lees_json(tekst):
    m = re.search(r"<json>([\s\S]*?)</json>", tekst)
    s = m.group(1) if m else tekst[tekst.find("{"): tekst.rfind("}") + 1]
    return json.loads(s)


def controleer(antwoord, gevonden_urls, vandaag):
    """Houd alleen bronnen die echt gevonden zijn, en alleen waarden met zo'n bron en binnen de grenzen.
    Een camper zonder bron voor zowel MTM als rijklaar valt weg: dan kan de tool er niet mee rekenen."""
    bronnen = {}
    for b in antwoord.get("bronnen") or []:
        try:
            nr = int(b.get("nr"))
        except (TypeError, ValueError):
            continue
        url = str(b.get("url") or "")
        if url.startswith("https://") and norm_url(url) in gevonden_urls and not any(a in norm_url(url) for a in ADVERTENTIES):
            bronnen[nr] = {"url": url[:500], "titel": str(b.get("titel") or "")[:140], "datum": vandaag}
    uit = []
    for k in (antwoord.get("campers") or [])[:20]:
        merk, model = str(k.get("merk") or "").strip()[:40], str(k.get("model") or "").strip()[:80]
        if not merk or not model:
            continue
        waarden, gebruikt = {}, []
        for veld, (lo, hi) in GRENZEN.items():
            x = (k.get("waarden") or {}).get(veld)
            if not isinstance(x, dict):
                continue
            try:
                w, b = float(x.get("w")), int(x.get("b"))
            except (TypeError, ValueError):
                continue
            if b in bronnen and lo <= w <= hi:
                waarden[veld] = {"w": int(w) if w.is_integer() and veld != "lengte" and veld != "hoogte" else round(w, 3), "b": b}
                gebruikt.append(b)
        if "mtm" not in waarden or "rijklaar" not in waarden or waarden["rijklaar"]["w"] >= waarden["mtm"]["w"]:
            continue
        # bronnen hernummeren tot 1..n voor deze camper
        volgorde = sorted(set(gebruikt))
        nieuw = {oud: i + 1 for i, oud in enumerate(volgorde)}
        for v in waarden.values():
            v["b"] = nieuw[v["b"]]
        typ = str(k.get("type") or "").lower()
        try:
            opties = int(k.get("opties")) if k.get("opties") is not None else None
        except (TypeError, ValueError):
            opties = None
        try:
            jaar = int(k.get("jaar")) if k.get("jaar") else None
        except (TypeError, ValueError):
            jaar = None
        uit.append({
            "id": slug(merk + " " + model), "merk": merk, "model": model,
            "type": typ if typ in TYPES else "", "chassis": str(k.get("chassis") or "")[:60],
            "jaar": jaar if jaar and 1990 <= jaar <= 2035 else None,
            "waarden": waarden,
            "opties": opties if opties and 0 < opties < 1500 else None,
            "bronnen": [dict(nr=nieuw[n], **bronnen[n]) for n in volgorde],
            "opmerking": str(k.get("opmerking") or "")[:300],
        })
    return uit


def voeg_samen(lijst, nieuwe):
    """Nieuwe campers toevoegen, bestaande bijwerken. Campers met "vast": true (onze huurcampers en
    met de hand nagekeken items) blijven ongemoeid. Geeft (toegevoegd, bijgewerkt) terug."""
    per_id = {c["id"]: i for i, c in enumerate(lijst["campers"])}
    toegevoegd, bijgewerkt = [], []
    for c in nieuwe:
        if c["id"] in per_id:
            oud = lijst["campers"][per_id[c["id"]]]
            if oud.get("vast"):
                continue
            if {k: v for k, v in oud.items() if k != "bronnen"} != {k: v for k, v in c.items() if k != "bronnen"}:
                lijst["campers"][per_id[c["id"]]] = c
                bijgewerkt.append(c)
        else:
            per_id[c["id"]] = len(lijst["campers"])
            lijst["campers"].append(c)
            toegevoegd.append(c)
    lijst["campers"].sort(key=lambda c: (not c.get("huur"), c["merk"].lower(), c["model"].lower()))
    return toegevoegd, bijgewerkt


def vraag_claude(serie, sleutel):
    berichten = [{"role": "user", "content": INSTRUCTIE + "\n\nKampeerauto-serie: " + serie}]
    gevonden, tekst = set(), ""
    for _ in range(4):
        body = json.dumps({
            "model": MODEL, "max_tokens": 8000, "messages": berichten,
            "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 6,
                       "user_location": {"type": "approximate", "country": "BE", "timezone": "Europe/Brussels"}}],
        }).encode()
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, method="POST", headers={
            "x-api-key": sleutel, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        for poging in range(3):
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    data = json.load(r)
                break
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 529) and poging < 2:
                    time.sleep(30 * (poging + 1))
                    continue
                raise RuntimeError("Claude API %s: %s" % (e.code, e.read()[:300]))
        for blok in data.get("content", []):
            if blok.get("type") == "web_search_tool_result" and isinstance(blok.get("content"), list):
                for r in blok["content"]:
                    if r.get("url"):
                        gevonden.add(norm_url(r["url"]))
            if blok.get("type") == "text":
                tekst += blok.get("text", "")
                for c in blok.get("citations") or []:
                    if c.get("url"):
                        gevonden.add(norm_url(c["url"]))
        if data.get("stop_reason") != "pause_turn":
            break
        berichten.append({"role": "assistant", "content": data["content"]})
    return lees_json(tekst), gevonden


def vraag_claude_met_herkansing(serie, sleutel):
    """Een onleesbaar antwoord (kapotte JSON) gebeurt soms: dan één keer opnieuw vragen."""
    try:
        return vraag_claude(serie, sleutel)
    except ValueError:
        return vraag_claude(serie, sleutel)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=15, help="hoogstens zoveel series per keer")
    ap.add_argument("--alleen", help="enkel deze serie opzoeken (ook als ze niet in modellen.txt staat)")
    ap.add_argument("--rapport", help="schrijf een samenvatting in markdown naar dit bestand")
    a = ap.parse_args()
    sleutel = os.environ.get("ANTHROPIC_API_KEY")
    if not sleutel:
        sys.exit("ANTHROPIC_API_KEY ontbreekt. Zet hem in GitHub: Settings → Secrets and variables → Actions.")
    vandaag = dt.date.today().isoformat()
    lijst = json.load(open(LIJST, encoding="utf-8"))
    gezocht = json.load(open(GEZOCHT, encoding="utf-8")) if os.path.exists(GEZOCHT) else {}
    if a.alleen:
        series = [a.alleen.strip()]
    else:
        series = [l.strip() for l in open(MODELLEN, encoding="utf-8") if l.strip() and not l.startswith("#")]
        grens = (dt.date.today() - dt.timedelta(days=OPNIEUW_NA_DAGEN)).isoformat()
        series = [s for s in series if gezocht.get(s, "") < grens][: a.max]
    regels, alle_toe, alle_bij = [], [], []
    for s in series:
        try:
            antwoord, urls = vraag_claude_met_herkansing(s, sleutel)
            nieuwe = controleer(antwoord, urls, vandaag)
            toe, bij = voeg_samen(lijst, nieuwe)
            alle_toe += toe
            alle_bij += bij
            regels.append("- **%s**: %d indelingen met bron gevonden, %d nieuw, %d bijgewerkt" % (s, len(nieuwe), len(toe), len(bij)))
        except Exception as e:  # één serie die mislukt, houdt de rest niet tegen
            regels.append("- **%s**: mislukt (%s)" % (s, str(e)[:200]))
        gezocht[s] = vandaag
        print(regels[-1], flush=True)
    if alle_toe or alle_bij:
        lijst["bijgewerkt"] = vandaag
    json.dump(lijst, open(LIJST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(dict(sorted(gezocht.items())), open(GEZOCHT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.rapport:
        def rij(c):
            w = c["waarden"]
            return "| %s | %s | %s | %s | %s |" % (c["merk"] + " " + c["model"], w["mtm"]["w"], w["rijklaar"]["w"],
                                                 w.get("lengte", {}).get("w", "–"), ", ".join(b["url"] for b in c["bronnen"]))
        tabel = ["| camper | MTM | rijklaar | lengte | bronnen |", "|---|---|---|---|---|"]
        with open(a.rapport, "w", encoding="utf-8") as fh:
            fh.write("Automatisch opgezocht op %s. Kijk de waarden na en klik op **Merge** om ze online te zetten.\n\n" % vandaag)
            fh.write("\n".join(regels) + "\n\n")
            if alle_toe:
                fh.write("### Nieuw\n\n" + "\n".join(tabel + [rij(c) for c in alle_toe]) + "\n\n")
            if alle_bij:
                fh.write("### Bijgewerkt\n\n" + "\n".join(tabel + [rij(c) for c in alle_bij]) + "\n")


if __name__ == "__main__":
    main()
