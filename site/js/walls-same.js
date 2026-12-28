// The sums of masonry.js once more, for shapes that sit on the walls it draws: front-places.js uses them in the worker, which can't load three.js. Change both together; test/walls.test.mjs compares them.
import { hash } from './front-places.js';

const fract = v => v - Math.floor(v), PANE = [[.29, .71, .28, .80], [.27, .73, .22, .82], [.30, .70, .22, .82], [.05, .95, .24, .97], [.16, .84, .36, .84], [.33, .66, .34, .78], [.16, .84, .42, .84], [.17, .83, .16, .86], [.10, .90, .16, .90]], grey = c => c[0] * .3 + c[1] * .59 + c[2] * .11;
const times = (c, t) => c.map((v, i) => v * (typeof t === 'number' ? t : t[i]));

/** Do its windows stand in threes? Then the number of bays is one that three goes into. */
export const threes = (k, seed) => { const s = fract(seed * 19.1); return k === 2 && s >= .34 && s < .72; };
/** Is a row house's wall brownstone? `paint` is the colour of the wall in the file, linear. */
export const brownstone = (k, paint) => k === 1 && paint[1] / Math.max(paint[0], .001) > .33 && grey(paint) < .2;
/** The colour of a wall. */
export function wallColour(k, seed, paint) {
  const g = grey(paint), wall = paint.map(v => (g + (v - g) * .72) * 1.16), a = fract(seed * 17.3), b = fract(seed * 71.9), x = Math.min(1, Math.max(0, (paint[0] / Math.max(paint[1], .01) - 1.25) / .45)), warm = x * x * (3 - 2 * x) * (k < 2 || k === 6 ? 1 : k === 4 ? .5 : 0);
  const t = brownstone(k, paint) ? [.80, .92, 1] : a < .22 ? [1.02, .92, .92] : a < .40 ? [.82, .98, 1.06] : a < .58 ? [.66, .70, .80] : a < .74 ? [1.02, 1.10, 1.02] : a < .88 ? [.74, .88, 1] : [.90, .76, .78]; return wall.map((v, i) => v * (1 + (t[i] * (.86 + .28 * b) - 1) * warm) * (1 + (.93 + .14 * b - 1) * (1 - warm)));
}
/** The colour of its sills, lintels, courses and cornice. `wall` is wallColour(). */
export function trimOf(k, seed, paint, wall) {
  const f = fract(seed * 37.7), light = grey(paint); if (k === 5) return [.78, .78, .78]; if (k === 3) return times(paint, .55); if (k === 2 || k === 6 || k === 8) return times(wall, f < .5 ? .86 : 1.06); if (k === 7) return wall.map((v, i) => v + ([.60, .55, .47][i] - v) * .38);
  if (brownstone(k, paint)) return times(wall, [1.05, 1.03, 1.02]); if (light > .33) return f < .5 ? times(wall, 1.08) : f < .8 ? [.58, .54, .46] : [.36, .33, .29];
  return f < .30 ? [.25, .155, .11] : f < .56 ? [.50, .46, .38] : f < .74 ? [.60, .56, .47] : f < .88 ? [.36, .345, .315] : times(wall, .80);
}
/** Where the window lies in bay i of n: left, right, bottom and top, as shares of the bay and the floor. */
export function pane(k, i, n, high, seed) {
  const p = [...PANE[k]], s = fract(seed * 19.1); if (n < 2.5 || k !== 0 && k !== 2 && k !== 4) return p; const j = Math.min(i, n - 1 - i), one = i < n * .5 ? 1 : -1, mid = Math.abs(i - (n - 1) * .5) < .2 ? 0 : 1, q = hash(j, Math.floor(seed * 255 + .5), 5), to = (a, b, d = 0) => { p[0] = a + d; p[1] = b + d; return p; };
  if (k === 0) { if (high < 16) return p; if (s < .32) return to(.27, .73, one * mid * (j % 2 ? -.13 : .13)); if (s < .70) { if (q < .20) { p[2] = .46; return to(.38, .62); } return q > .58 ? to(.16, .84) : to(.27, .73); } return to(.25, .75); }
  if (k === 4) return q < .34 ? to(.30, .70) : p; p[2] = .20; p[3] = .84; if (s < .34) return to(.22, .78, one * mid * (j % 2 ? -.11 : .11)); if (s < .72) { p[3] = .86; return to(.13, .87, .07 * (1 - i % 3)); } return to(.23, .77);
}
