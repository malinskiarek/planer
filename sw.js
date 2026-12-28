// Po każdej zmianie w plikach aplikacji zwiększ numer wersji tutaj i w index.html (VER).
const V='planer-v7';
const FILES=['./','index.html','fonts.css','manifest.webmanifest','icon-180.png','icon-512.png','hero.webp','hero-still.webp'];
self.addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('planer-')&&x!==V).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET'||!r.url.startsWith(self.registration.scope))return;
 e.respondWith(caches.open(V).then(c=>c.match(r.mode==='navigate'?'index.html':r,{ignoreSearch:true})).then(m=>m||fetch(r)))});
