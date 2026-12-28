// The sums of masonry.js once more, for shapes that sit on the walls it draws: front-places.js uses them in the worker, which can't load three.js. Change both together; test/walls.test.mjs compares them.
import { hash } from './front-places.js';

const fract = v => v - Math.floor(v), grey = c => c[0] * .3 + c[1] * .59 + c[2] * .11;
const times = (c, t) => c.map((v, i) => v * (typeof t === 'number' ? t : t[i]));

/** Is a row house's wall brownstone? `paint` is the colour of the wall in the file, linear. */
export const brownstone = (k, paint) => k === 1 && paint[1] / Math.max(paint[0], .001) > .33 && grey(paint) < .2;
/** The colour of a wall. */
export function wallColour(k, seed, paint) {
  const g = grey(paint), wall = paint.map(v => (g + (v - g) * .72) * 1.16), a = fract(seed * 17.3), b = fract(seed * 71.9), x = Math.min(1, Math.max(0, (paint[0] / Math.max(paint[1], .01) - 1.25) / .45)), warm = x * x * (3 - 2 * x) * (k < 2 || k === 6 ? 1 : k === 4 ? .5 : 0);
  const t = brownstone(k, paint) ? [.80, .92, 1] : a < .22 ? [1.02, .92, .92] : a < .40 ? [.82, .98, 1.06] : a < .58 ? [.66, .70, .80] : a < .74 ? [1.02, 1.10, 1.02] : a < .88 ? [.74, .88, 1] : [.90, .76, .78]; return wall.map((v, i) => v * (1 + (t[i] * (.86 + .28 * b) - 1) * warm) * (1 + (.93 + .14 * b - 1) * (1 - warm)));
}
/** The colour of its sills, lintels, courses and cornice. `wall` is wallColour(); `made` is what the style says, see trim in wall-styles.js. */
export function trimOf(k, seed, paint, wall, made) {
  const f = fract(seed * 37.7), light = grey(paint); if (k === 5) return [.78, .78, .78]; if (k === 3) return times(paint, .55);
  if (made === 2) return light > .40 ? times(wall, 1.12) : f < .5 ? [.58, .54, .46] : [.48, .45, .39]; if (made === 1 || k === 2 || k === 6 || k === 8) return times(wall, f < .5 ? .86 : 1.06); if (k === 7) return wall.map((v, i) => v + ([.60, .55, .47][i] - v) * .38);
  if (brownstone(k, paint)) return times(wall, [1.05, 1.03, 1.02]); if (made > 2) return times([.25, .155, .11], .8 + .5 * f); if (light > .33) return f < .5 ? times(wall, 1.08) : f < .8 ? [.58, .54, .46] : [.36, .33, .29];
  return f < .30 ? [.25, .155, .11] : f < .56 ? [.50, .46, .38] : f < .74 ? [.60, .56, .47] : f < .88 ? [.36, .345, .315] : times(wall, .80);
}
/** Where the window lies in bay i of n on floor y: left, right, bottom and top, as shares of the bay and the floor. `s` is what styleOf() in wall-styles.js found. */
export function pane(s, i, n, y, last, seed) {
  const p = [...s.pane], d = s.by, e = (fract(seed * 43.1) - .5) * .07, r = s.rhythm, move = (a, b) => { p[0] += a; p[1] += b; return p; }; if (p[1] - p[0] < .85) move(-e, e); if (p[3] < .9) p[3] += (fract(seed * 57.7) - .5) * .06; if (s.attic && last > 2.5 && y > last - 1.5) p[3] -= .13 * s.attic;
  if (n < 2.5 || r < .5) return p; const j = Math.min(i, n - 1 - i), one = i < n * .5 ? 1 : -1, off = Math.abs(i - (n - 1) * .5);
  if (r === 1) { const by = off > .2 ? one * (j % 2 < .5 ? d : -d) : 0; return move(by, by); } if (r === 2) return move(d * (1 - i % 3), d * (1 - i % 3));
  if (r === 3) { const q = hash(j, Math.floor(seed * 255 + .5), 5); if (q < .22) { p[2] += .15; p[0] = .39; p[1] = .61; } else if (q > .58) move(-d, d); return p; }
  if (r === 4) return j < .5 ? move(-d, d) : p; if (r === 5) return j % 2 > .5 ? move(d, -d) : p; if (r === 6) return off < .7 ? move(-d, d) : p; if (i < .5) p[0] = 0; else if (i > n - 1.5) p[1] = 1; return p;
}
/** Which bays have a balcony. */
export function balcony(i, n, seed) { const s = fract(seed * 83.1), j = Math.min(i, n - 1 - i); return n < 2.5 ? i > n - 1.5 : s < .4 ? i % 3 > .5 && i % 3 < 1.5 : s < .7 ? j < .5 || j > 2.5 && j % 3 < .5 : i % 2 > .5; }
