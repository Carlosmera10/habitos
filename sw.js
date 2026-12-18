// Service worker de Hábitos
// - Primero intenta descargar de internet (así siempre ves la última versión);
//   solo si no hay conexión usa la copia guardada.
// - Solo guarda en su caché los archivos propios de la app (la lista FILES, dentro de su carpeta);
//   nada de otras apps de carlosmera10.github.io ni de otras webs.
// - Si cambias este archivo, sube antes el número de CACHE.
const CACHE = "habitos-v2";
const FILES = ["./", "index.html", "app.webmanifest", "icon-192.png", "icon-512.png"];
const SCOPE = new URL("./", self.location).href;                  // …/habitos/
const OWN = new Set(FILES.map(f => new URL(f, SCOPE).href));        // direcciones exactas que se pueden guardar

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES.map(f => new Request(f, { cache: "reload" })))));
  self.skipWaiting();
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(k => k.startsWith("habitos-") && k !== CACHE).map(k => caches.delete(k))   // solo las cachés antiguas de esta app
  )));
  self.clients.claim();
});

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  const key = url.origin + url.pathname;                             // sin «?…»: la misma copia para index.html?nosw
  if (!OWN.has(key)) return;                                        // lo demás (Habitica, GitHub, otras apps): ni se toca ni se guarda

  // Archivos de la app: primero internet; sin conexión, la copia guardada.
  e.respondWith(
    fetch(req, { cache: "no-store" })
      .then(res => {
        if (res.ok && res.type === "basic") {
          const copy = res.clone();
          caches.open(CACHE).then(c => c.put(key, copy));
        }
        return res;
      })
      .catch(() => caches.match(key).then(r => r || caches.match(new URL("index.html", SCOPE).href)))
  );
});
