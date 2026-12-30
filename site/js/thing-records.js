// What the city's own lists have and the map lacked until they were checked against each other: drinking fountains in parks, tables in the parking lane, tall phone poles, leaning bars at bus stops, trash cans that press, restroom signs.
// Where they stand: site/data/records.json, made by tools/things/records.mjs, which says what is known. Their looks are ours, simplified from what stands in New York, sizes by eye; no operator's or maker's name.
//
// As in thing-shapes.js: metres, x to the front of the thing, y up, z to the right.
import { KINDS, MADE } from './thing-shapes.js';
import './thing-fine.js';   // so that these numbers follow those

const { MATT, PAINT, METAL, GLASS, PRINT, LIT, SIGN, COAT, RUBBER } = MADE, { cos, sin, PI } = Math, STEEL = '#a9afb2', DARK = '#26292b', WOOD = ['#7a6855', '#6f5f4d', '#85735e'];
const kind = (name, draw) => { KINDS.push({ name, draw }); return KINDS.length - 1; };

/** A drinking fountain of a park: a concrete post with a steel bowl, a lower bowl at its side for children, a drain in the ground. */
export const FOUNTAIN = kind('drinking fountain', (k, fine) => {
  const n = fine ? 12 : 6, stone = '#75716a'; k.turned(0, 0, fine ? [[.23, 0], [.23, .07], [.16, .11], [.14, .64], [.18, .76]] : [[.2, 0], [.15, .76]], n, stone, MATT); k.turned(0, 0, [[.18, .76], [.25, .83], [.255, .89], [.235, .895], [.10, .85], [0, .845]].filter((_, i) => fine || i % 2 === 0 || i > 4), n, STEEL, METAL);
  k.turned(0, .40, fine ? [[.10, 0], [.085, .50], [.12, .56], [.19, .62], [.195, .67], [.175, .675], [.08, .64], [0, .635]] : [[.1, 0], [.09, .55], [.19, .67], [0, .65]], n, STEEL, METAL); if (!fine) return;
  for (const [y, z] of [[.89, 0], [.67, .40]]) { k.pipe([[-.13, y - .02, z], [-.13, y + .07, z], [-.09, y + .10, z], [-.045, y + .09, z]], .012, 5, '#c4c9cb', METAL, 'b'); k.box(.20, .235, y - .08, y - .035, z - .035, z + .035, '#c4c9cb', METAL, 'x'); }
  k.box(-.07, .07, .18, .24, .10, .33, STEEL, METAL, 'zZ'); k.box(.30, .62, 0, .008, -.16, .16, '#53575a', METAL, 'y'); for (let i = 0; i < 6; i++) k.box(.33 + i * .05, .35 + i * .05, .008, .010, -.13, .13, '#1b1d1e', MATT, 'y');
});

const crown = (k, fine, ads) => {   // the tall pole for phone signals: a kiosk below, three grey drums above it, about 10 m in all
  const skin = '#8d9397', n = fine ? 14 : 6; k.box(-.42, .42, 0, 3.0, -.17, .17, skin, METAL, 'yY'); k.box(-.45, .45, 3.0, 3.10, -.20, .20, '#6d7377', METAL);
  if (ads) for (const d of [-1, 1]) { k.face([[-.37, 1.05, d * .174], [.37, 1.05, d * .174], [.37, 2.8, d * .174], [-.37, 2.8, d * .174]], '#090a0b', GLASS, [0, 2, 0]); k.print([[-.32 * d, 1.28, d * .179], [.32 * d, 1.28, d * .179], [.32 * d, 2.40, d * .179], [-.32 * d, 2.40, d * .179]], d > 0 ? 0 : 12, LIT); }
  for (const [y, Y, r] of [[3.1, 5.0, .20], [5.05, 7.3, .235], [7.35, 9.75, .235]]) k.turned(0, 0, [[r, y], [r, Y]], n, skin, METAL, 'ab'); if (!fine) return;
  for (const y of [5.0, 7.3]) k.turned(0, 0, [[.17, y - .01], [.17, y + .06]], n, '#4c5154', MATT); k.turned(0, 0, [[.235, 9.75], [.20, 9.80]], n, '#6d7377', METAL, 'b'); for (let i = 0; i < 9; i++) k.turned(0, 0, [[.237, 5.3 + i * .2 + (i > 8 ? .3 : 0)], [.237, 5.32 + i * .2]], n, '#767c80', MATT);
  for (const d of [-1, 1]) for (let i = 0; i < 6; i++) k.box(-.34, .34, .20 + i * .11, .235 + i * .11, d * .172 - .002, d * .172 + .002, '#6d7377', MATT); k.box(-.47, .47, 0, .05, -.22, .22, '#6d7377', METAL, 'y');
};
export const TALL = kind('tall phone pole', (k, fine) => crown(k, fine, true)), TALL_PLAIN = kind('tall phone pole without screens', (k, fine) => crown(k, fine, false));

