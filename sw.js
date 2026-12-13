const C="einkauf-v2";
const SHELL=["./","index.html","manifest.webmanifest","icon-180.png","icon-192.png","icon-512.png"];
self.addEventListener("install",e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(SHELL)));self.skipWaiting()});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))));self.clients.claim()});
self.addEventListener("fetch",e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=="GET"||u.origin!==location.origin)return;
  // Seite + Angebote: erst Netz (frisch), sonst Cache (offline)
  e.respondWith(fetch(e.request).then(r=>{if(r.ok){const k=u.pathname.endsWith("angebote.json")?new Request(u.origin+u.pathname):e.request;const cp=r.clone();caches.open(C).then(c=>c.put(k,cp))}return r})
    .catch(()=>caches.match(u.pathname.endsWith("angebote.json")?u.origin+u.pathname:e.request,{ignoreSearch:true})));
});
