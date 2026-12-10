"""Test de controle en het samenvoegen van scripts/campers_zoek.py, zonder de Claude API."""
import copy
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from campers_zoek import controleer, lees_json, norm_url, slug, voeg_samen  # noqa: E402

antwoord = lees_json("""Gevonden. <json>{"campers":[
 {"merk":"Adria","model":"Twin Supreme 640 SLB","jaar":2026,"type":"Buscamper","chassis":"Fiat Ducato",
  "waarden":{"mtm":{"w":3500,"b":1},"rijklaar":{"w":2890,"b":1},"lengte":{"w":6.36,"b":1},"vuilwater":{"w":7000,"b":1},"brandstof":{"w":90,"b":2}},
  "opties":281,"opmerking":"Modeljaar 2026."},
 {"merk":"Adria","model":"Twin Supreme 600 SPB","waarden":{"mtm":{"w":3500,"b":2},"rijklaar":{"w":2800,"b":2}}},
 {"merk":"Adria","model":"Zonder rijklaar","waarden":{"mtm":{"w":3500,"b":1}}}
],"bronnen":[{"nr":1,"url":"https://www.adria-mobil.com/nl/twin-supreme/640-slb","titel":"Adria"},
             {"nr":2,"url":"https://verzonnen.example.com/fiche","titel":"bestaat niet"}]}</json>""")

gevonden = {norm_url("https://adria-mobil.com/nl/twin-supreme/640-slb/")}
uit = controleer(antwoord, gevonden, "2026-12-10")

# alleen de eerste camper heeft een echte bron voor MTM en rijklaar
assert [c["id"] for c in uit] == ["adria-twin-supreme-640-slb"], uit
c = uit[0]
assert c["type"] == "buscamper"
assert set(c["waarden"]) == {"mtm", "rijklaar", "lengte"}, c["waarden"]   # vuilwater buiten grenzen, brandstof verzonnen bron
assert c["bronnen"] == [{"nr": 1, "url": "https://www.adria-mobil.com/nl/twin-supreme/640-slb", "titel": "Adria", "datum": "2026-12-10"}]
assert c["opties"] == 281 and c["jaar"] == 2026
assert slug("Bürstner Lyseo TD 690 G") == "burstner-lyseo-td-690-g"

lijst = {"campers": [
    {"id": "adria-twin-supreme-640-slb", "merk": "Adria", "model": "Twin Supreme 640 SLB", "vast": True, "huur": "buscamper",
     "waarden": {"mtm": {"w": 3500, "b": 1}, "rijklaar": {"w": 2890, "b": 1}}, "bronnen": []},
]}
toe, bij = voeg_samen(copy.deepcopy(lijst), uit)
assert toe == [] and bij == [], "vaste camper mag niet veranderen"

lijst["campers"][0].pop("vast")
l2 = copy.deepcopy(lijst)
toe, bij = voeg_samen(l2, uit)
assert len(bij) == 1 and l2["campers"][0]["waarden"]["lengte"]["w"] == 6.36

l3 = {"campers": []}
toe, bij = voeg_samen(l3, uit)
assert len(toe) == 1 and len(l3["campers"]) == 1
# advertentiesites tellen niet als bron
adv = lees_json('<json>{"campers":[{"merk":"Chausson","model":"Titanium Line 627","waarden":{"mtm":{"w":3500,"b":1},"rijklaar":{"w":2960,"b":1}}}],"bronnen":[{"nr":1,"url":"https://www.truckscout24.nl/x"}]}</json>')
assert controleer(adv, {norm_url("https://truckscout24.nl/x")}, "2026-12-10") == []
print("ok")
