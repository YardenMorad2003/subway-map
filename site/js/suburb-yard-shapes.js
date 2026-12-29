// The shapes of the back yards of the suburbs (suburb-yards.js draws them): fences, hedges and garden sheds. No three.js here, so that tests can run it.
const BOARDS = [[.3, .235, .17], [.34, .275, .2], [.26, .215, .17], [.38, .33, .27]], WHITE = [.62, .61, .58], HEDGE = [[.06, .105, .05], [.07, .115, .052], [.052, .09, .05]], SHED = [[.4, .33, .27], [.48, .47, .43], [.27, .32, .27], [.43, .22, .19]], LID = [.22, .22, .23];   // dark, as the trees and roofs beside them are in the sun
const lot = v => { v = Math.abs(Math.sin(v * 12.9898) * 43758.5453); return v - Math.floor(v); };

/** The yards of a square as lists of corners, colours and directions of light, one for each quarter of `part` metres. @param bytes eight for each yard, see tools/suburbs/yards.py */
export function shapes(bytes, part = 1000, across = 2) {
  const out = Array.from({ length: across * across }, () => ({ P: [], N: [], C: [], x0: 1e9, x1: -1e9, y0: 1e9, y1: -1e9 }));
  for (let o = 0; o + 7 < bytes.length; o += 8) {
    const x = (bytes[o] | bytes[o + 1] << 8) / 32, y = (bytes[o + 2] | bytes[o + 3] << 8) / 32, turn = bytes[o + 4] / 256 * 2 * Math.PI, ax = Math.cos(turn), ay = Math.sin(turn), bx = -ay, by = ax, lb = bytes[o + 5] / 4, ls = bytes[o + 6] / 4, bits = bytes[o + 7], kind = bits & 3, seed = lot(x * 3.7 + y * 9.1);
    if (!(bits & 4)) continue;   // side lines alone look lost on a lawn
    const q = out[Math.min(across - 1, Math.max(0, Math.floor(x / part))) + across * Math.min(across - 1, Math.max(0, Math.floor(y / part)))], { P, N, C } = q; q.x0 = Math.min(q.x0, x); q.x1 = Math.max(q.x1, x); q.y0 = Math.min(q.y0, y); q.y1 = Math.max(q.y1, y);
    const face = (a, b, c, d, nx, ny, nz, rgb, k = 1) => { for (const p of [a, b, c, a, c, d]) { P.push(p[0], p[2], -p[1]); N.push(nx, ny, -nz); C.push(rgb[0] * k, rgb[1] * k, rgb[2] * k); } };
    // a box without a floor from (px, py) along (ux, uy), `l` long, `w` wide to both sides, `h` high
    const box = (px, py, ux, uy, l, w, low, h, rgb, top = rgb) => { const vx = -uy, vy = ux, at = (s, t, z) => [px + ux * s + vx * t, py + uy * s + vy * t, z]; face(at(0, -w, low), at(l, -w, low), at(l, -w, h), at(0, -w, h), -vx, .3, -vy, rgb); face(at(l, w, low), at(0, w, low), at(0, w, h), at(l, w, h), vx, .3, vy, rgb); face(at(0, w, low), at(0, -w, low), at(0, -w, h), at(0, w, h), -ux, .3, -uy, rgb, .9); face(at(l, -w, low), at(l, w, low), at(l, w, h), at(l, -w, h), ux, .3, uy, rgb, .9); face(at(0, -w, h), at(l, -w, h), at(l, w, h), at(0, w, h), 0, 1, 0, top, 1); };
    const line = (px, py, ux, uy, l) => {
      const vx = -uy, vy = ux;
      if (kind === 2) {   // a hedge: bushes side by side, each a little taller, wider or darker than the next, narrower at the top
        const h = 1.1 + .8 * seed, w = .45 + .25 * seed, rgb = HEDGE[Math.floor(seed * 97) % 3], n = Math.max(1, Math.round(l / 2.2));
        for (let k = 0; k < n; k++) { const r = lot(seed * 31.7 + k * .618 + px), s0 = l * k / n, s1 = l * (k + 1) / n, hk = h * (.78 + .36 * r), wk = w * (.85 + .3 * lot(r * 7.1)), tk = wk * .45, c = .6 + .3 * lot(r * 3.3), at = (s, t, z) => [px + ux * s + vx * t, py + uy * s + vy * t, z];
          face(at(s0, -wk, 0), at(s1, -wk, 0), at(s1, -tk, hk), at(s0, -tk, hk), -vx, .45, -vy, rgb, c); face(at(s1, wk, 0), at(s0, wk, 0), at(s0, tk, hk), at(s1, tk, hk), vx, .45, vy, rgb, c); face(at(s0, -tk, hk), at(s1, -tk, hk), at(s1, tk, hk), at(s0, tk, hk), 0, 1, 0, rgb, c * 1.25);
          if (!k) face(at(s0, wk, 0), at(s0, -wk, 0), at(s0, -tk, hk), at(s0, tk, hk), -ux, .45, -uy, rgb, c * .9); if (k === n - 1) face(at(s1, -wk, 0), at(s1, wk, 0), at(s1, tk, hk), at(s1, -tk, hk), ux, .45, uy, rgb, c * .9); }
        return;
      }
      // a fence: panels between posts, each a shade of its own, seen from both sides and lit as from above so that neither side goes black; pickets are lower and let the dark behind them through
      const h = kind ? 1.05 : 1.75, rgb = kind ? WHITE : BOARDS[Math.floor(seed * 97) % 4], n = Math.max(1, Math.round(l / 2.4));
      for (let k = 0; k < n; k++) { const s0 = l * k / n, s1 = l * (k + 1) / n, c = (kind ? .9 : .86) + (kind ? .1 : .24) * lot(seed * 17.3 + k * .618 + py), dip = kind ? 0 : .04 * lot(k * .37 + seed); face([px + ux * s0, py + uy * s0, 0], [px + ux * s1, py + uy * s1, 0], [px + ux * s1, py + uy * s1, h - dip], [px + ux * s0, py + uy * s0, h - dip], vx * .5, .6, vy * .5, rgb, c); }
    };
    if (bits & 4) line(x, y, ax, ay, lb); if (bits & 8) line(x, y, bx, by, ls); if (bits & 16) line(x + ax * lb, y + ay * lb, bx, by, ls);
    if (bits & 32) { const end = bits & 64, s = end ? lb - 2.6 : 2.6, w = 1.1 + .5 * seed, l = 2.4 + 1.2 * lot(seed * 7.7), px = x + ax * (s - l / 2) + bx * 2.3, py = y + ay * (s - l / 2) + by * 2.3; box(px, py, ax, ay, l, w, 0, 2.1 + .4 * seed, SHED[Math.floor(seed * 53) % 4], LID); }
  }
  return out;
}
