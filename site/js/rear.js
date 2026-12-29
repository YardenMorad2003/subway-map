// Fire escapes on the backs of tenements: houses of four to seven floors had them at the back as well as on the street, mostly one for each stair. Runs in the worker, called by places() in front-places.js for walls that look on no street; fronts.js draws them with the shapes of the front ones.
//
// All of it is made up: which back wall has one, and where. The windows that facade.js paints on a back wall are few and stand where chance puts them, so a landing does not always meet one.
import { ESCAPE, LADDER, hash } from './front-places.js';
const { floor, max, min } = Math;
export const SHARE = .7, LOW = 12.5, HIGH = 25;   // how many such backs have one; the heights of the houses that do

/** `v`: wallOf() of a wall away from the street; `add` as in front() of front-places.js; `open(s, far)`: metres of free ground in front of the wall at `s` along it; `street(s)`: is a road in front of it? */
export function behind(v, add, open, street) {
  const { long, high, k, face, house, style } = v; if (k > 1 || v.tall <= LOW || v.tall >= HIGH || long < 4.4 || v.flag > 1 || hash(face, house, 9) > SHARE) return 0;
  const floors = max(1, floor((floor(high * 2 + .46) / 2 - .9) / style.floor + .5)), cy = (high - .9) / floors, many = long > 15 ? 2 : 1, wide = min(long / many - .8, 3.9), tone = hash(face, house, 11) < .75 ? [.018, .018, .02] : [.06, .02, .015]; let put = 0; if (wide < 2.5) return 0;
  for (let q = 0; q < many; q++) {
    const s = long * (q + (many > 1 ? .5 : .32 + .36 * hash(face, house, 13))) / many; if (open(s - wide / 2, 3.2) < 3.2 || open(s + wide / 2, 3.2) < 3.2 || street(s)) continue; let first = true;
    for (let y = 1; y < floors; y++) { const up = (y + .12) * cy; if (up < 2.6 || up + 1.1 > high - .7) continue; const top = y === floors - 1; add(ESCAPE, s, .04, up, 0, 1, cy, y % 2 ? -wide : wide, top ? .7 : .2, tone); put++; if (first) { first = false; add(LADDER, s + (y % 2 ? 1 : -1) * (wide / 2 - .45), .04, up, 0, 1, 1, 1, .5, tone); } }
  }
  return put;
}
