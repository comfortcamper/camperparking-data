# Camperparking data

Vooraf opgebouwde parkingdata voor de Parkingzoeker op comfortcamper.be.

Elke maandagnacht downloadt de workflow de OpenStreetMap-landbestanden van Geofabrik
voor de Benelux, Frankrijk, Duitsland, Spanje, Portugal, Italië, Zwitserland,
Oostenrijk, het Verenigd Koninkrijk, Denemarken, Noorwegen en Zweden. Hij bewaart
enkel parkings, camperplaatsen en hoogtebalken, knipt ze in tegels van 0,1 bij
0,1 graad en publiceert die op GitHub Pages. De Parkingzoeker laadt alleen de
tegels rond de gezochte plek.

- Alleen `web/index.html` aangepast? Dan publiceert de workflow binnen een minuut met de data van de laatste volledige opbouw.
- Opnieuw opbouwen: tabblad **Actions** → *Parkingdata opbouwen* → **Run workflow**.
- Mislukt één land, dan blijft de vorige versie online.
- De Parkingzoeker zelf staat in `web/index.html` en wordt mee gepubliceerd op https://comfortcamper.github.io/camperparking-data/
- Land toevoegen: voeg een regel toe in `.github/workflows/build.yml` met het
  pad zoals op download.geofabrik.de.

## Formaat

`index.json` bevat de opbouwdatum en welke tegels bestaan. Een tegel
`t/<floor(lat*10)>/<floor(lon*10)>.json` is een lijst rijen:

`[lat*1e5, lon*1e5, soort, hoogte_cm, naam, plaatsen, vlaggen]`

Zie `scripts/encode.py` voor de betekenis van elke waarde. Hoogtebalken en hoogtes op
toegangswegen staan niet als losse rijen in de tegels: `scripts/geo.py` koppelt ze bij het
opbouwen aan de parking op of binnen wiens omtrek ze liggen. Een balk zonder ingevulde
hoogte zet vlag 1024 (de tool sluit zo'n plek uit).

## Eigen correcties

`web/correcties.json` bevat hoogtes die we zelf nagekeken hebben. Die gaan altijd voor op
OpenStreetMap. Een melding via de knop *meld foute hoogte* bevat onderaan een kant-en-klare
regel om in de lijst te plakken. Na een wijziging staat ze binnen een minuut online.

Gegevens © OpenStreetMap-bijdragers, beschikbaar onder de Open Database License (ODbL).

## Laadvermogen-check

De laadvermogen-check staat in `web/laadvermogen/` en wordt mee gepubliceerd op
https://comfortcamper.github.io/camperparking-data/laadvermogen/

- `index.html` is de pagina, `reken.js` de rekenregels, `campers.json` de camperlijst.
- Elke waarde in `campers.json` verwijst naar een bron (`b`), of staat als `geschat` of `eigen`
  (door comfortcamper opgegeven) gemarkeerd. Campers met `"vast": true` (onze huurcampers,
  Challenger en Chausson) past de automatische taak nooit aan.
- **Camperlijst bijwerken:** de workflow *Camperlijst bijwerken* zoekt de 1e van elke maand de
  volgende series uit `laadvermogen/modellen.txt` op bij de fabrikanten en zet het resultaat klaar
  als pull request. Pas na **Merge** staat het online. Eén camper meteen opzoeken: tabblad
  **Actions** → *Camperlijst bijwerken* → **Run workflow** en vul het veld "Eén serie opzoeken" in.
- Nodig: het geheim `ANTHROPIC_API_KEY` (Settings → Secrets and variables → Actions) en in
  Settings → Actions → General de optie *Allow GitHub Actions to create and approve pull requests*.
- Een aanvraag via de knop *vraag deze camper aan* komt toe op info@comfortcamper.be en bevat
  onderaan een regel om in `laadvermogen/modellen.txt` te plakken.
- Tests: `node --test tests/test_laadvermogen.js` en `python tests/test_campers_zoek.py`; ze lopen
  ook automatisch bij elke wijziging (workflow *Tests*).

## Wix-element (geen tweede schuifbalk)

`web/element.js` is een custom element voor de Wix-site. In de Wix-editor: Inbedden → Aangepast element → Server-URL
`https://comfortcamper.github.io/camperparking-data/element.js`, tagnaam `cc-laadvermogen` of `cc-parkingzoeker`.
Het element zet de tool in een kader dat zo hoog wordt als de tool zelf; `web/inbed.js` in de tool meldt die hoogte.
Parameters van de Wix-pagina (bv. `?h=3,1`) gaan door naar de tool. In de editor en Voorbeeld toont Wix het element
in een vast kader: controleer altijd op de gepubliceerde site.

## comfortcamper-app (installeerbare web-app)

De parkingzoeker en de laadvermogen-check zijn samen ook een app die je op je gsm zet, zonder app store.

- Installatiepagina: https://comfortcamper.github.io/camperparking-data/app/ (met installatieknop op Android,
  uitleg voor iPhone en een QR-code op de computer). Daar kan je vanaf de Wix-site naar linken.
- `web/manifest.webmanifest` (naam, icoon, kleuren), `web/sw.js` (service worker: altijd eerst het netwerk,
  zonder verbinding de laatst bewaarde versie) en `web/app.js` (tabbalk onderaan als geïnstalleerde app).
- In het Wix-kader doet `app.js` niets: de tools op comfortcamper.be blijven zoals ze zijn.
- Icoon aanpassen: vervang de png's in `web/app/` (192, 512, maskable 512 met extra witrand, apple-touch-icon 180).
