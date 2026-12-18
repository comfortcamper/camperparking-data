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

  // ---------- iconen op de hoofdstuktegels (op id; onbekend id: het nummer blijft staan) ----------
  var ICOON = {
    welkom:'<path d="M3 11l9-7 9 7v9H3z"/><path d="M10 20v-5h4v5"/>',
    vertrek:'<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 9l1.5 1.5L12 8M8 15l1.5 1.5L12 14M14 9h2M14 15h2"/>',
    rijden:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2.5"/><path d="M3.5 10h6M14.5 10h6M12 14.5V21"/>',
    water:'<path d="M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z"/>',
    toilet:'<path d="M7 3h6v8H7z"/><path d="M4 11h15a6 6 0 0 1-6 6h-1l1 4H8l1-4.3A5 5 0 0 1 4 11z"/>',
    verwarming:'<path d="M12 21a6 6 0 0 0 6-6c0-4-3-6-4-10-2 2-3 4-3 6-1-1-2-2-2-3-2 2-3 4-3 7a6 6 0 0 0 6 6z"/>',
    'gas-stroom':'<path d="M9 2v5M15 2v5M6 7h12v4a6 6 0 0 1-12 0zM12 17v5"/>',
    keuken:'<circle cx="10" cy="13" r="6"/><path d="M16 13h6M8 4c0 1 1 1 1 2M12 4c0 1 1 1 1 2"/>',
    probleem:'<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/>',
    inventaris:'<path d="M3 8l9-5 9 5v8l-9 5-9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
    weg:'<circle cx="8" cy="12" r="4"/><path d="M12 12h9M18 12v3M21 12v3"/>',
    terug:'<path d="M9 14l-5-5 5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>'
  };
  document.querySelectorAll('.tegels > details').forEach(function (d) {
    var nr = d.querySelector('summary .nr');
    if (nr && ICOON[d.id]) nr.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' + ICOON[d.id] + '</svg>';
    d.addEventListener('toggle', function () {           // open hoofdstuk: in beeld brengen
      if (d.open && !(zoek && zoek.value.trim())) d.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });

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
