# Einkauf

Meine private Einkaufs-App (Web-App, offline nutzbar).

- Einkaufsliste zum Abhaken, gespeichert nur auf dem Handy
- Supermarkt-Angebote deutschlandweit nach Region (App erkennt das Bundesland per Standort oder in den Einstellungen):
  - `angebote/national.json` – Lidl, Netto, Penny, Norma, Kaufland (überall gleich)
  - `angebote/aldi-nord.json`, `angebote/aldi-sued.json`
  - `angebote/edeka-<region>.json` – nord, minden-hannover, rhein-ruhr, hessenring, nordbayern-sachsen-thueringen, suedbayern, suedwest
  - `angebote/rewe-<region>.json` – nord, ost, west, mitte, sued, suedwest
- Angebote werden montags und donnerstags automatisch aktualisiert
- `regionen.json` – vereinfachte Bundesland-Grenzen, `maerkte.json` – alle Supermärkte in Deutschland (OpenStreetMap, monatlich)
