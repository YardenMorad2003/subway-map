// Election results: the file matches the areas it is drawn on, and no small count is given away.
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs';
const json = f => JSON.parse(fs.readFileSync(new URL('../site/data/' + f, import.meta.url)));

test('election results match the neighborhoods and tracts of the census figures', () => {
  const v = json('votes.json'), p = json('people.json'), n = v.measures.length;
  assert.equal(v.hoods.length, p.hoods.length); assert.equal(v.tracts.length, p.tracts.length); assert.equal(v.places.length, 6); assert.equal(v.counts.length, n);
  for (const rows of [v.hoods, v.tracts, v.places]) for (const r of rows) assert.equal(r.length, n);
  assert.equal(new Set(v.measures.map(m => m.key)).size, n); assert.ok(v.measures.every(m => m.key.startsWith('v_') && !p.measures.some(q => q.key === m.key)));
  v.measures.forEach((m, k) => {
    const [hoods, tracts, places] = v.counts[k]; assert.equal(hoods.length, p.hoods.length); assert.equal(tracts.length, p.tracts.length);
    const base = m.turnout ? 2 : m.names.length + 1, sum = c => c.slice(0, base).reduce((a, b) => a + b, 0);
    for (const [values, counts] of [[v.hoods, hoods], [v.tracts, tracts], [v.places, places]]) values.forEach((row, i) => {
      assert.equal(row[k] === null, counts[i] === null); if (counts[i]) { assert.ok(sum(counts[i]) >= 10, 'no figure for fewer than ten votes'); assert.ok(Math.abs(row[k]) <= 100); }
    });
    const city = places[0]; assert.ok(sum(city) > 500000); if (m.unit === 'lead') { assert.ok(city[0] > city[1], 'the first name has the most votes in the city'); assert.equal(m.pair.length, 2); assert.ok(v.places[0][k] > 0); }
    assert.ok(Math.abs(hoods.reduce((a, c) => a + (c ? sum(c) : 0), 0) - sum(city)) < sum(city) * .001);
  });
});
