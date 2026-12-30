// The yards behind row houses, as one sees them from above: fences between the lots, a patio or a deck at the back door, now and then a shed. Runs in the worker, as part of city() in shapes.js.
//
// Job 140 added what row house yards in Brooklyn and Queens are known for: a tall pole at the far end with washing lines to the house, on some of them washing; and beds along a fence.
// All of it is made up. What is known is only where the houses stand; a yard is taken to reach halfway to the house behind it. Pools are the city's own (ground-paint.js): what is made up here keeps off them.
import { Net, W } from './front-places.js';

const { floor, max, min, hypot } = Math, lot = v => { v = Math.sin(v) * 43758.5453; return v - floor(v); }, pick = (list, a) => list[floor(a * list.length * .999)];
const WOOD = [[104, 94, 82], [92, 84, 76], [116, 100, 80], [104, 102, 98], [78, 72, 66], [168, 166, 160], [72, 68, 64], [96, 88, 84]], GROUND = [[150, 146, 138], [128, 126, 122], [136, 92, 76], [118, 122, 126], [164, 154, 138]], DECK = [[142, 112, 84], [120, 104, 90], [158, 134, 106]], HUT = [[120, 122, 118], [96, 84, 72], [148, 142, 130], [78, 92, 82]], ROPE = [205, 203, 196], GREEN = [[62, 84, 44], [74, 92, 52], [52, 72, 42]], WASH = [[232, 231, 226], [232, 231, 226], [226, 226, 230], [150, 172, 204], [196, 92, 84], [220, 204, 150], [92, 106, 140], [60, 62, 70], [214, 170, 180], [150, 186, 160]];
export const POLES = .18;   // the share of yards with a pole for washing lines

