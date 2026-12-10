// Service worker — Relevamiento Viñedo (app shell offline).
// Subir VERSION en cada cambio publicado para que los equipos actualicen.
const VERSION = 'relev-vid-v2.19';
const SHELL = ['/', '/manifest.webmanifest', '/logo.png', '/logo-mark.png', '/icon-192.png', '/icon-512.png'];
const NAV_TIMEOUT_MS = 4000;   // con señal débil, a los 4 s usa la copia local

self.addEventListener('install', e => {
  // cache: 'reload' = siempre desde la red (no del caché del navegador), así la copia local es la versión nueva.
  // skipWaiting: el service worker nuevo toma el control enseguida; la página decide cuándo recargar
  // (espera a que no haya formularios a medio completar).
  e.waitUntil(caches.open(VERSION)
    .then(c => c.addAll(SHELL.map(u => new Request(u, { cache: 'reload' }))))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// La página pregunta la versión del service worker (para saber si hay que recargar)
self.addEventListener('message', e => {
  if (e.data === 'version' && e.ports[0]) e.ports[0].postMessage({ version: VERSION });
});

// Una respuesta "redirected" no puede entregarse a una navegación: se reconstruye.
async function limpia(res) {
  if (!res.redirected) return res;
  const body = await res.blob();
  return new Response(body, { status: res.status, statusText: res.statusText, headers: res.headers });
}

self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin) return;   // Apps Script va directo a la red

  // Navegación (abrir la app, refrescar, cualquier ruta): red primero, copia local si no hay señal
  if (req.mode === 'navigate') {
    e.respondWith((async () => {
      const cache = await caches.open(VERSION);
      try {
        const res = await Promise.race([
          fetch(req),
          new Promise((_, rej) => setTimeout(() => rej(new Error('timeout')), NAV_TIMEOUT_MS))
        ]);
        if (res.type === 'opaqueredirect') return res;        // ej. /index.html → / (lo sigue el navegador)
        if (!res.ok) throw new Error('HTTP ' + res.status);
        const ok = await limpia(res);
        cache.put('/', ok.clone());
        return ok;
      } catch (err) {
        return (await cache.match('/')) || Response.error();
      }
    })());
    return;
  }

  // Recursos estáticos: copia local primero
  e.respondWith(
    caches.match(req, { ignoreSearch: true }).then(hit => hit ||
      fetch(req).then(res => {
        if (res.ok && !res.redirected) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(req, copy)); }
        return res;
      }))
  );
});
