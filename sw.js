// Einkauf – Service Worker: erst Internet (immer aktuell), sonst Speicher (offline)
const C="einkauf-v1.4";
const SHELL=["./","index.html","manifest.webmanifest","icon-180.png","icon-192.png","icon-512.png","angebote.json","maerkte.json","lib/leaflet.js","lib/leaflet.css"];
self.addEventListener("install",e=>{e.waitUntil(caches.open(C).then(c=>Promise.all(SHELL.map(u=>c.add(new Request(u,{cache:"reload"})).catch(()=>{})))));self.skipWaiting()});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener("fetch",e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=="GET"||u.origin!==location.origin)return;
  if(u.pathname.endsWith("/version.txt"))return; // nur online sinnvoll
  const nav=e.request.mode==="navigate";
  const key=nav?new URL("./",self.registration.scope).href:u.origin+u.pathname;
  e.respondWith((async()=>{
    const cache=await caches.open(C);
    try{
      const r=await Promise.race([fetch(nav?key:u.origin+u.pathname,{cache:"no-cache"}),new Promise((_,x)=>setTimeout(()=>x(new Error("timeout")),5000))]);
      if(r&&r.ok)cache.put(key,r.clone());
      return r;
    }catch(err){
      const m=await cache.match(key);
      if(m)return m;
      if(nav){const i=await cache.match(new URL("index.html",self.registration.scope).href);if(i)return i}
      return Response.error();
    }
  })());
});
