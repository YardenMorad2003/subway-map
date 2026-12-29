// The yards behind row houses, as one sees them from above: fences between the lots, a patio or a deck at the back door, now and then a shed. Runs in the worker, as part of city() in shapes.js.
//
// All of it is made up. What is known is only where the houses stand; a yard is taken to reach halfway to the house behind it.
import { Net, W } from './front-places.js';

const { floor, max, min, hypot } = Math, lot = v => { v = Math.sin(v) * 43758.5453; return v - floor(v); }, pick = (list, a) => list[floor(a * list.length * .999)];
const WOOD = [[150, 134, 114], [130, 116, 100], [170, 146, 116], [146, 142, 134], [110, 98, 86], [214, 212, 206]], GROUND = [[150, 146, 138], [128, 126, 122], [136, 92, 76], [118, 122, 126], [164, 154, 138]], DECK = [[142, 112, 84], [120, 104, 90], [158, 134, 106]], HUT = [[120, 122, 118], [96, 84, 72], [148, 142, 130], [78, 92, 82]];

/** `walls`: rows of W numbers, see city(); `curbs`: those of the streets and the edges of the railways, or null; `into(x, y)` readies the pile for a place and returns [its list of triangles, a function that adds a corner: x, y, height, colour]. */
export function yards(walls, into, curbs) {
  const solid = new Net(), done = new Set(); for (let i = 0; i < walls.length; i += W) solid.add(walls[i], walls[i + 1], walls[i + 2], walls[i + 3]);
  const fresh = (x, y) => { const a = floor(x), b = floor(y); for (let p = -1; p < 2; p++) for (let q = -1; q < 2; q++) if (done.has((a + p) * 4096 + b + q)) return false; done.add(a * 4096 + b); return true; };   // neighbours share a fence
  for (let i = 0, e = 0; i < walls.length; i = e) {
    const id = walls[i + 13]; let front = -1, long = 0, high = 0; for (e = i; e < walls.length && walls[e + 13] === id; e += W) { const l = hypot(walls[e + 2] - walls[e], walls[e + 3] - walls[e + 1]); high = max(high, walls[e + 4]); if (walls[e + 7] > 100 && l > long) { long = l; front = e; } }
    if (front < 0 || long < 1.6 || long > 13 || high > 17 || high < 4) continue; const x0 = walls[front], y0 = walls[front + 1], tx = (walls[front + 2] - x0) / long, ty = (walls[front + 3] - y0) / long, bx = -ty, by = tx;   // t along the front, b back into the lot
    let a = 1e9, b = -1e9; const U = [], V = []; for (let k = i; k < e; k += W) for (const o of [0, 2]) { const x = walls[k + o] - x0, y = walls[k + o + 1] - y0, u = x * tx + y * ty; U.push(u); V.push(x * bx + y * by); a = min(a, u); b = max(b, u); } if (b - a > 14 || b - a < 3.4) continue;
    const back = at => { let v = -1; for (let k = 0; k < U.length; k++) if (Math.abs(U[k] - at) < .7) v = max(v, V[k]); return v; }, rear = max(...V), va = back(a), vb = back(b), P = (u, v) => [x0 + tx * u + bx * v, y0 + ty * u + by * v], free = (u, v, far) => { const [x, y] = P(u, v); return solid.hit(x, y, bx, by, far); }, mid = (a + b) / 2; if (rear < 6 || rear > 32) continue;
    const gap = min(free(mid, rear + .1, 44), free(a + 1, rear + .1, 44), free(b - 1, rear + .1, 44)); if (gap < 5 || gap > 43) continue; const [ox, oy] = P(mid, rear), [street, rail] = curbs?.map(c => c.hit(ox, oy, bx, by, 40)) || [40, 40]; if (street < min(gap, 14) || rail < 5) continue;   // houses between two streets have no yard behind them
    const depth = min(gap / 2, 15, street - 4, rail - .5), end = rear + depth, open = (u, v, du, dv) => { if (!curbs) return false; const [x, y] = P(u, v), dx = tx * du + bx * dv, dy = ty * du + by * dv, c = curbs[0].hit(x, y, dx, dy, 13); return c < 13 && c < solid.hit(x, y, dx, dy, 13); }; if ([.35, .8].some(q => open(a + .2, rear + depth * q, -1, 0) || open(b - .2, rear + depth * q, 1, 0)) || open(a + .3, rear + .2, 0, 1) || open(b - .3, rear + .2, 0, 1)) continue;   /* a lot that lies open to a street beside or behind it is no back yard: its fence stood at the sidewalk as a bare wall */
    const s = x0 * 1.7 + y0 * 3.1, luck = q => lot(s + q * 9.7), [list, corner] = into(...P(mid, rear)), flat = (p, up, rgb) => { const [a, b, c, d] = p.map(q => corner(...q, up, rgb)); list.push(a, b, c, a, c, d); };
    /** Boards along a line of places, from `low` to `high`; neighbouring ones share corners. With a lid it is a box. */
    const boards = (p, low, high, rgb, lid) => { const k = p.map(q => [corner(...q, low, rgb), corner(...q, high, rgb)]); for (let q = lid ? 0 : 1; q < p.length; q++) { const [a, c] = k[(q || p.length) - 1], [b, d] = k[q]; list.push(a, b, d, a, d, c); } if (lid) list.push(k[0][1], k[1][1], k[2][1], k[0][1], k[2][1], k[3][1]); };
    const wood = pick(WOOD, luck(1)), tall = 1.45 + .45 * luck(2);
    if (luck(3) < .9) {
      const lines = [], go = (p, q) => { const l = lines[lines.length - 1], o = l?.[l.length - 1]; if (o && hypot(o[0] - p[0], o[1] - p[1]) < .1) l.push(q); else lines.push([p, q]); }, side = (u, v) => v > 0 && fresh(...P(u, end - 2)) ? min(end, v + free(u + (u === a ? .06 : -.06), v + .1, end - v)) : 0, left = side(a, va), right = side(b, vb);
      if (left > va + 1) go(P(a, va), P(a, left)); if (fresh(...P(mid, end))) go(P(a, end), P(b, end)); if (right > vb + 1) go(P(b, right), P(b, vb)); for (const l of lines) boards(l, 0, tall, wood);
    }
    const kind = luck(4), deep = min(depth * .6, 2.4 + 2.2 * luck(5)), from = max(min(va, vb), rear - 4.5), c = a + .3, d = kind < .45 ? b - .3 : a + (b - a) * (.55 + .4 * luck(6));
    if (kind < .45) flat([P(c, from), P(c, rear + deep), P(d, rear + deep), P(d, from)], .1, pick(GROUND, luck(7)));
    else if (kind < .72) { const up = high > 7 && luck(8) < .6 ? 1.1 : .4, wood = pick(DECK, luck(7)), v = rear + deep, p = [P(c, rear), P(c, v), P(d, v), P(d, rear)]; flat(p, up, wood); boards(p, 0, up + .8, wood); }
    if (depth > 8 && luck(9) < .16) { const w = 1.9 + .8 * luck(10), u = luck(11) < .5 ? a + .4 : b - .4 - w, v = end - .4, l = 1.6 + luck(12), h = 2 + .3 * luck(13); boards([P(u, v - l), P(u, v), P(u + w, v), P(u + w, v - l)], 0, h, pick(HUT, luck(14)), true); }
  }
}
