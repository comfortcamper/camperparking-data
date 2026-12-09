// Rekenregels van de laadvermogen-check. Los van de pagina, zodat tests/test_laadvermogen.js ze kan nakijken.
// Werkt in de browser (window.Reken) en in Node (require).
(function (root) {
  'use strict';

  // Massa in rijklare toestand (EU 2021/535): bestuurder 75 kg, brandstof 90%, water op rijstand, één volle gasfles.
  var BESTUURDER_IN_RIJKLAAR = 75;
  var BRANDSTOF_IN_RIJKLAAR = 0.9;
  var DIESEL_KG_PER_L = 0.84;

  function getal(v) { var n = parseFloat(String(v == null ? '' : v).replace(',', '.')); return isFinite(n) ? n : 0; }

  // camper: {mtm, rijklaar, lengte, zitplaatsen, brandstof, water, waterRijklaar, vuilwater, gasRijklaar}
  // reis:   {personen:[kg], brandstofPct, water, vuilPct, toilet, gasKg, gasN, items:[{kg, aan}], kogeldruk, tolerantie}
  function bereken(c, r) {
    var basis = c.rijklaar * (1 + getal(r.tolerantie) / 100);
    var personen = 0;
    (r.personen || []).forEach(function (kg, i) { personen += getal(kg) - (i === 0 ? BESTUURDER_IN_RIJKLAAR : 0); });
    var waterMee = Math.min(getal(r.water), c.water);
    var brandstof = c.brandstof * (getal(r.brandstofPct) / 100 - BRANDSTOF_IN_RIJKLAAR) * DIESEL_KG_PER_L;
    var vloeistof = brandstof + (waterMee - c.waterRijklaar) + c.vuilwater * getal(r.vuilPct) / 100 + getal(r.toilet);
    var gas = getal(r.gasKg) * getal(r.gasN) - c.gasRijklaar;
    var spullen = getal(r.kogeldruk);
    (r.items || []).forEach(function (it) { if (it.aan) spullen += getal(it.kg); });
    var totaal = basis + personen + vloeistof + gas + spullen;
    return {
      basis: basis, personen: personen, vloeistof: vloeistof, gas: gas, spullen: spullen,
      totaal: totaal, marge: c.mtm - totaal, waterMee: waterMee,
      // EU 2021/535: na 75 kg per passagiersplaats moet er minstens 10 × (zitplaatsen + lengte in m) kg overblijven
      minimumNuttig: 10 * (c.zitplaatsen + c.lengte),
      brochureVrij: c.mtm - c.rijklaar - 75 * (c.zitplaatsen - 1)
    };
  }

  // Rijbewijzen: m = MTM camper, t = MTM aanhanger, nieuw = 4.250 kg-regel (richtlijn (EU) 2025/2205) meerekenen
  function rijbewijsOk(soort, m, t, nieuw) {
    if (nieuw && m <= 4250 && m + t <= 5000) return true;
    var klein = t <= 750;
    switch (soort) {
      case 'B': return m <= 3500 && (klein || m + t <= 3500);
      case 'B96': return m <= 3500 && (klein || m + t <= 4250);
      case 'BE': return m <= 3500 && t <= 3500;
      case 'C1': return (m <= 7500 && klein) || rijbewijsOk('B', m, t, false);
      case 'C1E': return m <= 7500 && m + t <= 12000;
    }
    return false;
  }
  var NAMEN = { B: 'B', B96: 'B met code 96', BE: 'BE', C1: 'C1', C1E: 'C1E' };
  function rijbewijsNodig(m, t, nieuw) {
    if (nieuw && m > 3500 && m <= 4250 && m + t <= 5000) return 'B met code 96.02';
    var lijst = ['B', 'B96', 'BE', 'C1', 'C1E'];
    for (var i = 0; i < lijst.length; i++) if (rijbewijsOk(lijst[i], m, t, false)) return NAMEN[lijst[i]];
    return 'C of CE';
  }

  // Oordeel: 'ok' past, 'krap' minder dan 50 kg marge, 'nee' te zwaar of niet toegelaten
  function oordeel(c, r, res, rijbewijs, aanhanger, nieuw) {
    if (res.marge < 0) return { s: 'nee', t: 'te zwaar' };
    if ((r.personen || []).length > c.zitplaatsen) return { s: 'nee', t: 'te weinig zitplaatsen' };
    if (!rijbewijsOk(rijbewijs, c.mtm, getal(aanhanger), nieuw)) return { s: 'nee', t: 'rijbewijs volstaat niet' };
    if (res.marge < 50) return { s: 'krap', t: 'krap' };
    return { s: 'ok', t: 'past' };
  }

  // campers.json-item naar rekenwaarden; geschatte of ontbrekende waarden krijgen een standaard en komen in 'geschat'
  var STANDAARD = { mtm: 3500, rijklaar: 2900, lengte: 7, zitplaatsen: 4, brandstof: 75, water: 100, waterRijklaar: 20, vuilwater: 90 };
  function uitLijst(item) {
    var c = { gasRijklaar: 16 }, geschat = [];
    Object.keys(STANDAARD).forEach(function (k) {
      var v = item.waarden && item.waarden[k];
      if (v && getal(v.w) > 0) { c[k] = getal(v.w); if (v.geschat) geschat.push(k); }
      else { c[k] = STANDAARD[k]; geschat.push(k); }
    });
    var g = item.waarden && item.waarden.gasRijklaar;
    if (g && getal(g.w) >= 0 && g.w !== undefined) { c.gasRijklaar = getal(g.w); if (g.geschat) geschat.push('gasRijklaar'); }
    var h = item.waarden && item.waarden.hoogte;
    c.hoogte = h && getal(h.w) > 0 ? getal(h.w) : null;
    c.geschat = geschat;
    return c;
  }

  var api = { bereken: bereken, rijbewijsOk: rijbewijsOk, rijbewijsNodig: rijbewijsNodig, oordeel: oordeel, uitLijst: uitLijst, STANDAARD: STANDAARD, NAMEN: NAMEN };
  if (typeof module === 'object' && module.exports) module.exports = api; else root.Reken = api;
})(typeof window !== 'undefined' ? window : this);
