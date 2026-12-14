# Lädt alle Supermärkte (8 Ketten) in ganz Deutschland aus OpenStreetMap -> maerkte.json
# Deutschland wird in Kacheln geteilt, damit keine einzelne Overpass-Abfrage zu groß wird.
import json, time, urllib.request, urllib.parse, sys

EPS = ["https://overpass-api.de/api/interpreter",
       "https://overpass.kumi.systems/api/interpreter",
       "https://overpass.private.coffee/api/interpreter",
       "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]

# Deutschland: Süd 47.2, Nord 55.1, West 5.8, Ost 15.1 -> 4 x 4 Kacheln
S, N, W, E = 47.2, 55.1, 5.8, 15.1
ROWS, COLS = 4, 4

def tiles():
    dl, dw = (N - S) / ROWS, (E - W) / COLS
    for r in range(ROWS):
        for c in range(COLS):
            yield (round(S + r * dl, 3), round(W + c * dw, 3),
                   round(S + (r + 1) * dl, 3), round(W + (c + 1) * dw, 3))

def query(bb):
    s, w, n, e = bb
    return ('[out:json][timeout:300];'
            'area["ISO3166-1"="DE"][admin_level=2]->.de;'
            f'nwr["shop"="supermarket"](area.de)({s},{w},{n},{e});'
            'out center tags;')

def chain(t):
    s = " ".join([t.get("brand", ""), t.get("name", ""), t.get("operator", "")]).lower()
    for k, v in [("lidl", "Lidl"), ("aldi", "Aldi"), ("kaufland", "Kaufland"), ("edeka", "Edeka"),
                 ("e center", "Edeka"), ("e-center", "Edeka"), ("marktkauf", "Edeka"),
                 ("netto", "Netto"), ("rewe", "Rewe"), ("penny", "Penny"), ("norma", "Norma")]:
        if k in s:
            return v
    return None

def fetch(bb, nr):
    q = query(bb)
    for attempt in range(8):
        ep = EPS[(nr + attempt) % len(EPS)]
        try:
            req = urllib.request.Request(ep, data=urllib.parse.urlencode({"data": q}).encode(),
                                         headers={"User-Agent": "einkauf-app (github.com/vampxera/Einkauf)"})
            with urllib.request.urlopen(req, timeout=360) as r:
                j = json.loads(r.read().decode())
            if "elements" in j and not j.get("remark"):
                print(f"Kachel {nr}: ok ({ep}, {len(j['elements'])} Märkte)", flush=True)
                return j["elements"]
            print(f"Kachel {nr}: unvollständig ({ep}): {j.get('remark')}", flush=True)
        except Exception as e:
            print(f"Kachel {nr}: fehler ({ep}): {e}", flush=True)
        time.sleep(min(20 * (attempt + 1), 120))
    return None

seen, out = set(), []
for nr, bb in enumerate(tiles(), 1):
    els = fetch(bb, nr)
    if els is None:
        sys.exit(f"Kachel {nr} {bb} konnte nicht geladen werden – alte maerkte.json bleibt")
    for e in els:
        key = (e.get("type"), e.get("id"))
        if key in seen:
            continue
        seen.add(key)
        t = e.get("tags", {})
        c = chain(t)
        lat = e.get("lat") or (e.get("center") or {}).get("lat")
        lon = e.get("lon") or (e.get("center") or {}).get("lon")
        if not c or lat is None:
            continue
        street = " ".join(x for x in [t.get("addr:street", ""), t.get("addr:housenumber", "")] if x)
        city = t.get("addr:city", "")
        if city:
            street = f"{street}, {city}" if street else city
        out.append([c, street, round(lat, 5), round(lon, 5)])
    time.sleep(5)

out.sort()
if len(out) < 15000:
    sys.exit(f"zu wenige Märkte ({len(out)}), abgebrochen – alte maerkte.json bleibt")
json.dump({"stand": time.strftime("%d.%m.%Y"), "m": out},
          open("maerkte.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("geschrieben:", len(out))
