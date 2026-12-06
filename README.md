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
