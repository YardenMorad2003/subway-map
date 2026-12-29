// The small things of job 255 (cellar doors, door air conditioners, ice chests) build with the shops' kit and stay small.
import test from 'node:test'; import assert from 'node:assert/strict';
import { GLASS, cellar, chest, cooler, pole } from '../site/js/shop-life.js';
const kit = () => ({ n: 0, low: 9, high: -9, small: false, box(u, U, y, Y) { this.n += 10; this.low = Math.min(this.low, y); this.high = Math.max(this.high, Y); }, face(p) { this.n += p.length - 2; for (const q of p) this.high = Math.max(this.high, q[1]); }, tube() { this.n += 8; }, round() { this.n += 20; } }), M = { METAL: 1, MATT: 2, PAINT: 3, RIBS: 4 }, luck = q => (Math.sin(q * 12.9898) * 43758.5453) % 1 * .5 + .5;
test('cellar doors lie flat: nobody trips over more than 7 cm', () => { const k = kit(); cellar(k, M, 2, .14, luck); assert.ok(k.n > 0 && k.n < 250); assert.ok(k.high <= .07); assert.ok(k.low >= 0); });
test('an air conditioner over a door hangs above head height', () => { const k = kit(); cooler(k, M, 1, 2.30, .035, luck); assert.ok(k.low >= 2.3 && k.high < 2.75 && k.n < 80); });
test('an ice chest is waist high and says where its word goes', () => { const k = kit(), [u, y, o] = chest(k, M, 3, .12, luck); assert.equal(u, 3); assert.ok(y > .3 && y < 1 && o > .7); assert.ok(k.high < 1.3 && k.n < 150); });
test('a barber pole sits between chest and head height', () => { const k = kit(); pole(k, M, .2, 1.42, .1); assert.ok(k.high < 2.4 && k.n > 100 && k.n < 400); });
test('letters on shop glass are short trade words in capitals', () => { for (const [k, l] of Object.entries(GLASS)) for (const t of l) { assert.ok(t.length <= 34, t); assert.match(t, /^[A-Z0-9 ·\-]+$/, k + ': ' + t); } });
