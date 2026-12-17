/* sw.js – service worker van de comfortcamper-app (geïnstalleerde web-app).
   Altijd eerst het netwerk, zodat een wijziging aan de tools meteen ook in de app staat.
   Zonder verbinding valt hij terug op de laatst bewaarde versie: zo werken de
   laadvermogen-check en eerder bekeken parkingtegels ook offline.
   De campergidsen (/lmc/, …) bewaren zichzelf in de cache "cc-gids" (zie gids/gids.js);
   die cache blijft staan bij een nieuwe versie. */
var VERSIE = 'cc-app-1';
var KERN = ['./', './laadvermogen/', './stijl.css', './inbed.js', './app.js',
  './laadvermogen/reken.js', './laadvermogen/campers.json', './correcties.json',
  './manifest.webmanifest', './app/icoon-192.png'];
var MAX_TEGELS = 400;   // bewaarde parkingtegels (t/…json), oudste eerst weg

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(VERSIE).then(function (c) { return c.addAll(KERN); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (k) {
    return Promise.all(k.filter(function (n) { return n.indexOf('cc-') === 0 && n !== VERSIE && n !== 'cc-tegels' && n !== 'cc-gids'; })
      .map(function (n) { return caches.delete(n); }));
  }).then(function () { return self.clients.claim(); }));
});

function bewaar(naam, req, res) {
  if (!res || !(res.ok || res.type === 'opaque')) return;
  var kopie = res.clone();
  caches.open(naam).then(function (c) {
    c.put(req, kopie);
    if (naam === 'cc-tegels') c.keys().then(function (k) {
      for (var i = 0; i < k.length - MAX_TEGELS; i++) c.delete(k[i]);
    });
  });
}
function netwerkEerst(req, naam) {
  return fetch(req).then(function (res) { bewaar(naam, req, res); return res; })
    .catch(function () {
      return caches.match(req, { ignoreSearch: req.mode === 'navigate' }).then(function (r) {
        return r || Promise.reject(new Error('offline'));
      });
    });
}

self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  var scope = new URL(self.registration.scope);
  if (url.origin === scope.origin && url.pathname.indexOf(scope.pathname) === 0) {
    var tegel = /\/t\/-?\d+\/-?\d+\.json$/.test(url.pathname);
    e.respondWith(netwerkEerst(req, tegel ? 'cc-tegels' : VERSIE));
    return;
  }
  // Leaflet en het Comfortaa-lettertype: ook bewaren voor offline gebruik
  if (/^(cdnjs\.cloudflare\.com|fonts\.googleapis\.com|fonts\.gstatic\.com)$/.test(url.hostname)) {
    e.respondWith(caches.match(req).then(function (r) {
      var vers = fetch(req).then(function (res) { bewaar(VERSIE, req, res); return res; });
      if (r) { vers.catch(function () {}); return r; }
      return vers;
    }));
  }
  // al de rest (kaartachtergrond, zoeken op plaatsnaam, Overpass) gewoon via het netwerk
});