/** `walls`: rows of W numbers, see city(); `curbs`: those of the streets and the edges of the railways, or null; `into(x, y)` readies the pile for a place and returns [its list of triangles, a function that adds a corner: x, y, height, colour]; `pools`: rings [x, y, x, y ...] of the city's pools. */
export function yards(walls, into, curbs, pools = []) {
  const wet = new Map(); for (const r of pools) { const k = floor(r[0] / 25) + '_' + floor(r[1] / 25); if (!wet.has(k)) wet.set(k, []); wet.get(k).push(r); }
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
    const water = [], [mx, my] = P(mid, rear + depth / 2); for (let p = -1; p < 2 && pools.length; p++) for (let q = -1; q < 2; q++) for (const r of wet.get((floor(mx / 25) + p) + '_' + (floor(my / 25) + q)) || []) { const o = [1e9, 1e9, -1e9, -1e9]; for (let k = 0; k < r.length; k += 2) { const x = r[k] - x0, y = r[k + 1] - y0, u = x * tx + y * ty, v = x * bx + y * by; o[0] = min(o[0], u); o[1] = min(o[1], v); o[2] = max(o[2], u); o[3] = max(o[3], v); } if (o[2] > a - 1 && o[0] < b + 1 && o[3] > rear - 5 && o[1] < end + 1) water.push(o); }
    const dry = (u0, v0, u1, v1) => water.every(o => o[0] > u1 + .2 || o[2] < u0 - .2 || o[1] > v1 + .2 || o[3] < v0 - .2);
    const wood = pick(WOOD, luck(1)), tall = 1.45 + .45 * luck(2);
    if (luck(3) < .9) {
      const lines = [], go = (p, q) => { const l = lines[lines.length - 1], o = l?.[l.length - 1]; if (o && hypot(o[0] - p[0], o[1] - p[1]) < .1) l.push(q); else lines.push([p, q]); }, side = (u, v) => v > 0 && fresh(...P(u, end - 2)) ? min(end, v + free(u + (u === a ? .06 : -.06), v + .1, end - v)) : 0, left = side(a, va), right = side(b, vb);
      if (left > va + 1 && dry(a, va, a, left)) go(P(a, va), P(a, left)); if (dry(a, end, b, end) && fresh(...P(mid, end))) go(P(a, end), P(b, end)); if (right > vb + 1 && dry(b, vb, b, right)) go(P(b, right), P(b, vb)); for (const l of lines) boards(l, 0, tall, wood);
    }
    const kind = luck(4), from = max(min(va, vb), rear - 4.5), c = a + .3, d = kind < .45 ? b - .3 : a + (b - a) * (.55 + .4 * luck(6)); let deep = min(depth * .6, 2.4 + 2.2 * luck(5)); for (const o of water) if (o[0] < d + .3 && o[2] > c - .3) deep = min(deep, o[1] - rear - .4);
    if (deep < .9) deep = 0; else if (kind < .45) flat([P(c, from), P(c, rear + deep), P(d, rear + deep), P(d, from)], .1, pick(GROUND, luck(7)));
    else if (kind < .72) { const up = high > 7 && luck(8) < .6 ? 1.1 : .4, wood = pick(DECK, luck(7)), v = rear + deep, p = [P(c, rear), P(c, v), P(d, v), P(d, rear)]; flat(p, up, wood); boards(p, 0, up + .8, wood); }
    // A pole for washing lines at the far end of the yard, lines from it to the back wall, and on one yard in three of those washing on the line. Not in the smallest yards, and none where a deck is in the way.
    if (depth > 5.5 && high > 6 && luck(20) < POLES && !water.length) {
      const up = min(high - .6, 6.2 + 2.4 * luck(21)), u = a + (b - a) * (.25 + .5 * luck(22)), v = end - .55, t = .07, grey = luck(23) < .6 ? [96, 88, 80] : [118, 120, 122], from = max(0, back(u)) || rear;
      boards([P(u - t, v - t), P(u - t, v + t), P(u + t, v + t), P(u + t, v - t)], 0, up, grey, true);
      const lines = 1 + (luck(24) < .5 ? 1 : 0), hung = luck(25) < .34;
      for (let q = 0; q < lines; q++) {
        const top = up - .25 - q * 2.6, at = u + (q ? (luck(26) < .5 ? -1 : 1) * min(1.4, (b - a) * .22) : 0), sag = .3 + .2 * luck(27 + q); if (top < 3.2) break; const N = 4, height = k => top - sag * 4 * (k / N) * (1 - k / N), where = k => P(at + (u - at) * k / N, from + .04 + (v - from - .04) * k / N);
        for (let k = 0; k < N; k++) { const A = where(k), B = where(k + 1), c = [corner(...A, height(k), ROPE), corner(...B, height(k + 1), ROPE), corner(...B, height(k + 1) - .035, ROPE), corner(...A, height(k) - .035, ROPE)]; list.push(c[0], c[1], c[2], c[0], c[2], c[3]); }
        if (hung) for (let k = 0, s = .12 + .1 * luck(30 + q); s < .88; k++) { const w = (.5 + 1.1 * luck(40 + k + q * 9)) / max(4, v - from), drop = luck(41 + k + q * 9) < .3 ? 1.25 : .55 + .3 * luck(42 + k), e = min(.9, s + w), tone = pick(WASH, luck(43 + k + q * 9)), place = f => P(at + (u - at) * f, from + .04 + (v - from - .04) * f), tall = f => top - sag * 4 * f * (1 - f) - .03;
          const c = [corner(...place(s), tall(s), tone), corner(...place(e), tall(e), tone), corner(...place(e), tall(e) - drop, tone), corner(...place(s), tall(s) - drop, tone)]; list.push(c[0], c[1], c[2], c[0], c[2], c[3]); s = e + .04 + .25 * luck(44 + k + q * 9) * luck(45 + k); }
      }
    }
    // A bed of earth and green along one fence.
    if (kind >= .45 && depth > 6 && luck(15) < .4) { const w = .9 + .6 * luck(16), u = luck(17) < .5 ? a + .2 : b - .2 - w, v0 = rear + deep + .4, v1 = end - .4; if (v1 - v0 > 2 && dry(u, v0, u + w, v1)) { flat([P(u, v0), P(u, v1), P(u + w, v1), P(u + w, v0)], .12, [74, 62, 50]); flat([P(u + .15, v0 + .2), P(u + .15, v1 - .2), P(u + w - .15, v1 - .2), P(u + w - .15, v0 + .2)], .34, pick(GREEN, luck(18))); } }
    if (depth > 8 && luck(9) < .16) { const w = 1.9 + .8 * luck(10), u = luck(11) < .5 ? a + .4 : b - .4 - w, v = end - .4, l = 1.6 + luck(12), h = 2 + .3 * luck(13); if (dry(u, v - l, u + w, v)) boards([P(u, v - l), P(u, v), P(u + w, v), P(u + w, v - l)], 0, h, pick(HUT, luck(14)), true); }
  }
}
