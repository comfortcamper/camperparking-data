/* element.js – custom element voor de Wix-site comfortcamper.be.
   In Wix: Inbedden > Aangepast element > Server-URL
     https://comfortcamper.github.io/camperparking-data/element.js
   met tagnaam  cc-laadvermogen  of  cc-parkingzoeker.
   Het element zet de tool in een kader dat zo hoog wordt als de tool zelf
   (de tool meldt zijn hoogte via inbed.js). De Wix-pagina groeit mee, er is
   maar één schuifbalk. Parameters in het adres van de Wix-pagina (bv. ?h=3,1)
   gaan door naar de tool. */
(function () {
  var BASIS = 'https://comfortcamper.github.io/camperparking-data/';
  // De tools draaien op GitHub Pages; met het eigen adres app.comfortcamper.be stuurt
  // comfortcamper.github.io/camperparking-data/ door naar daar. Beide herkomsten zijn goed.
  var HERKOMST = ['https://comfortcamper.github.io', 'https://app.comfortcamper.be'];
  var TOOLS = {
    'cc-laadvermogen': { pad: 'laadvermogen/', titel: 'Laadvermogen-check voor campers', start: 1700 },
    'cc-parkingzoeker': { pad: '', titel: 'Parkingzoeker voor campers, zoeken op hoogte', start: 560 }
  };
  var KOP = 90; // ruimte boven een doel bij scrollen (Wix-kop)

  function maak(cfg) {
    return class extends HTMLElement {
      connectedCallback() {
        if (this._kader) return;
        var self = this;
        var f = document.createElement('iframe');
        f.src = BASIS + cfg.pad + (location.search || '');
        f.title = cfg.titel;
        f.setAttribute('allow', 'geolocation; clipboard-write');
        f.setAttribute('scrolling', 'no');
        f.style.cssText = 'display:block;width:100%;border:0;overflow:hidden;height:' + cfg.start + 'px';
        this.style.display = 'block';
        this.style.width = '100%';
        this.style.flex = '0 0 auto';
        this.appendChild(f);
        // Wix geeft het element 'width:auto' (krimpt tot 300 px) en centreert het in het raster.
        // De breedte volgt uit de afstand tot de linkerrand.
        this._breedte = function () {
          var vak = self.parentElement, raster = vak && vak.parentElement;
          if (!raster) return;
          // Echte afstand tot de linkerrand van het raster (marge + Wix 'left'-verschuiving,
          // die op gsm 20 px is); rechts evenveel ruimte laten.
          var links = vak.getBoundingClientRect().left - raster.getBoundingClientRect().left - raster.clientLeft;
          if (raster.clientWidth < 768) {
            // gsm: volle breedte, de tool houdt zelf 5 px ruimte (stijl.css)
            self.style.marginLeft = (-Math.round(Math.max(0, links))) + 'px';
            self.style.width = raster.clientWidth + 'px';
            return;
          }
          self.style.marginLeft = '';
          var w = Math.round(raster.clientWidth - 2 * Math.max(0, links));
          self.style.width = w > 200 ? w + 'px' : '100%';
        };
        this._breedte();
        this._kader = f;
        this._bericht = function (e) {
          if (HERKOMST.indexOf(e.origin) < 0 || e.source !== f.contentWindow || !e.data) return;
          var d = e.data;
          if (d.cc === 'hoogte' && d.h > 0) {
            f.style.height = Math.min(d.h, 60000) + 'px';
          } else if (d.cc === 'scroll') {
            var y = window.scrollY + f.getBoundingClientRect().top + (+d.top || 0);
            if (d.blok === 'center') y -= (window.innerHeight - (+d.h || 0)) / 2;
            else if (d.blok === 'end') y -= window.innerHeight - (+d.h || 0) - 16;
            else y -= KOP;
            window.scrollTo({ top: Math.max(0, y), behavior: 'smooth' });
          }
        };
        window.addEventListener('message', this._bericht);
        // breedte gewijzigd (gsm draaien): hoogte opnieuw vragen
        this._rs = function () { self._breedte(); try { f.contentWindow.postMessage({ cc: 'vraag' }, '*'); } catch (e) {} };
        window.addEventListener('resize', this._rs);
      }
      disconnectedCallback() {
        window.removeEventListener('message', this._bericht);
        window.removeEventListener('resize', this._rs);
        if (this._kader) this._kader.remove();
        this._kader = null;
      }
    };
  }
  Object.keys(TOOLS).forEach(function (tag) {
    if (!customElements.get(tag)) customElements.define(tag, maak(TOOLS[tag]));
  });
})();