/** The bar to lean on at a bus stop where a bench has no room. */
export const BAR = kind('leaning bar', (k, fine) => {
  const L = .72, grey = '#8f9598'; for (const z of [-L + .16, L - .16]) { k.pipe(fine ? [[-.10, 0, z], [-.10, .62, z], [-.06, .80, z], [.02, .86, z]] : [[-.10, 0, z], [-.02, .86, z]], .028, fine ? 7 : 3, grey, METAL); if (fine) k.box(-.19, -.01, 0, .012, z - .08, z + .08, '#6e7476', METAL, 'y'); }
  for (let i = 0; i < (fine ? 4 : 1); i++) { const a = fine ? i / 4 : 0, b = fine ? a + .19 : 1, p = t => [.10 - .16 * t, .70 + .24 * t]; k.sheet([[...p(a), L], [...p(a), -L], [...p(b), -L], [...p(b), L]], STEEL, METAL); }
});

/** One set of 3 m along the curb of a restaurant's tables in the parking lane: a floor level with the sidewalk, boxes with plants towards the traffic, two tables, chairs and a parasol in the thing's own tone. Open to the sky, as the city asks since 2024. */
export const TABLES = kind('tables in the parking lane', (k, fine) => {
  const box = (x, X, z, Z) => { k.box(x, X, 0, .78, z, Z, WOOD[0], MATT, 'yY'); k.box(x + .03, X - .03, .74, .76, z + .03, Z - .03, '#2e261c', MATT, 'y'); }; k.box(-1.15, .92, .11, .15, -1.48, 1.48, WOOD[1], MATT, 'y'); if (fine) for (let i = 1; i < 14; i++) k.box(-1.15 + i * .148, -1.142 + i * .148, .15, .1515, -1.48, 1.48, '#4d3a27', MATT, 'yxXzZ');
  box(.92, 1.26, -1.5, 1.5); for (const d of [-1, 1]) k.box(-1.05, .92, .15, .95, d * 1.47 - .025, d * 1.47 + .025, WOOD[2], MATT, 'y'); k.box(1.262, 1.266, .30, .42, -1.45, 1.45, '#e8e6dc', SIGN, 'x');   // the pale strip that headlamps catch
  const leaf = ['#3f6a34', '#2f5629', '#557f3f', '#486f35']; for (let i = 0; i < (fine ? 11 : 5); i++) { const z = -1.36 + i * (fine ? .272 : .68), h = .22 + .12 * Math.abs(sin(i * 2.7)), r = fine ? .17 : .26; k.turned(1.09, z, [[r * .7, .74], [r, .74 + h * .5], [r * .5, .74 + h], [0, .76 + h]], fine ? 6 : 4, leaf[i % 4], MATT, '', i * .7); if (fine && i % 3 === 0) k.turned(1.0, z + .08, [[.05, .92 + h * .3], [.03, .97 + h * .3], [0, .98 + h * .3]], 5, ['#d9584a', '#f0d04a', '#e9e4ee'][i / 3 % 3 | 0], MATT); }
  const parasol = (x, z) => { const s = 8, r = 1.32, y = 2.18, Y = 2.72, at = (i, q, h) => [x + q * cos(i / s * 2 * PI + PI / 8), h, z - q * sin(i / s * 2 * PI + PI / 8)]; for (let i = 0; i < s; i++) { k.sheet([at(i, r, y), at(i + 1, r, y), [x, Y, z]], '#ffffff', PAINT); if (fine) k.sheet([at(i, r, y - .16), at(i + 1, r, y - .16), at(i + 1, r, y), at(i, r, y)], '#ffffff', PAINT); } k.pipe([[x, .15, z], [x, Y + .05, z]], .022, fine ? 6 : 3, '#c9c5b8', METAL); if (fine) k.turned(x, z, [[.24, .15], [.24, .21], [.05, .24]], 10, DARK, MATT); };
  parasol(-.12, 0);
  for (const z of [-.76, .76]) { const x = -.15; if (fine) { k.turned(x, z, [[.34, .885], [.34, .91]], 14, '#d8d4c8', MATT, 'ab'); k.pipe([[x, .15, z], [x, .89, z]], .025, 6, DARK, METAL); k.turned(x, z, [[.20, .15], [.20, .165], [.03, .19]], 8, DARK, METAL); k.turned(x + .1, z + .08, [[.03, .91], [.034, 1.0]], 6, '#cfe0e4', GLASS); k.turned(x - .1, z - .06, [[.085, .912], [.095, .925]], 9, '#f4f3ee', MATT, 'b'); } else k.box(x - .3, x + .3, .87, .91, z - .3, z + .3, '#d8d4c8', MATT);
    for (const d of [-1, 1]) k.put(x + d * .56, .15, z, d > 0 ? PI : 0, () => { const c = '#3a3d3f', w = .2; k.box(-.2, .2, .43, .455, -w, w, WOOD[2], MATT); k.box(-.21, -.19, .455, .86, -w, w, fine ? WOOD[2] : c, MATT); if (fine) for (const [a, b] of [[-.19, -.18], [-.19, .18], [.18, -.18], [.18, .18]]) k.box(a - .012, a + .012, 0, .43, b - .012, b + .012, c, METAL, 'yY'); }); }
});

