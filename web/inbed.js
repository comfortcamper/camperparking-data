/* inbed.js – draait in de tool zelf (parkingzoeker, laadvermogen-check).
   Staat de tool in het comfortcamper-element op de Wix-site, dan geeft dit
   script telkens de echte hoogte door, zodat het kader meegroeit en er geen
   tweede schuifbalk is. Los geopend doet het niets. */
(function () {
  if (window.parent === window) return;
  var html = document.documentElement;
  html.classList.add('ingebed');
  var st = document.createElement('style');
  st.textContent = 'html.ingebed,html.ingebed body{overflow:hidden}';
  document.head.appendChild(st);

  function meld(data) { try { window.parent.postMessage(data, '*'); } catch (e) {} }

  var laatste = 0;
  // Uitklappers (bv. de filterlijst) zweven over de pagina en tellen niet mee in de hoogte
  // van body; die nemen we er apart bij, anders snijdt het kader ze af.
  var ZWEVEND = '.fmenu, [role=menu], [role=listbox], .zwevend';
  function hoogte() {
    var b = document.body; if (!b) return 0;
    var cs = getComputedStyle(b), y = window.scrollY || 0;
    var h = b.getBoundingClientRect().height + parseFloat(cs.marginTop) + parseFloat(cs.marginBottom);
    var z = document.querySelectorAll(ZWEVEND);
    for (var i = 0; i < z.length; i++) {
      if (z[i].hidden || !z[i].offsetHeight) continue;
      h = Math.max(h, z[i].getBoundingClientRect().bottom + y + 12);
    }
    return Math.ceil(h);
  }
  function stuur(forceer) {
    var h = hoogte();
    if (!h || (!forceer && Math.abs(h - laatste) < 2)) return;
    laatste = h; meld({ cc: 'hoogte', h: h });
  }
  function start() {
    if ('ResizeObserver' in window) new ResizeObserver(function () { stuur(); }).observe(document.body);
    else setInterval(stuur, 500);
    // een uitklapper die open- of dichtgaat verandert body niet: daarom ook hierop letten
    var wacht = false;
    new MutationObserver(function () {
      if (wacht) return; wacht = true;
      requestAnimationFrame(function () { wacht = false; stuur(); });
    }).observe(document.body, { subtree: true, attributes: true, attributeFilter: ['hidden', 'open', 'aria-expanded', 'class'] });
    stuur(true);
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
  window.addEventListener('load', function () { stuur(true); });
  window.addEventListener('message', function (e) {
    if (e.source === window.parent && e.data && e.data.cc === 'vraag') stuur(true);
  });

  // In een kader zonder eigen schuifbalk moet de Wix-pagina zelf scrollen.
  Element.prototype.scrollIntoView = function (o) {
    var r = this.getBoundingClientRect();
    var blok = (o && typeof o === 'object' && o.block) || (o === false ? 'end' : 'start');
    meld({ cc: 'scroll', top: r.top, h: r.height, blok: blok });
  };
})();
