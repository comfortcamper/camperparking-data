// Tests voor de laadvermogen-check: rekenregels en de camperlijst. Draaien met: node --test tests/
const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const fs = require('node:fs');
const R = require(path.join(__dirname, '..', 'web', 'laadvermogen', 'reken.js'));
const lijst = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'web', 'laadvermogen', 'campers.json'), 'utf8'));

const camper = { mtm: 3500, rijklaar: 2900, lengte: 7, zitplaatsen: 4, brandstof: 90, water: 100, waterRijklaar: 20, vuilwater: 90, gasRijklaar: 16 };
const leeg = { personen: [75], brandstofPct: 90, water: 20, vuilPct: 0, toilet: 0, gasKg: 16, gasN: 1, items: [], kogeldruk: 0, tolerantie: 0 };

test('zelfde lading als rijklaar geeft precies het rijklare gewicht', () => {
  const r = R.bereken(camper, leeg);
  assert.strictEqual(Math.round(r.totaal), 2900);
  assert.strictEqual(Math.round(r.marge), 600);
});

test('passagiers, water, volle tank, gas en bagage tellen mee', () => {
  const r = R.bereken(camper, Object.assign({}, leeg, {
    personen: [85, 70], brandstofPct: 100, water: 100, gasN: 2, items: [{ kg: 30, aan: true }, { kg: 50, aan: false }]
  }));
  // 2900 + 10 + 70 + 90*0,1*0,84 + 80 + 16 + 30
  assert.strictEqual(Math.round(r.totaal * 100) / 100, 2900 + 10 + 70 + 7.56 + 80 + 16 + 30);
});

test('water wordt begrensd tot de tank', () => {
  const r = R.bereken(camper, Object.assign({}, leeg, { water: 500 }));
  assert.strictEqual(r.waterMee, 100);
});

test('tolerantie van 5% verhoogt het rijklare gewicht', () => {
  assert.strictEqual(Math.round(R.bereken(camper, Object.assign({}, leeg, { tolerantie: 5 })).basis), 3045);
});

test('wettelijk minimum laadvermogen 10 × (zitplaatsen + lengte)', () => {
  assert.strictEqual(R.bereken(camper, leeg).minimumNuttig, 110);
});

test('rijbewijsregels', () => {
  assert.ok(R.rijbewijsOk('B', 3500, 0, false));
  assert.ok(R.rijbewijsOk('B', 3500, 750, false));
  assert.ok(!R.rijbewijsOk('B', 3500, 1000, false));
  assert.ok(R.rijbewijsOk('B96', 3000, 1200, false));
  assert.ok(!R.rijbewijsOk('B96', 3500, 1000, false));
  assert.ok(R.rijbewijsOk('BE', 3500, 2000, false));
  assert.ok(!R.rijbewijsOk('B', 3850, 0, false));
  assert.ok(R.rijbewijsOk('B', 3850, 0, true));          // nieuwe 4.250 kg-regel
  assert.ok(!R.rijbewijsOk('B', 4400, 0, true));
  assert.ok(R.rijbewijsOk('C1', 4400, 0, false));
  assert.strictEqual(R.rijbewijsNodig(3500, 0, false), 'B');
  assert.strictEqual(R.rijbewijsNodig(3500, 1000, false), 'BE');
  assert.strictEqual(R.rijbewijsNodig(3850, 0, false), 'C1');
  assert.strictEqual(R.rijbewijsNodig(3850, 0, true), 'B met code 96.02');
});

test('oordeel', () => {
  const r = R.bereken(camper, leeg);
  assert.strictEqual(R.oordeel(camper, leeg, r, 'B', 0, false).s, 'ok');
  assert.strictEqual(R.oordeel(camper, leeg, Object.assign({}, r, { marge: 30 }), 'B', 0, false).s, 'krap');
  assert.strictEqual(R.oordeel(camper, leeg, Object.assign({}, r, { marge: -1 }), 'B', 0, false).s, 'nee');
  assert.strictEqual(R.oordeel(camper, Object.assign({}, leeg, { personen: [1, 1, 1, 1, 1] }), r, 'B', 0, false).s, 'nee');
});

test('camperlijst: elke waarde heeft een bron of is gemarkeerd', () => {
  const ids = new Set();
  assert.ok(lijst.campers.length > 0);
  for (const c of lijst.campers) {
    assert.ok(c.id && c.merk && c.model, 'id, merk en model nodig');
    assert.ok(!ids.has(c.id), 'dubbel id ' + c.id);
    ids.add(c.id);
    assert.ok(Array.isArray(c.bronnen) && c.bronnen.length, c.id + ' heeft geen bronnen');
    const nrs = new Set(c.bronnen.map(b => b.nr));
    c.bronnen.forEach(b => assert.match(b.url, /^https:\/\//, c.id + ': bron zonder https-adres'));
    for (const [k, v] of Object.entries(c.waarden)) {
      assert.ok(typeof v.w === 'number' && v.w >= 0, c.id + '.' + k + ' is geen getal');
      assert.ok(v.geschat || v.eigen || nrs.has(v.b), c.id + '.' + k + ' heeft geen bron');
    }
    assert.ok(c.waarden.mtm && c.waarden.rijklaar, c.id + ' mist MTM of rijklaar');
    assert.ok(c.waarden.rijklaar.w < c.waarden.mtm.w, c.id + ': rijklaar niet lager dan MTM');
  }
});

test('onze drie huurcampers staan erin', () => {
  const huur = lijst.campers.filter(c => c.huur).map(c => c.huur).sort();
  assert.deepStrictEqual(huur, ['buscamper', 'minicamper', 'mobilhome']);
});