/** The sign on the wall of a park's house with public restrooms: two white figures on green. Its foot is the place on the wall. */
export const RESTROOM = kind('restroom sign', (k, fine) => {
  k.box(0, .03, 2.05, 2.55, -.36, .36, '#1f5a3c', PAINT, 'x'); if (!fine) return; const white = '#f1f0ea', x = .033; k.box(.03, .032, 2.07, 2.53, -.34, .34, white, SIGN, 'x'); k.box(.032, x, 2.085, 2.515, -.325, .325, '#1f5a3c', SIGN, 'x');
  const f = p => k.face(p.map(([y, z]) => [x + .003, y, z]), white, SIGN, [0, 2.3, 0]), disc = (y, z, r) => f(Array.from({ length: 10 }, (_, i) => [y + r * sin(i / 5 * PI), z + r * cos(i / 5 * PI)])); for (const z of [-.17, .17]) disc(2.46, z, .032); f([[2.42, .225], [2.42, .115], [2.27, .115], [2.27, .225]]); for (const z of [.142, .198]) f([[2.27, z + .022], [2.27, z - .022], [2.12, z - .022], [2.12, z + .022]]); f([[2.42, -.13], [2.42, -.21], [2.22, -.27], [2.22, -.07]]); for (const z of [-.142, -.198]) f([[2.22, z + .02], [2.22, z - .02], [2.12, z - .02], [2.12, z + .02]]); f([[2.52, .004], [2.52, -.004], [2.08, -.004], [2.08, .004]]);
});

/** The closed trash can that presses what is thrown in, with a flap to pull and a dark plate for the sun on top. */
export const PRESS = kind('trash can that presses', (k, fine) => {
  const w = .33, d = .33, skin = '#3b4144', at = y => [[d, y, w], [d, y, -w], [-d, y, -w], [-d, y, w]]; k.box(-d, d, .05, 1.12, -w, w, skin, fine ? COAT : PAINT, 'yY'); k.face([[d, 1.12, w], [d, 1.12, -w], [-d, 1.26, -w], [-d, 1.26, w]], '#14202e', GLASS, [0, .6, 0]); for (const z of [-w, w]) k.face([[d, 1.12, z], [-d, 1.12, z], [-d, 1.26, z]], skin, PAINT, [0, .6, 0]); k.face([[-d, 1.12, w], [-d, 1.12, -w], [-d, 1.26, -w], [-d, 1.26, w]], skin, PAINT, [0, .6, 0]); k.box(-d + .03, d - .03, 0, .05, -w + .03, w - .03, '#17191a', MATT, 'yY'); if (!fine) return;
  k.box(d, d + .035, .80, 1.05, -w + .05, w - .05, '#2a2e30', COAT, 'x'); k.pipe([[d + .035, .86, -.15], [d + .08, .85, -.13], [d + .08, .85, .13], [d + .035, .86, .15]], .012, 5, '#c4c9cb', METAL); k.box(d, d + .006, .14, .74, -w + .05, w - .05, '#474e51', COAT, 'x'); k.box(d + .006, d + .009, .34, .66, -w + .10, w - .10, '#5f8f4a', SIGN, 'x'); k.box(d + .006, d + .016, .20, .24, w - .13, w - .09, '#c4c9cb', METAL, 'x'); for (const z of [-w - .004, w + .004]) k.box(-.2, .2, .30, .85, z - .003, z + .003, '#474e51', MATT);
});
