# Lädt alle Supermärkte (8 Ketten) in ganz Deutschland aus OpenStreetMap -> maerkte.json
#
# Deutschland ist in 6 x 6 Kacheln geteilt. Jede fertige Kachel wird in tools/kacheln/ gespeichert.
# Ein Lauf lädt so viele fehlende/alte Kacheln, wie in ZEIT Sekunden gehen, und baut dann maerkte.json
# aus allen gespeicherten Kacheln (für noch fehlende Kacheln bleiben die alten Märkte drin).
# Sind noch Kacheln offen, schreibt das Skript "rest=<anzahl>" nach $GITHUB_OUTPUT, damit der Workflow
# sich selbst erneut startet.
import json, os, time, urllib.request, urllib.parse

EPS = ["https://overpass-api.de/api/interpreter",
       "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
S, N, W, E = 47.2, 55.1, 5.8, 15.1
ROWS, COLS = 6, 6
DL, DW = (N - S) / ROWS, (E - W) / COLS
ZEIT = int(os.environ.get("ZEIT", 40 * 60))      # Sekunden pro Lauf
MAXALTER = 25 * 86400                             # Kacheln älter als 25 Tage werden neu geladen
DIR = "tools/kacheln"
os.makedirs(DIR, exist_ok=True)
START = time.time()

KETTEN = "lidl|aldi|kaufland|edeka|netto|rewe|penny|norma|marktkauf|e center|e-center"

def bbox(r, c):
    return (round(S + r * DL, 3), round(W + c * DW, 3), round(S + (r + 1) * DL, 3), round(W + (c + 1) * DW, 3))

def tile_of(lat, lon):
    r = min(ROWS - 1, max(0, int((lat - S) / DL)))
    c = min(COLS - 1, max(0, int((lon - W) / DW)))
    return r, c

def query(bb):
    s, w, n, e = bb
    b = f"({s},{w},{n},{e})"
    return ('[out:json][timeout:180];('
            f'nwr["shop"="supermarket"]["brand"~"{KETTEN}",i]{b};'
            f'nwr["shop"="supermarket"]["name"~"{KETTEN}",i]{b};'
            ');out center tags;')

LAENDER = json.load(open("regionen.json", encoding="utf-8"))

def _inring(x, y, r):
    c, j = False, len(r) - 1
    for i in range(len(r)):
        xi, yi = r[i]; xj, yj = r[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c

def in_de(lat, lon):
    for v in LAENDER.values():
        for p in v["p"]:
            if _inring(lon, lat, p[0]) and not any(_inring(lon, lat, h) for h in p[1:]):
                return True
    return False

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
        if time.time() - START > ZEIT:
            return None
        ep = EPS[(nr + attempt) % len(EPS)]
        try:
            req = urllib.request.Request(ep, data=urllib.parse.urlencode({"data": q}).encode(),
                                         headers={"User-Agent": "einkauf-app (github.com/vampxera/Einkauf)"})
            with urllib.request.urlopen(req, timeout=200) as r:
                j = json.loads(r.read().decode())
            if "elements" in j and not j.get("remark"):
                return j["elements"]
            print(f"Kachel {nr}: unvollständig ({ep}): {j.get('remark')}", flush=True)
        except Exception as e:
            print(f"Kachel {nr}: fehler ({ep}): {e}", flush=True)
        time.sleep(min(15 * (attempt + 1), 60))
    return None

def convert(els):
    seen, out = set(), []
    for e in els:
        key = (e.get("type"), e.get("id"))
        if key in seen:
            continue
        seen.add(key)
        t = e.get("tags", {})
        c = chain(t)
        lat = e.get("lat") or (e.get("center") or {}).get("lat")
        lon = e.get("lon") or (e.get("center") or {}).get("lon")
        if not c or lat is None or not in_de(lat, lon):
            continue
        street = " ".join(x for x in [t.get("addr:street", ""), t.get("addr:housenumber", "")] if x)
        city = t.get("addr:city", "")
        if city:
            street = f"{street}, {city}" if street else city
        out.append([c, street, round(lat, 5), round(lon, 5)])
    return out

def path(r, c):
    return f"{DIR}/r{r}c{c}.json"

def age(r, c):
    try:
        return time.time() - json.load(open(path(r, c), encoding="utf-8"))["t"]
    except Exception:
        return None

# Reihenfolge: fehlende Kacheln zuerst (Berlin ganz vorne), dann die ältesten
berlin = tile_of(52.52, 13.40)
todo = []
for r in range(ROWS):
    for c in range(COLS):
        a = age(r, c)
        if a is None or a > MAXALTER:
            todo.append((a is not None, -(a or 0), (r, c) != berlin, r, c))
todo.sort()
print(f"offen: {len(todo)} Kacheln", flush=True)

geladen = 0
for _, _, _, r, c in todo:
    if time.time() - START > ZEIT:
        break
    nr = r * COLS + c + 1
    els = fetch(bbox(r, c), nr)
    if els is None:
        print(f"Kachel {nr}: diesmal nicht geschafft", flush=True)
        continue
    m = convert(els)
    json.dump({"t": int(time.time()), "m": m}, open(path(r, c), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))
    geladen += 1
    print(f"Kachel {nr}: ok ({len(m)} Märkte)", flush=True)
    time.sleep(3)

# maerkte.json bauen: gespeicherte Kacheln + alte Märkte aus noch fehlenden Kacheln
have, out = set(), []
for r in range(ROWS):
    for c in range(COLS):
        try:
            out += json.load(open(path(r, c), encoding="utf-8"))["m"]
            have.add((r, c))
        except Exception:
            pass
try:
    old = json.load(open("maerkte.json", encoding="utf-8"))["m"]
    out += [x for x in old if tile_of(x[2], x[3]) not in have]
except Exception:
    pass
out = sorted({(x[0], x[1], x[2], x[3]) for x in out})
rest = ROWS * COLS - len(have) + sum(1 for (r, c) in have if (age(r, c) or 0) > MAXALTER)
json.dump({"stand": time.strftime("%d.%m.%Y"), "m": [list(x) for x in out]},
          open("maerkte.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"diesmal geladen: {geladen}, fertig: {len(have)}/{ROWS * COLS}, Märkte gesamt: {len(out)}, offen: {rest}")
if os.environ.get("GITHUB_OUTPUT"):
    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
        f.write(f"rest={rest}\n")
