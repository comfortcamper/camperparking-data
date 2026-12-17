/* app.js – maakt van de parkingzoeker en de laadvermogen-check één installeerbare
   web-app ("comfortcamper" op het beginscherm van je gsm).
   - In het Wix-kader op comfortcamper.be doet dit script niets.
   - Los geopend registreert het de service worker (sneller laden, offline terugvallen).
   - Als geïnstalleerde app toont het onderaan een tabbalk en blijven de links tussen
     de twee tools in de app in plaats van naar de website te springen.
   - Wie een campergids (/lmc/, /adria/, /antilope/) opende, krijgt de tab "mijn camper". */
(function () {
  var ingebed; try { ingebed = window.top !== window.self; } catch (e) { ingebed = true; }
  if (ingebed) return;

  var script = document.currentScript;
  var BASIS = new URL('.', script ? script.src : location.href).href;   // …/camperparking-data/
  var SITE = 'https://www.comfortcamper.be/';

  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register(BASIS + 'sw.js', { scope: BASIS }).catch(function () {});
    });
  }

  var params = new URLSearchParams(location.search);
  try { if (params.get('bron') === 'app') sessionStorage.setItem('cc-app', '1'); } catch (e) {}
  var alsApp = (window.matchMedia && matchMedia('(display-mode: standalone)').matches) ||
    navigator.standalone === true || (function () { try { return sessionStorage.getItem('cc-app') === '1'; } catch (e) { return false; } })();
  if (!alsApp) return;

  // De installatiepagina zelf is geen app-scherm: meteen door naar de parkingzoeker.
  if (document.documentElement.hasAttribute('data-installeer')) { location.replace(BASIS + '?bron=app'); return; }

  var gids = /\/(lmc|adria|antilope)\/?$/.test(location.pathname);
  var hier = gids ? 'camper' : location.pathname.indexOf('/laadvermogen') >= 0 ? 'laadvermogen' : 'parkings';
  var mijnCamper = null; try { mijnCamper = localStorage.getItem('cc-camper'); } catch (e) {}
  var TABS = [
    { id: 'parkings', tekst: 'parkings', href: BASIS,
      ico: '<path d="M6 3h7a5 5 0 0 1 0 10H9v8H6zM9 6v4h4a2 2 0 0 0 0-4z"/>' },
    { id: 'laadvermogen', tekst: 'laadvermogen', href: BASIS + 'laadvermogen/',
      ico: '<path d="M12 3a3 3 0 0 1 2.8 4H19l2 14H3L5 7h4.2A3 3 0 0 1 12 3zm0 2a1 1 0 1 0 0 2 1 1 0 0 0 0-2z"/>' },
    { id: 'camper', tekst: 'mijn camper', href: mijnCamper, alleenMet: mijnCamper,
      ico: '<path d="M4 3h12a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H4zm3 4v2h8V7zm0 4v2h8v-2zm0 4v2h5v-2zM19 6h1a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-1z"/>' },
    { id: 'huren', tekst: 'camper huren', href: SITE + '?utm_source=app', extern: true,
      ico: '<path d="M2 16V7a2 2 0 0 1 2-2h11l4 4h1a2 2 0 0 1 2 2v5h-2a3 3 0 0 1-6 0H9a3 3 0 0 1-6 0zm3 0a1 1 0 1 0 2 0 1 1 0 0 0-2 0zm10 0a1 1 0 1 0 2 0 1 1 0 0 0-2 0zM5 8v3h5V8z"/>' }
  ];

  var st = document.createElement('style');
  st.textContent =
    'html.app body{padding-bottom:calc(64px + env(safe-area-inset-bottom))}' +
    '.cc-tabs{position:fixed;left:0;right:0;bottom:0;z-index:2000;display:flex;background:#fff;' +
      'border-top:1px solid #d9d9d9;padding-bottom:env(safe-area-inset-bottom);font-family:Arial,Helvetica,sans-serif}' +
    '.cc-tabs a{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;' +
      'height:60px;color:#595959;text-decoration:none;font-size:13px;-webkit-tap-highlight-color:transparent}' +
    '.cc-tabs a svg{width:24px;height:24px;fill:currentColor;fill-rule:evenodd}' +
    '.cc-tabs a[aria-current=page]{color:#000;font-weight:700}' +
    '.cc-tabs a[aria-current=page] svg{fill:#DAA520}' +
    'html.app .wrap{padding-top:calc(12px + env(safe-area-inset-top))}';
  document.head.appendChild(st);

  function bouw() {
    document.documentElement.classList.add('app');
    var nav = document.createElement('nav');
    nav.className = 'cc-tabs'; nav.setAttribute('aria-label', 'comfortcamper-app');
    nav.innerHTML = TABS.filter(function (t) { return !('alleenMet' in t) || t.alleenMet; }).map(function (t) {
      return '<a href="' + t.href + '"' + (t.extern ? ' target="_blank" rel="noopener"' : '') +
        (t.id === hier ? ' aria-current="page"' : '') + '><svg viewBox="0 0 24 24" aria-hidden="true">' + t.ico + '</svg>' + t.tekst + '</a>';
    }).join('');
    document.body.appendChild(nav);
  }
  if (document.body) bouw(); else document.addEventListener('DOMContentLoaded', bouw);

  // Links naar de tool-pagina's op de website blijven in de app (met hun ?h=… e.d.).
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a) return;
    var u; try { u = new URL(a.href); } catch (x) { return; }
    if (!/(^|\.)comfortcamper\.be$/.test(u.hostname)) return;
    var naar = /^\/camperparking\/?$/.test(u.pathname) ? BASIS : /^\/laadvermogen\/?$/.test(u.pathname) ? BASIS + 'laadvermogen/' : null;
    if (!naar) { a.target = '_blank'; return; }   // andere sitepagina's: in de browser openen
    e.preventDefault();
    location.href = naar + u.search;
  }, true);
})();
