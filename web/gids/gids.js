/* gids.js – gedeelde werking van de campergidsen (lmc, adria, antilope).
   - bewaart de gids op de gsm (Cache API, cache "cc-gids") zodat hij daarna ook zonder internet opent;
     de eerste keer openen vraagt dus altijd internet;
   - onthoudt welke camper je huurt (tab "mijn camper" in de app);
   - zoeken in de gids, en een #anker opent meteen het juiste onderdeel. */
(function () {
  var html = document.documentElement;
  var camper = html.getAttribute('data-camper');            // bv. "lmc"
  var GIDS = new URL('.', document.currentScript.src).href; // …/gids/
  var pagina = location.href.split('#')[0].split('?')[0];

  try { localStorage.setItem('cc-camper', pagina); } catch (e) {}

  // ---------- offline bewaren ----------
  var status = document.getElementById('status');
  function zeg(t, ok) { if (status) { status.textContent = t; status.classList.toggle('ok', !!ok); } }
  function bewaar() {
    if (!('caches' in window)) { zeg('Je browser kan de gids niet bewaren: open hem met bereik.'); return; }
    var urls = [pagina, GIDS + 'gids.css', GIDS + 'gids.js', GIDS + '../app/logo.png'];
    document.querySelectorAll('img[src]').forEach(function (i) { urls.push(i.src); });
    caches.open('cc-gids').then(function (c) {
      return Promise.all(urls.map(function (u) {
        return fetch(u, { cache: 'no-cache' }).then(function (r) { if (r.ok) return c.put(u, r); });
      }));
    }).then(function () {
      zeg('✓ Deze gids staat nu op je gsm en opent voortaan ook zonder internet (via dezelfde link of de app).', true);
    }).catch(function () {
      caches.match(pagina).then(function (r) {
        zeg(r ? '✓ Je bekijkt de bewaarde versie (geen internet). Ze wordt vernieuwd zodra je weer bereik hebt.'
              : 'Kon de gids niet bewaren. Open hem nog eens met bereik.', !!r);
      });
    });
  }
  if (navigator.onLine === false) {
    zeg('✓ Je bekijkt de bewaarde versie (geen internet).', true);
  } else {
    window.addEventListener('load', bewaar);
  }

  // ---------- anker opent het juiste onderdeel ----------
  function openAnker() {
    var d = location.hash && document.getElementById(location.hash.slice(1));
    if (d && d.tagName === 'DETAILS') { d.open = true; d.scrollIntoView(); }
  }
  window.addEventListener('hashchange', openAnker); openAnker();

  // ---------- zoeken ----------
  var zoek = document.getElementById('zoek'), leeg = document.getElementById('leeg');
  var delen = Array.prototype.slice.call(document.querySelectorAll('details'));
  var bewaardOpen = null;
  function normaal(s) { return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }
  if (zoek) zoek.addEventListener('input', function () {
    var q = normaal(zoek.value.trim());
    if (q && !bewaardOpen) bewaardOpen = delen.map(function (d) { return d.open; });
    var gevonden = 0;
    delen.forEach(function (d, i) {
      var raak = !q || normaal(d.textContent).indexOf(q) >= 0;
      d.hidden = !raak;
      if (q) d.open = raak; else if (bewaardOpen) d.open = bewaardOpen[i];
      if (raak) gevonden++;
    });
    if (!q) bewaardOpen = null;
    leeg.hidden = !q || gevonden > 0;
  });

  // ---------- afdrukken: alles open ----------
  window.addEventListener('beforeprint', function () { delen.forEach(function (d) { d.open = true; }); });
})();
