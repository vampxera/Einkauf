# Lädt alle Supermärkte (8 Ketten) in Berlin und Umgebung aus OpenStreetMap -> maerkte.json
import json, time, urllib.request, urllib.parse, sys
Q='[out:json][timeout:180];nwr["shop"="supermarket"](52.30,13.05,52.72,13.80);out center tags;'
EPS=["https://overpass-api.de/api/interpreter","https://overpass.kumi.systems/api/interpreter","https://overpass.private.coffee/api/interpreter","https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
def chain(t):
    s=" ".join([t.get("brand",""),t.get("name",""),t.get("operator","")]).lower()
    for k,v in [("lidl","Lidl"),("aldi","Aldi"),("kaufland","Kaufland"),("edeka","Edeka"),("e center","Edeka"),("e-center","Edeka"),("marktkauf","Edeka"),("netto","Netto"),("rewe","Rewe"),("penny","Penny"),("norma","Norma")]:
        if k in s: return v
    return None
data=None
for attempt in range(12):
    ep=EPS[attempt%len(EPS)]
    try:
        req=urllib.request.Request(ep,data=urllib.parse.urlencode({"data":Q}).encode(),headers={"User-Agent":"einkauf-app (github.com/vampxera/Einkauf)"})
        with urllib.request.urlopen(req,timeout=240) as r:
            j=json.loads(r.read().decode())
        if j.get("elements"): data=j; print("ok",ep,len(j["elements"])); break
        print("leer",ep,j.get("remark"))
    except Exception as e:
        print("fehler",ep,e)
    time.sleep(min(20*(attempt+1),120))
if not data: sys.exit("keine Daten")
out=[]
for e in data["elements"]:
    t=e.get("tags",{}); c=chain(t)
    lat=e.get("lat") or (e.get("center") or {}).get("lat"); lon=e.get("lon") or (e.get("center") or {}).get("lon")
    if not c or lat is None: continue
    street=" ".join(x for x in [t.get("addr:street",""),t.get("addr:housenumber","")] if x)
    out.append([c,street,round(lat,5),round(lon,5)])
out.sort()
if len(out)<300: sys.exit(f"zu wenige Märkte ({len(out)}), abgebrochen")
json.dump({"stand":time.strftime("%d.%m.%Y"),"m":out},open("maerkte.json","w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"))
print("geschrieben:",len(out))
