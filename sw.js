// Po każdej zmianie w plikach aplikacji zwiększ numer wersji tutaj i w src/index.html (VER), a potem uruchom: python3 src/build.py
const V='planer-v11';
const FILES=['./','index.html','en.html','uk.html','fonts.css','manifest.webmanifest','ikona-tancerka-180.png','ikona-tancerka-512.png','hero.webp','hero-still.webp'];
self.addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('planer-')&&x!==V).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET'||!r.url.startsWith(self.registration.scope))return;
 e.respondWith(caches.open(V).then(c=>c.match(r.mode==='navigate'?(/\/(en|uk)\.html$/.exec(new URL(r.url).pathname)?.[0].slice(1)||'index.html'):r,{ignoreSearch:true})).then(m=>m||fetch(r)))});
