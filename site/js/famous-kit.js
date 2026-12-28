// Tools for drawing one famous building in detail, stone by stone: walls with real openings, moulded cornices, columns, carved ornament. Runs in famous-worker.js.
//
// A building has its own axes in metres: x to the right and y to the back as one stands south of it, z up, turned like the city's streets. Outlines run against the clock seen from above.
// A Wall is a strip of such an outline, straight or bent. On it things are placed by u (metres from its left end as one stands before it), z (height) and d (how far it stands out of the wall; less than 0 is inside it).
// Whatever stands out or lies back tells the wall, so that famous.js can work out its shadow and the shade in the corners exactly, sharper than any shadow map (see Model.done).
import { LETTERS, LETTERS_AT, NAMES, RECT } from './famous-ornament.js';
import { figure } from './famous-figures.js';

export { NAMES };
const FREE = 99, TURN = Math.PI / 180, KINDS = { stone: 0, window: 1, shop: 2, cutout: 3, flag: 4, screen: 5, flutes: 6 };
const rgb = v => [1, 3, 5].map(i => (parseInt(v.slice(i, i + 2), 16) / 255) ** 2.2), CURVE = [[0, 0], [.05, .042], [.10, .078], [.165, .125], [.25, .175], [.38, .25], [.55, .35], [.67, .46], [.80, .59], [1, .76]];
/** Surfaces are named as they look in full sun. This is what they really send back of the light, by the curve of tools/walls/true.py, so that a building keeps its colour when its detail takes over from the plain walls. */
const real = v => { const c = rgb(v), l = Math.max(c[0] * .3 + c[1] * .59 + c[2] * .11, 1e-4), i = Math.max(1, CURVE.findIndex(p => p[0] >= l)), [a, b] = CURVE[i - 1], [d, e] = CURVE[i], to = b + (e - b) * (l - a) / (d - a), calm = 1 - .14 * Math.min(1, Math.max(0, (l - .22) / .3)); return c.map(q => Math.max(.004, to + (q * to / l - to) * calm)); };

export class Model {
  /** `fine`: 2 from close by, 1 further off, 0 for phones and the far end. */
  constructor(turn = -29.24, fine = 2, figures = null) {
    this.fine = fine; this.c = Math.cos(turn * TURN); this.s = Math.sin(turn * TURN); this.figures = figures; this.size = 4096; this.n = 0; this.looks = []; this.names = new Map(); this.walls = []; this.cast = []; this.rest = []; this.casting = false; this.seed = 7; this.lifts = [];
    this.P = new Float32Array(this.size * 3); this.N = new Int8Array(this.size * 4); this.U = new Float32Array(this.size * 2); this.Q = new Float32Array(this.size * 4); this.K = new Uint8Array(this.size * 4);
  }
  /** Adds a surface and returns its number. `kind`: stone (also metal and anything plain), window, shop, cutout (ornament with holes), flag, flutes.
   *  stone: colour, skin (0 brick 1 limestone 2 brownstone 3 concrete 4 stucco 5 painted metal 6 granite 7 grime) and how strongly it shows, blocks [length, height, joint in m, how deep it looks 0..1], bond (share of a block that every other course is shifted), vary (how much blocks differ), dirt, shine, night (light on it after dark).
   *  window: colour of the frame, panes [across, up] of one sash window, bar and frame width in m, blinds 0..1, glass (tint of the pane), lit (share of lit windows at night), shine. */
  look(name, o = {}) {
    if (this.names.has(name)) return this.names.get(name); const k = KINDS[o.kind || 'stone'], glass = k === 1 || k === 2, [bl, bh, bj, bd] = o.blocks || [0, 1, 0, 0], g = rgb(o.glass || '#20282c');
    this.looks.push([...(o.gold > .45 ? rgb : real)(o.colour || '#c9bfa9'), k, o.skin ?? 1, o.grain ?? 1, o.relief ?? 1, o.shine ?? (glass ? .9 : 0), ...(glass ? [o.panes?.[0] ?? 1, o.panes?.[1] ?? 2, o.bar ?? .05, o.frame ?? .07] : [bl, bh, bj, bd]), ...(glass ? [...g, o.blinds ?? .6] : [o.bond ?? .5, o.vary ?? 1, o.dirt ?? 1, o.gold ?? 0]), o.lit ?? .4, o.night ?? 0, o.rough ?? .0, o.carve ?? 1, o.deep ?? 4, 0, 0, 0]);
    const id = this.looks.length - 1; this.names.set(name, id); return id;
  }
  id(look) { if (typeof look === 'number') return look; const v = this.names.get(look); if (v === undefined) throw new Error('no such surface: ' + look); return v; }
  random() { this.seed = (this.seed * 16807) % 2147483647; return this.seed / 2147483647; }

  grow() { this.size *= 2; for (const k of 'PNUQK') { const v = new this[k].constructor(this[k].length * 2); v.set(this[k]); this[k] = v; } }
  /** One corner: place, direction it faces, place in the pattern. Q holds (u, z, d) until done(). */
  corner(x, y, z, nx, ny, nz, u, v, look, orn, open, seed, qu = 0, qz = 0, qd = 0) {
    if (this.n >= this.size) this.grow(); const i = this.n++, { c, s } = this, l = Math.hypot(nx, ny, nz) || 1; let p = i * 3; this.P[p] = x * c - y * s; this.P[p + 1] = z; this.P[p + 2] = -(x * s + y * c);
    p = i * 4; this.N[p] = (nx * c - ny * s) / l * 127; this.N[p + 1] = nz / l * 127; this.N[p + 2] = -(nx * s + ny * c) / l * 127; this.K[p] = look; this.K[p + 1] = Math.max(0, Math.min(1, open)) * 255; this.K[p + 2] = orn; this.K[p + 3] = seed; this.Q[p] = qu; this.Q[p + 1] = qz; this.Q[p + 2] = qd; this.Q[p + 3] = 0;
    this.U[i * 2] = u; this.U[i * 2 + 1] = v; return i;
  }
  tri(a, b, c) { (this.casting ? this.cast : this.rest).push(a, b, c); }
  /** What is drawn inside also throws a shadow by the shadow map: for things that stand out by half a metre and more. */
  solid(draw) { const was = this.casting; this.casting = true; draw(); this.casting = was; return this; }

  /** A flat face from corners [x, y, z] against the clock. */
  poly(points, look, o = {}) {
    look = this.id(look); let nx = 0, ny = 0, nz = 0; const n = points.length; for (let i = 0; i < n; i++) { const a = points[i], b = points[(i + 1) % n]; nx += (a[1] - b[1]) * (a[2] + b[2]); ny += (a[2] - b[2]) * (a[0] + b[0]); nz += (a[0] - b[0]) * (a[1] + b[1]); } const l = Math.hypot(nx, ny, nz); if (l < 1e-7) return;
    nx /= l; ny /= l; nz /= l; const flat = Math.hypot(nx, ny) < .05, h = Math.hypot(nx, ny), tx = flat ? 1 : -ny / h, ty = flat ? 0 : nx / h, sx = ny * 0 - nz * ty, sy = nz * tx - nx * 0, sz = nx * ty - ny * tx, seed = o.seed ?? 0, first = this.n;
    points.forEach((p, i) => { const uv = o.uv ? o.uv[i] : [p[0] * tx + p[1] * ty, p[0] * sx + p[1] * sy + p[2] * sz], j = this.corner(p[0], p[1], p[2], nx, ny, nz, uv[0], uv[1], look, o.orn ? NAMES.indexOf(o.orn) : 0, o.open?.[i] ?? o.open ?? 1, seed); this.free(j); }); for (let i = 2; i < n; i++) this.tri(first, first + i - 1, first + i);
  }
  free(i) { const p = i * 4; this.Q[p] = this.Q[p + 1] = this.Q[p + 2] = this.Q[p + 3] = FREE; }

  /** Something turned on a lathe: rings [radius, height] from the bottom up. o: sides n, from and to in degrees (0 east, 90 north), smooth false for sharp rings, ry for ovals, orn with rows (ornament once around, between two rings). */
  lathe(x, y, z, rings, look, o = {}) {
    look = this.id(look); const n = Math.max(3, Math.round((o.n || 16) * (this.fine > 1 ? 1 : this.fine ? .6 : .45))), from = (o.from ?? 0) * TURN, to = (o.to ?? 360) * TURN, orn = o.orn ? NAMES.indexOf(o.orn) : 0, k = o.ry ? o.ry / Math.max(...rings.map(r => r[0])) : 1, seed = o.seed ?? 0; let run = 0, lastA = null;
    for (let i = 0; i + 1 < rings.length; i++) {
      const [r0, z0, ao0 = 1] = rings[i], [r1, z1, ao1 = 1] = rings[i + 1], dz = z1 - z0, dr = r1 - r0, l = Math.hypot(dz, dr); if (l < 1e-5) continue; const nr = [dz / l, dz / l], nz = [-dr / l, -dr / l];
      if (o.smooth !== false) for (const [at, j, e] of [[0, i - 1, i], [1, i + 1, i + 2]]) if (j >= 0 && e < rings.length) { const a = rings[j], b = rings[e], m = Math.hypot(b[1] - a[1], b[0] - a[0]); if (m < 1e-5) continue; const er = (b[1] - a[1]) / m, ez = -(b[0] - a[0]) / m; if (er * dz / l + ez * -dr / l > .7) { nr[at] += er; nz[at] += ez; } }
      const first = this.n; for (let q = 0; q <= n; q++) { const a = from + (to - from) * q / n, c = Math.cos(a), s = Math.sin(a), u = o.flutes ? q / n * o.flutes : orn ? q / n * (o.repeat || 1) : a * Math.max(r0, r1, .01); for (const [e, r, h, ao] of [[0, r0, z0, ao0], [1, r1, z1, ao1]]) this.free(this.corner(x + c * r, y + s * r * k, z + h, c * nr[e], s * nr[e] * (k < 1 ? 1 / k : 1), nz[e], u, orn ? e : run + (e ? l : 0), look, orn, ao * (o.open ?? 1), seed)); }
      for (let q = 0; q < n; q++) { const a = first + q * 2; this.tri(a, a + 2, a + 3); this.tri(a, a + 3, a + 1); } run += l;
    }
    if (o.top !== false && rings.at(-1)[0] > .01) { const [r, h] = rings.at(-1), pts = []; for (let q = 0; q < n; q++) { const a = from + (to - from) * q / n; pts.push([x + Math.cos(a) * r, y + Math.sin(a) * r * k, z + h]); } this.poly(pts, look); }
  }
  /** A straight box with its sides along the building's axes, or turned by `turn` degrees. */
  box(x, y, w, d, z0, z1, look, o = {}) { const c = Math.cos((o.turn || 0) * TURN), s = Math.sin((o.turn || 0) * TURN), p = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => [x + i * w / 2 * c - j * d / 2 * s, y + i * w / 2 * s + j * d / 2 * c]); this.prism(p, z0, z1, look, o); }
  /** Upright walls on an outline, with a top (o.top names its surface, false leaves it out) and a floor (o.floor). */
  prism(p, z0, z1, look, o = {}) {
    let run = 0; for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]); this.poly([[...a, z0], [...b, z0], [...b, z1], [...a, z1]], look, { ...o, uv: o.orn ? [[0, 0], [1, 0], [1, 1], [0, 1]] : [[run, z0], [run + l, z0], [run + l, z1], [run, z1]] }); run += l; }
    if (o.top !== false) this.poly(p.map(q => [...q, z1]), o.top || look); if (o.floor) this.poly([...p].reverse().map(q => [...q, z0]), o.floor === true ? look : o.floor);
  }
  /** A bar from a to b, [x, y, z] each, `r` thick, with n sides. */
  bar(a, b, r, look, n = 5) {
    look = this.id(look); const d = b.map((v, i) => v - a[i]), l = Math.hypot(...d) || 1; for (let i = 0; i < 3; i++) d[i] /= l; const e = Math.abs(d[2]) < .9 ? [0, 0, 1] : [1, 0, 0], s = [d[1] * e[2] - d[2] * e[1], d[2] * e[0] - d[0] * e[2], d[0] * e[1] - d[1] * e[0]], m = Math.hypot(...s); for (let i = 0; i < 3; i++) s[i] /= m; const u = [s[1] * d[2] - s[2] * d[1], s[2] * d[0] - s[0] * d[2], s[0] * d[1] - s[1] * d[0]], first = this.n;
    for (let q = 0; q <= n; q++) { const t = q / n * 2 * Math.PI, c = Math.cos(t), k = Math.sin(t), v = [0, 1, 2].map(i => s[i] * c + u[i] * k); for (const [p, e] of [[a, 0], [b, l]]) this.free(this.corner(p[0] + v[0] * r, p[1] + v[1] * r, p[2] + v[2] * r, ...v, q / n * r * 6, e, look, 0, 1, 0)); }
    for (let q = 0; q < n; q++) { const i = first + q * 2; this.tri(i, i + 1, i + 3); this.tri(i, i + 3, i + 2); }
  }

  /** A classical column with its base and capital standing at (x, y), r thick at the foot. order: corinthian, ionic, doric, tuscan. o: flutes (0 for a smooth shaft), n sides, from and to for half columns, plinth. */
  column(x, y, z0, z1, r, order, look, o = {}) {
    const n = o.n || 20, h = z1 - z0, cap = order === 'corinthian' ? r * 2.3 : order === 'ionic' ? r * 1.1 : r * 1.0, base = order === 'doric' && !o.base ? 0 : r * 1.0, part = { n, from: o.from, to: o.to }, dir = ((o.from ?? 0) + (o.to ?? 360)) / 2 * TURN, half = o.to !== undefined && o.to - o.from < 300, turn = o.turn ?? 0;
    if (base) { this.box(x, y, r * 2.7, r * 2.7, z0, z0 + r * .32, look, { turn }); this.lathe(x, y, z0 + r * .32, [[r * 1.34, 0, .7], [r * 1.38, r * .10], [r * 1.34, r * .22], [r * 1.16, r * .27, .7], [r * 1.12, r * .38, .6], [r * 1.2, r * .43, .8], [r * 1.22, r * .52], [r * 1.16, r * .6, .9], [r * 1.02, r * .68, .8]], look, { ...part, top: false }); }
    const k = this.id(look), id = o.flutes ? this.fluted(k) : k, low = z0 + base, high = z1 - cap, rings = []; for (let i = 0; i <= (this.fine ? 5 : 2); i++) { const t = i / (this.fine ? 5 : 2); rings.push([r * (1 - .16 * Math.max(0, t - .25) ** 1.4 / .75 ** 1.4), (high - low) * t, i ? t === 1 ? .8 : 1 : .8]); }
    this.lathe(x, y, low, rings, id, { ...part, flutes: o.flutes ? o.flutes * (half ? (o.to - o.from) / 360 : 1) : 0, top: false }); const q = r * .84;
    if (order === 'corinthian') {
      this.lathe(x, y, high, [[q * 1.12, 0, .8], [q * 1.15, r * .07], [q * 1.06, r * .13, .7]], look, { ...part, top: false }); this.lathe(x, y, high + r * .13, [[q * 1.10, 0, .8], [q * 1.24, r * .9], [q * 1.34, r * 1.35], [q * 1.62, cap - r * .42, .75]], look, { ...part, orn: 'acanthus', repeat: half ? (o.to - o.from) / 360 : 1, smooth: true, top: false, leaf: true });
      if (this.fine) for (let i = 0; i < 4; i++) { const a = (45 + i * 90 + turn) * TURN, c = Math.cos(a), s = Math.sin(a); if (half && Math.cos(a - dir) < -.1) continue; this.scroll(x + c * q * 1.72, y + s * q * 1.72, z1 - r * .62, r * .30, r * .26, a, look); }
      const w = q * 1.98, m = q * 1.55, ring = []; for (let i = 0; i < 4; i++) { const a = (45 + i * 90 + turn) * TURN, b = (90 + i * 90 + turn) * TURN; ring.push([x + Math.cos(a - .07) * w * 1.2, y + Math.sin(a - .07) * w * 1.2], [x + Math.cos(a + .07) * w * 1.2, y + Math.sin(a + .07) * w * 1.2], [x + Math.cos(b) * m, y + Math.sin(b) * m]); } this.prism(ring, z1 - r * .30, z1, look, { floor: true });
    } else if (order === 'ionic') {
      this.lathe(x, y, high, [[q, 0, .8], [q * 1.06, r * .06], [q * 1.02, r * .12, .7], [q * 1.12, r * .3], [q * 1.34, r * .62], [q * 1.3, r * .74, .7]], look, { ...part, top: false }); const a = turn * TURN, c = Math.cos(a), s = Math.sin(a);
      for (const i of [-1, 1]) for (const j of [-1, 1]) if (this.fine || j < 0) this.scroll(x + c * i * q * 1.28 - s * j * q * .98, y + s * i * q * 1.28 + c * j * q * .98, high + r * .42, r * .42, r * .42, a - Math.PI / 2 * -j, look); this.box(x, y, q * 3.0, q * 2.6, z1 - r * .22, z1, look, { turn, floor: true });
    } else { this.lathe(x, y, high, [[q, 0, .85], [q * 1.0, r * .28], [q * 1.1, r * .32], [q * 1.06, r * .38, .75], [q * 1.14, r * .48], [q * 1.42, r * .68, .9]], look, { ...part, top: false }); this.box(x, y, q * 3.0, q * 3.0, z1 - r * .34, z1, look, { turn, floor: true }); }
  }
  /** The same surface with grooves: its pattern runs once from groove to groove. */
  fluted(id) { const key = 'flutes ' + id; if (this.names.has(key)) return this.names.get(key); const row = [...this.looks[id]]; row[3] = KINDS.flutes; this.looks.push(row); this.names.set(key, this.looks.length - 1); return this.looks.length - 1; }
  /** A volute: a short roll seen from its end, which faces `way` (radians). */
  scroll(x, y, z, r, w, way, look) {
    const c = Math.cos(way), s = Math.sin(way), n = this.fine > 1 ? 10 : 7, id = this.id(look), first = this.n; const at = (a, out, k = 1) => [x + c * out - s * Math.cos(a) * r * k, y + s * out + c * Math.cos(a) * r * k, z + Math.sin(a) * r * k];
    for (let q = 0; q <= n; q++) { const a = q / n * 2 * Math.PI, v = [-s * Math.cos(a), c * Math.cos(a), Math.sin(a)]; for (const e of [-w / 2, w / 2]) this.free(this.corner(...at(a, e), ...v, a * r, e, id, 0, .75, 0)); } for (let q = 0; q < n; q++) { const i = first + q * 2; this.tri(i, i + 1, i + 3); this.tri(i, i + 3, i + 2); }
    for (const [out, turn] of [[w / 2, -1], [-w / 2, 1]]) {   // each end: a raised rim and a rosette sunk within it
      const ring = (e, k) => { const l = []; for (let q = 0; q < n; q++) l.push(at(turn * q / n * 2 * Math.PI, e, k)); return l; }, disc = Array.from({ length: n }, (_, q) => { const a = q / n * 2 * Math.PI; return [.5 + .5 * Math.cos(a), .5 + .5 * Math.sin(a)]; }); if (this.fine < 2) { this.poly(ring(out, 1), look, { orn: 'rosette', uv: disc }); continue; }
      const A = ring(out, 1), B = ring(out * (1 - .22), .58); for (let q = 0; q < n; q++) { const j = (q + 1) % n; this.poly([A[q], A[j], B[j], B[q]], look, { open: [1, 1, .5, .5] }); } this.poly(B, look, { orn: 'rosette', uv: disc });
    }
  }
  /** A carved figure from data/figures.json, looking towards `way` degrees (270 is south). o: scale, mirror. */
  statue(name, x, y, z, way, look, o = {}) {
    const f = this.figures?.[name]; if (!f) return; const g = f[this.fine > 1 ? 0 : 1], id = this.id(look), k = o.scale ?? 1, a = (way + 90) * TURN, c = Math.cos(a), s = Math.sin(a), m = o.mirror ? -1 : 1, first = this.n; this.free(0);
    for (let i = 0; i < g.open.length; i++) { const p = i * 3, X = g.position[p] * k * m, Y = g.position[p + 1] * k, nx = g.normal[p] * m, ny = g.normal[p + 1]; this.free(this.corner(x + X * c - Y * s, y + X * s + Y * c, z + g.position[p + 2] * k, nx * c - ny * s, nx * s + ny * c, g.normal[p + 2], X * m + Y, g.position[p + 2] * k, id, 0, .25 + .75 * g.open[i], 0)); }
    for (let i = 0; i < g.index.length; i += 3) this.tri(first + g.index[i], first + g.index[i + (m < 0 ? 2 : 1)], first + g.index[i + (m < 0 ? 1 : 2)]);
  }
  /** A flag on a pole that leans out from a wall: from a to b, [x, y, z]. */
  flag(a, b, look, pole, h = 1.6, w = 2.6) {
    this.bar(a, b, .045, pole, 5); const id = this.id(look), n = 8, l = Math.hypot(...b.map((v, i) => v - a[i])), d = b.map((v, i) => (v - a[i]) / l), first = this.n, side = Math.hypot(d[0], d[1]) || 1, nx = -d[1] / side, ny = d[0] / side;
    for (const turn of [1, -1]) for (let i = 0; i <= n; i++) for (let j = 0; j <= 4; j++) { const t = i / n, q = j / 4, s = l - .1 - t * w, sway = Math.sin(t * 5 + q * 2.2) * .16 * q, z = -q * h; this.free(this.corner(a[0] + d[0] * s + nx * sway, a[1] + d[1] * s + ny * sway, a[2] + d[2] * s + z, nx * turn, ny * turn, .15, 1 - t, 1 - q, id, 0, 1, 0)); }
    for (let f = 0; f < 2; f++) for (let i = 0; i < n; i++) for (let j = 0; j < 4; j++) { const p = first + f * (n + 1) * 5 + i * 5 + j; if (f) { this.tri(p, p + 5, p + 6); this.tri(p, p + 6, p + 1); } else { this.tri(p, p + 6, p + 5); this.tri(p, p + 1, p + 6); } }
  }

  wall(a, b) { const w = new Wall(this, a, b); this.walls.push(w); return w; }
  /** Part of a circle seen from outside, from angle a0 to a1 in degrees (0 east, 90 north), against the clock. */
  bow(x, y, r, a0, a1, ry) { const w = new Wall(this, null, null, { x, y, r, a0: a0 * TURN, a1: a1 * TURN }); this.walls.push(w); return w; }
  /** Walls along an outline [[x, y], ...]; mouldings meet at its corners. A corner may be { x, y, r, a0, a1 } for a round one. */
  around(points, closed = true) {
    const out = [], n = points.length, flat = p => Array.isArray(p), start = p => flat(p) ? p : [p.x + p.r * Math.cos(p.a0 * TURN), p.y + p.r * Math.sin(p.a0 * TURN)], end = p => flat(p) ? p : [p.x + p.r * Math.cos(p.a1 * TURN), p.y + p.r * Math.sin(p.a1 * TURN)];
    for (let i = 0; i < n; i++) { const p = points[i], q = points[(i + 1) % n]; if (!flat(p)) out.push(this.bow(p.x, p.y, p.r, p.a0, p.a1)); if (i === n - 1 && !closed) break; const a = end(p), b = start(q); if (Math.hypot(b[0] - a[0], b[1] - a[1]) > .03) out.push(this.wall(a, b)); }
    this.join(out, closed); return out;
  }
  join(walls, closed = true) { for (let i = 0; i < walls.length; i++) { if (i === walls.length - 1 && !closed) break; const a = walls[i], b = walls[(i + 1) % walls.length], [ax, ay] = a.normal(a.L), [bx, by] = b.normal(0), t = Math.atan2(ax * by - ay * bx, ax * bx + ay * by); if (Math.abs(t) > 2.8) continue; a.m1 = b.m0 = Math.tan(t / 2); if (t < -.2) { a.fins.push([a.L, -9, 999, Math.min(b.L, 30) * Math.sin(-t), -1]); b.fins.push([0, -9, 999, Math.min(a.L, 30) * Math.sin(-t), 1]); } } }

  /** Works out for every face on a wall what stands in the way of the sun, as distance over depth: how far to the next thing on the left, on the right, above and below, divided by how far that thing stands out before the face. Then the lists go to the graphics card. */
  done() {
    for (const w of this.walls) for (const [first, count, U, Z, D, hole] of w.faces) {
      let left = null, right = null, top = null, foot = null, l = 12, r = 12, t = 12, b = 6;
      const lid = o => { if (Z >= o[2] || U < o[0] || U > o[1] || o[3] < D + .012) return; const q = (o[2] - Z) / (o[3] - D); if (q < t) { t = q; top = o; } }, fin = f => { if (Z < f[1] || Z > f[2] || f[3] < D + .012) return; const q = (U - f[0]) * f[4] / (f[3] - D); if (q <= 0) return; if (f[4] > 0) { if (q < l) { l = q; left = f; } } else if (q < r) { r = q; right = f; } };
      for (const o of w.lids) lid(o); for (const f of w.fins) fin(f); for (const o of w.shelves) if (Z > o[2] && U >= o[0] && U <= o[1] && o[3] > D + .012) { const q = (Z - o[2]) / (o[3] - D); if (q < b) { b = q; foot = o; } }
      if (hole) { lid([hole[0], hole[1], hole[3], hole[4]]); fin([hole[0], hole[2], hole[3], hole[4], 1]); fin([hole[1], hole[2], hole[3], hole[4], -1]); }
      for (let i = first; i < first + count; i++) { const p = i * 4, u = this.Q[p], z = this.Q[p + 1], d = this.Q[p + 2]; this.Q[p] = left ? Math.max(-9, (u - left[0]) / Math.max(left[3] - d, .01)) : FREE; this.Q[p + 1] = right ? Math.max(-9, (right[0] - u) / Math.max(right[3] - d, .01)) : FREE; this.Q[p + 2] = top ? Math.max(-9, (top[2] - z) / Math.max(top[3] - d, .01)) : FREE; this.Q[p + 3] = foot ? Math.max(0, (z - foot[2]) / Math.max(foot[3] - d, .01)) : FREE; }
    }
    const { n } = this, half = new Uint16Array(n * 4), f = new Float32Array(1), bits = new Uint32Array(f.buffer); for (let i = 0; i < n * 4; i++) { f[0] = this.Q[i]; const b = bits[0], s = b >>> 16 & 0x8000, e = (b >>> 23 & 255) - 112; half[i] = e <= 0 ? s : s | e << 10 | b >>> 13 & 1023; }
    return { position: this.P.slice(0, n * 3), normal: this.N.slice(0, n * 4), uv: this.U.slice(0, n * 2), cave: half, look: this.K.slice(0, n * 4), index: new Uint32Array([...this.cast, ...this.rest]), cast: this.cast.length, looks: new Float32Array(this.looks.flat()) };
  }
}

/** Points of an arch from its left foot to its right one, [u, z]. kind: round, pointed, flat (a shallow curve). */
export function curve(u0, u1, z1, kind, n) {
  const w = u1 - u0, m = (u0 + u1) / 2, out = []; if (kind === 'pointed') { const k = 1, R = w * k, h = Math.sqrt(R * R - (R - w / 2) ** 2); for (let i = 0; i <= n; i++) { const t = i / n, left = t <= .5, a = (left ? t : 1 - t) * 2 * Math.acos((R - w / 2) / R); out.push([left ? u0 + R - R * Math.cos(a) : u1 - R + R * Math.cos(a), z1 - h + R * Math.sin(a)]); } return out; }
  if (kind === 'flat') { const h = w * .12, R = (w * w / 4 + h * h) / (2 * h), a0 = Math.asin(w / 2 / R); for (let i = 0; i <= n; i++) { const a = -a0 + 2 * a0 * i / n; out.push([m + R * Math.sin(a), z1 - R + R * Math.cos(a)]); } return out; }
  for (let i = 0; i <= n; i++) { const a = Math.PI * (1 - i / n); out.push([m + w / 2 * Math.cos(a), z1 - w / 2 + w / 2 * Math.sin(a)]); } return out;
}
/** Outlines of mouldings, [how far out, how high] from the wall and up, for one of height h that stands out by d. */
export const PROFILE = {
  band: (h, d) => [[0, 0], [d, 0], [d, h], [0, h]],
  sill: (h, d) => [[0, 0], [d * .7, 0], [d * .7, h * .25], [d, h * .3], [d, h * .85], [0, h]],
  torus: (h, d) => [[0, 0], [d * .75, h * .08], [d, h * .3], [d, h * .7], [d * .75, h * .92], [0, h]],
  cove: (h, d) => [[0, 0], [d * .12, 0], [d * .14, h * .12], [d * .25, h * .4], [d * .5, h * .66], [d * .88, h * .78], [d, h * .8], [d, h], [0, h * 1.02]],
  // bed mould, a level underside, the face, and a hollow and a bulge on top
  cornice: (h, d) => [[0, 0], [d * .10, h * .03], [d * .16, h * .12], [d * .28, h * .22], [d * .32, h * .30], [d * .80, h * .30], [d * .80, h * .58], [d * .84, h * .62], [d * .90, h * .74], [d * .98, h * .84], [d, h * .92], [d, h * .97], [0, h]],
  // a frame around doors and windows: two steps and a raised rim
  frame: (h, d) => [[0, 0], [d * .45, 0], [d * .45, h * .38], [d * .65, h * .40], [d * .65, h * .72], [d, h * .78], [d, h * .96], [0, h]],
};

export class Wall {
  constructor(model, a, b, bow) {
    Object.assign(this, { model, m0: 0, m1: 0, lids: [], fins: [], shelves: [], faces: [], bow }); if (bow) { this.L = bow.r * (bow.a1 - bow.a0); this.step = Math.max(.25, bow.r * (model.fine > 1 ? .22 : .36)); return; }
    this.L = Math.hypot(b[0] - a[0], b[1] - a[1]); this.a = a; this.t = [(b[0] - a[0]) / this.L, (b[1] - a[1]) / this.L]; this.n = [this.t[1], -this.t[0]]; this.step = Infinity;
  }
  normal(u) { if (!this.bow) return this.n; const a = this.bow.a0 + u / this.bow.r; return [Math.cos(a), Math.sin(a)]; }
  /** Place in the building's axes. */
  at(u, d = 0) { if (!this.bow) return [this.a[0] + this.t[0] * u + this.n[0] * d, this.a[1] + this.t[1] * u + this.n[1] * d]; const a = this.bow.a0 + u / this.bow.r, r = this.bow.r + d; return [this.bow.x + r * Math.cos(a), this.bow.y + r * Math.sin(a)]; }
  way(u = 0) { const [x, y] = this.normal(u); return Math.atan2(y, x) / TURN; }
  /** Tells the wall that something stands out by d between u0 and u1, z0 and z1, so that it shades what is beside and below. */
  stands(u0, u1, z0, z1, d) { this.lids.push([u0, u1, z0, d]); this.fins.push([u0, z0, z1, d, -1], [u1, z0, z1, d, 1]); this.shelves.push([u0, u1, z1, d]); }

  /** Four corners [u, z, d] against the clock as seen from outside, facing [across, up, out]. The workhorse of everything below. */
  quad(p, facing, look, o = {}) {
    const m = this.model, id = m.id(look), orn = o.orn ? typeof o.orn === 'number' ? o.orn : NAMES.indexOf(o.orn) : 0, pieces = this.bow ? Math.max(1, Math.ceil((Math.max(p[1][0], p[2][0]) - Math.min(p[0][0], p[3][0])) / this.step - .01)) : 1, uv = o.uv || p.map(q => [q[0], q[1]]), mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t), seed = o.seed ?? 0, open = o.open === undefined ? [1, 1, 1, 1] : Array.isArray(o.open) ? o.open : [o.open, o.open, o.open, o.open], first = m.n, [fu, fz, fd] = facing;
    for (let i = 0; i <= pieces; i++) { const t = i / pieces; for (const [a, b] of [[0, 1], [3, 2]]) { const q = mix(p[a], p[b], t), w = mix(uv[a], uv[b], t), [x, y] = this.at(q[0], q[2]), [nx, ny] = this.normal(q[0]); m.corner(x, y, q[1], nx * fd - ny * fu, ny * fd + nx * fu, fz, w[0], w[1], id, orn, open[a] + (open[b] - open[a]) * t, seed, q[0], q[1], q[2]); } }
    for (let i = 0; i < pieces; i++) { const a = first + i * 2; m.tri(a, a + 2, a + 3); m.tri(a, a + 3, a + 1); }
    if (fd > .3) this.faces.push([first, m.n - first, (p[0][0] + p[1][0] + p[2][0] + p[3][0]) / 4, (p[0][1] + p[1][1] + p[2][1] + p[3][1]) / 4, (p[0][2] + p[2][2]) / 2, o.hole]); else for (let i = first; i < m.n; i++) m.free(i);
  }
  /** A flat piece of wall, d metres out. orn: carve ornament on it, as a whole panel, or as a strip whose motifs repeat along it (`motif` sets how wide one is, m). */
  panel(u0, u1, z0, z1, look, o = {}) {
    if (u1 - u0 < .005 || z1 - z0 < .005) return; const d = o.d || 0; let uv = o.uv; if (o.orn) { const r = this.strip(o.orn, u1 - u0, z1 - z0, o.motif); uv = [[0, 0], [r, 0], [r, 1], [0, 1]]; if (o.flip) uv = uv.map(q => [r - q[0], q[1]]); }
    this.quad([[u0, z0, d], [u1, z0, d], [u1, z1, d], [u0, z1, d]], [0, 0, 1], look, { ...o, uv });
  }
  /** How often the picture of a strip fits, in whole motifs. */
  strip(orn, long, high, motif) { const [, , w, h, many] = RECT[orn]; if (!many) return 1; const one = motif || w / many / h * high; return Math.max(1, Math.round(long / one)) / many; }
  /** A block that stands out from d0 to d. Leaves out its back. `skip` names faces to leave out: l, r, t, b. o.orn is carved on its front; o.shade false keeps its shadow off the wall. */
  block(u0, u1, z0, z1, d, look, o = {}) {
    const d0 = o.d0 || 0, s = o.skip || '', side = o.side || look; this.panel(u0, u1, z0, z1, look, { ...o, d }); const e = d - d0; if (o.shade !== false && e > .02) this.stands(u0, u1, z0, z1, d);
    if (!s.includes('l')) this.quad([[u0, z0, d0], [u0, z0, d], [u0, z1, d], [u0, z1, d0]], [-1, 0, 0], side, { uv: [[0, z0], [e, z0], [e, z1], [0, z1]], open: [.6, 1, 1, .6] }); if (!s.includes('r')) this.quad([[u1, z0, d], [u1, z0, d0], [u1, z1, d0], [u1, z1, d]], [1, 0, 0], side, { uv: [[0, z0], [e, z0], [e, z1], [0, z1]], open: [1, .6, .6, 1] });
    if (!s.includes('b')) this.quad([[u0, z0, d0], [u1, z0, d0], [u1, z0, d], [u0, z0, d]], [0, -1, 0], side, { uv: [[u0, 0], [u1, 0], [u1, e], [u0, e]], open: [.45, .45, .8, .8] }); if (!s.includes('t')) this.quad([[u0, z1, d], [u1, z1, d], [u1, z1, d0], [u0, z1, d0]], [0, 1, 0], side, { uv: [[u0, 0], [u1, 0], [u1, e], [u0, e]], open: [1, 1, .7, .7] });
  }

  /** A wall with openings: { u0, u1, z0, z1, arch }. Those at the same height make a row. */
  pierce(u0, u1, z0, z1, holes, look, o = {}) {
    const rows = []; for (const h of [...holes].sort((a, b) => a.z0 - b.z0)) { const r = rows.at(-1); if (r && h.z0 < r.z1 - .01) { r.l.push(h); r.z1 = Math.max(r.z1, h.z1); } else rows.push({ z0: h.z0, z1: h.z1, l: [h] }); } let z = z0;
    for (const r of rows) {
      for (const h of r.l) if (h.arch) r.z1 = Math.max(r.z1, h.z1 + .02); this.panel(u0, u1, z, r.z0, look, o); let u = u0; r.l.sort((a, b) => a.u0 - b.u0);
      for (const h of r.l) { this.panel(u, h.u0, r.z0, r.z1, look, o); this.panel(h.u0, h.u1, r.z0, h.z0, look, o); if (h.arch) { const top = r.z1, pts = curve(h.u0, h.u1, h.z1, h.arch, this.model.fine > 1 ? 12 : 8), d = o.d || 0; for (let i = 0; i + 1 < pts.length; i++) { const [a, az] = pts[i], [b, bz] = pts[i + 1]; if (b - a > 1e-4) this.quad([[a, az, d], [b, bz, d], [b, top, d], [a, top, d]], [0, 0, 1], look, o); } } else this.panel(h.u0, h.u1, h.z1, r.z1, look, o); u = h.u1; }
      this.panel(u, u1, r.z0, r.z1, look, o); z = r.z1;
    }
    this.panel(u0, u1, z, z1, look, o);
  }
  /** What is in an opening: its sides `deep` metres into the wall (`side` names their surface), and at the back a window or door of the surface `glass`. o.count: how many sash windows side by side. o.d: where the wall stands. o.sill: { h, d, look } a ledge below. */
  fill(h, glass, side, o = {}) {
    const deep = h.deep ?? o.deep ?? .3, d0 = o.d || 0, d = d0 - deep, { u0, u1, z0, z1 } = h, m = this.model, seed = o.seed ?? 1 + Math.floor(m.random() * 254), hole = [u0, u1, z0, z1, d0], pts = h.arch ? curve(u0, u1, z1, h.arch, m.fine > 1 ? 12 : 8) : null, zs = pts ? pts[0][1] : z1, id = m.id(glass), row = m.looks[id], nx = (o.count || 1) * row[8], ny = row[9] * (o.rows || 1), fu = u => (u - u0) / (u1 - u0) * nx, fz = z => (z - z0) / (z1 - z0) * ny, opt = o.shade === false ? {} : { hole };
    if (o.glazed !== false) { this.quad([[u0, z0, d], [u1, z0, d], [u1, zs, d], [u0, zs, d]], [0, 0, 1], glass, { uv: [[0, 0], [nx, 0], [nx, fz(zs)], [0, fz(zs)]], seed, ...opt }); if (pts) for (let i = 0; i + 1 < pts.length; i++) { const [a, az] = pts[i], [b, bz] = pts[i + 1]; if (b - a > 1e-4) this.quad([[a, zs, d], [b, zs, d], [b, bz, d], [a, az, d]], [0, 0, 1], glass, { uv: [[fu(a), fz(zs)], [fu(b), fz(zs)], [fu(b), fz(bz)], [fu(a), fz(az)]], seed, ...opt }); } }
    if (deep > .02) {
      const dark = o.dark ?? .5; this.quad([[u0, z0, d0], [u0, z0, d], [u0, zs, d], [u0, zs, d0]], [1, 0, 0], side, { uv: [[0, z0], [deep, z0], [deep, zs], [0, zs]], open: [1, dark, dark, 1] }); this.quad([[u1, z0, d], [u1, z0, d0], [u1, zs, d0], [u1, zs, d]], [-1, 0, 0], side, { uv: [[0, z0], [deep, z0], [deep, zs], [0, zs]], open: [dark, 1, 1, dark] });
      if (o.floor !== false) this.quad([[u0, z0, d0], [u1, z0, d0], [u1, z0 + .02, d], [u0, z0 + .02, d]], [0, 1, 0], side, { uv: [[u0, 0], [u1, 0], [u1, deep], [u0, deep]], open: [1, 1, dark, dark] });
      if (!pts) this.quad([[u0, z1, d], [u1, z1, d], [u1, z1, d0], [u0, z1, d0]], [0, -1, 0], side, { uv: [[u0, 0], [u1, 0], [u1, deep], [u0, deep]], open: [dark * .7, dark * .7, .8, .8] });
      else for (let i = 0; i + 1 < pts.length; i++) { const [a, az] = pts[i], [b, bz] = pts[i + 1], l = Math.hypot(b - a, bz - az); this.quad([[a, az, d], [b, bz, d], [b, bz, d0], [a, az, d0]], [(bz - az) / l, -(b - a) / l, 0], side, { uv: [[a, 0], [b, 0], [b, deep], [a, deep]], open: [dark * .7, dark * .7, .85, .85] }); }
    }
    if (o.sill && m.fine) { const s = o.sill, e = s.over ?? .08; this.mould(u0 - e, u1 + e, z0 - s.h, PROFILE.sill(s.h, s.d), s.look || side, { d0, caps: true }); }
  }
  /** Wall and openings in one go. */
  openings(u0, u1, z0, z1, holes, look, glass, o = {}) { this.pierce(u0, u1, z0, z1, holes, look, { d: o.d }); for (const h of holes) this.fill(h, h.glass || glass, o.side || look, { ...o, ...h }); }

  /** A moulding along the wall: `outline` is a list of [out, up] from the wall's face at the bottom and back to it at the top (see PROFILE). At the ends of the wall it is mitred with its neighbours. o: caps to close its ends, d0, orn { number of the segment: ornament }, lid false when it is too thin to shade the wall. */
  mould(u0, u1, z, outline, look, o = {}) {
    const d0 = o.d0 || 0, n = outline.length, m0 = u0 <= .001 && !o.caps ? this.m0 : 0, m1 = u1 >= this.L - .001 && !o.caps ? this.m1 : 0, far = Math.max(...outline.map(p => p[0])), N = []; let run = 0;
    for (let i = 0; i + 1 < n; i++) { const dd = outline[i + 1][0] - outline[i][0], dz = outline[i + 1][1] - outline[i][1], l = Math.hypot(dd, dz) || 1; N.push([dz / l, -dd / l, l]); }
    for (let i = 0; i + 1 < n; i++) {
      const [a, az] = outline[i], [b, bz] = outline[i + 1], l = N[i][2]; if (l < 1e-4) continue; const soft = (j, k) => N[j] && N[k] && N[j][2] > 1e-4 && N[k][2] > 1e-4 && N[j][0] * N[k][0] + N[j][1] * N[k][1] > .72, avg = (j, k) => soft(j, k) ? [N[j][0] + N[k][0], N[j][1] + N[k][1]] : N[i], low = avg(i - 1, i), high = avg(i, i + 1);
      // what of the moulding itself hangs over this strip of it
      let hang = null, best = 12; const md = (a + b) / 2, mz = (az + bz) / 2; for (let j = i + 1; j < n; j++) if (outline[j][0] > md + .01 && outline[j][1] > mz) { const q = (outline[j][1] - mz) / (outline[j][0] - md); if (q < best) { best = q; hang = outline[j]; } }
      const down = N[i][1] < -.3, open = down ? .62 : hang ? .82 : 1, orn = o.orn?.[i], r = orn ? this.strip(orn, u1 - u0, l, o.motif) : 0, uv = orn ? [[0, 0], [r, 0], [r, 1], [0, 1]] : [[u0, run], [u1, run], [u1, run + l], [u0, run + l]];
      this.slab(u0 - a * m0, u1 + a * m1, z + az, d0 + a, u0 - b * m0, u1 + b * m1, z + bz, d0 + b, low, high, look, { uv, orn, open, hang: hang && [u0 - 9, u1 + 9, z + hang[1], d0 + hang[0]], seed: o.seed }); run += l;
    }
    if (o.caps) for (const [u, s] of [[u0, -1], [u1, 1]]) for (let i = 0; i + 1 < n; i++) { const [a, az] = outline[i], [b, bz] = outline[i + 1]; if (Math.abs(bz - az) < 1e-4) continue; const p = [[u, z + az, d0], [u, z + az, d0 + a], [u, z + bz, d0 + b], [u, z + bz, d0]], q = bz > az ? p : [p[3], p[2], p[1], p[0]]; this.quad(s < 0 ? q : [q[1], q[0], q[3], q[2]], [s, 0, 0], look, { uv: (s < 0 ? q : [q[1], q[0], q[3], q[2]]).map(v => [v[2], v[1]]), open: .85 }); }
    if (o.lid !== false && far > .02) { const at = outline.find(p => p[0] > far * .75); this.lids.push([u0 - (m0 ? 9 : 0), u1 + (m1 ? 9 : 0), z + at[1], d0 + far]); this.shelves.push([u0, u1, z + outline[n - 1][1], d0 + far]); if (o.caps) this.fins.push([u0, z, z + outline[n - 1][1], d0 + far * .8, -1], [u1, z, z + outline[n - 1][1], d0 + far * .8, 1]); }
  }
  /** One strip of a moulding, with its own direction at the lower and the upper edge. */
  slab(a0, a1, az, ad, b0, b1, bz, bd, low, high, look, o) {
    const m = this.model, id = m.id(look), orn = o.orn ? NAMES.indexOf(o.orn) : 0, pieces = this.bow ? Math.max(1, Math.ceil((a1 - a0) / this.step - .01)) : 1, first = m.n;
    for (let i = 0; i <= pieces; i++) { const t = i / pieces; for (const [u, z, d, n, uv0, uv1] of [[a0 + (a1 - a0) * t, az, ad, low, o.uv[0], o.uv[1]], [b0 + (b1 - b0) * t, bz, bd, high, o.uv[3], o.uv[2]]]) { const [x, y] = this.at(u, d), [nx, ny] = this.normal(u); m.corner(x, y, z, nx * n[0], ny * n[0], n[1], uv0[0] + (uv1[0] - uv0[0]) * t, uv0[1], id, orn, o.open, o.seed ?? 0, u, z, d); } }
    for (let i = 0; i < pieces; i++) { const a = first + i * 2; m.tri(a, a + 2, a + 3); m.tri(a, a + 3, a + 1); }
    if (low[0] + high[0] > .5) { const at = [first, m.n - first, (a0 + a1) / 2, (az + bz) / 2, (ad + bd) / 2, null]; this.faces.push(at); if (o.hang) { const h = o.hang; at[5] = [h[0] - 99, h[1] + 99, -99, h[2], h[3]]; } } else for (let i = first; i < m.n; i++) m.free(i);
  }
  /** A row of equal blocks: teeth under a cornice, brackets. `every` is how far apart their middles are; whole ones fill the length. draw(u) may draw each instead. */
  row(u0, u1, every, draw) { const n = Math.max(1, Math.round((u1 - u0) / every)), w = (u1 - u0) / n; for (let i = 0; i < n; i++) draw(u0 + (i + .5) * w, i, w); }
  dentils(u0, u1, z0, z1, d, wide, every, look, o = {}) { if (!this.model.fine) return; this.row(u0, u1, every, u => this.block(u - wide / 2, u + wide / 2, z0, z1, d, look, { skip: 't', shade: false, ...o })); }
  /** A scrolled bracket under a cornice, seen from the side like an S: w wide, h high, d deep, its top at z1. */
  bracket(u, z1, w, h, d, look, o = {}) { this.mould(u - w / 2, u + w / 2, z1 - h, [[0, 0], [d * .22, h * .02], [d * .30, h * .16], [d * .30, h * .42], [d * .48, h * .62], [d * .86, h * .66], [d, h * .78], [d, h], [0, h]], look, { caps: true, lid: false, ...o }); }

  /** A flat column on the wall, with base and capital. order: corinthian, doric or plain. o.orn: a panel carved on its shaft, o.blocks look for a banded one. */
  pilaster(u, w, z0, z1, d, order, look, o = {}) {
    const a = u - w / 2, b = u + w / 2, foot = o.base === false ? 0 : w * .45, cap = order === 'corinthian' ? w * 1.15 : order === 'plain' ? 0 : w * .45, d0 = o.d0 || 0; if (foot) { this.block(a - w * .1, b + w * .1, z0, z0 + foot * .5, d0 + d + w * .1, look, { d0 }); this.mould(a, b, z0 + foot * .5, PROFILE.torus(foot * .5, w * .08), look, { d0: d0 + d, caps: true, lid: false }); }
    this.block(a, b, z0 + foot, z1 - cap, d0 + d, look, { d0, orn: o.orn, skip: 'tb' }); if (!cap) return;
    if (order === 'corinthian') { this.block(a, b, z1 - cap, z1 - w * .16, d0 + d + w * .06, look, { d0, orn: 'acanthus', motif: w / 2.5, skip: 't' }); this.block(a - w * .14, b + w * .14, z1 - w * .16, z1, d0 + d + w * .16, look, { d0 }); } else { this.mould(a, b, z1 - cap, [[0, 0], [w * .05, w * .04], [0, w * .09], [0, w * .16], [w * .06, w * .2], [w * .12, w * .28]], look, { d0: d0 + d, caps: true, lid: false }); this.block(a - w * .12, b + w * .12, z1 - w * .17, z1, d0 + d + w * .12, look, { d0 }); }
  }
  /** A frame around an opening, standing out by d and `w` wide; follows an arch. o.key: a keystone. */
  surround(h, w, d, look, o = {}) {
    const n = this.model.fine > 1 ? 12 : 8, pts = h.arch ? curve(h.u0, h.u1, h.z1, h.arch, n) : [[h.u0, h.z1], [h.u1, h.z1]], d0 = o.d0 || 0, line = [[h.u0, h.z0], ...pts, [h.u1, h.z0]].filter((p, i, l) => !i || Math.hypot(p[0] - l[i - 1][0], p[1] - l[i - 1][1]) > .01), k = line.length, out = [];
    for (let i = 0; i < k; i++) { const a = line[Math.max(0, i - 1)], b = line[i], c = line[Math.min(k - 1, i + 1)]; let ax = b[0] - a[0], ay = b[1] - a[1], bx = c[0] - b[0], by = c[1] - b[1]; if (!i) { ax = bx; ay = by; } if (i === k - 1) { bx = ax; by = ay; } const la = Math.hypot(ax, ay), lb = Math.hypot(bx, by), px = -ay / la, py = ax / la, qx = -by / lb, qy = bx / lb, sx = px + qx, sy = py + qy, f = 2 / (sx * sx + sy * sy); out.push([sx * f, sy * f]); }
    const steps = o.plain ? [[0, 1]] : [[0, .62], [.42, .82], [.8, 1]]; let run = 0;
    for (let i = 0; i + 1 < k; i++) { const [p, q] = [line[i], line[i + 1]], [e, f] = [out[i], out[i + 1]], l = Math.hypot(q[0] - p[0], q[1] - p[1]), at = (r, t, dd) => [t ? q[0] + f[0] * w * r : p[0] + e[0] * w * r, t ? q[1] + f[1] * w * r : p[1] + e[1] * w * r, d0 + dd], nx = -(q[1] - p[1]) / l, nz = (q[0] - p[0]) / l;
      steps.forEach(([r, dd], j) => { const r1 = steps[j + 1]?.[0] ?? 1, dl = j ? steps[j - 1][1] : 0; this.quad([at(r, 0, d * dd), at(r, 1, d * dd), at(r1, 1, d * dd), at(r1, 0, d * dd)], [0, 0, 1], look, { uv: [[run, r * w], [run + l, r * w], [run + l, r1 * w], [run, r1 * w]] }); if (dd > dl) this.quad([at(r, 0, d * dl), at(r, 1, d * dl), at(r, 1, d * dd), at(r, 0, d * dd)], [-nx, -nz, 0], look, { open: .7 }); });
      this.quad([at(1, 1, 0), at(1, 0, 0), at(1, 0, d), at(1, 1, d)], [nx, nz, 0], look, { open: .8 }); run += l; }
    const top = Math.max(...pts.map(p => p[1])); if (o.key) { const u = (h.u0 + h.u1) / 2, kw = o.key; this.block(u - kw / 2, u + kw / 2, top - .02, top + w * 1.25, d0 + d * 1.6, look, { d0, orn: o.keyorn }); } if (d > .05) { this.lids.push([h.u0 - w, h.u1 + w, h.arch ? h.z1 - w : h.z1, d0 + d]); this.fins.push([h.u0 - w, h.z0, h.z1, d0 + d, -1], [h.u1 + w, h.z0, h.z1, d0 + d, 1]); this.shelves.push([h.u0 - w, h.u1 + w, h.z1 + w, d0 + d]); }
  }
  /** A gable over a door, a window or a whole front: level cornice, two raking ones and the field between, which may be carved. round: a curved one. */
  pediment(u0, u1, z, h, d, look, o = {}) {
    const d0 = o.d0 || 0, t = o.thick ?? h * .22, m = (u0 + u1) / 2, n = o.round ? this.model.fine > 1 ? 10 : 6 : 2, top = u => o.round ? z + t + (h - t) * Math.sqrt(Math.max(0, 1 - ((u - m) / (m - u0)) ** 2 * .96)) - (h - t) * .2 * (1 - 0) : z + t + (h - t) * (1 - Math.abs(u - m) / (m - u0)); this.mould(u0, u1, z, PROFILE.cornice(t, d), look, { d0, caps: true });
    for (let i = 0; i < n; i++) { const a = u0 + (u1 - u0) * i / n, b = u0 + (u1 - u0) * (i + 1) / n, za = Math.max(z + t, top(a)), zb = Math.max(z + t, top(b)), l = Math.hypot(b - a, zb - za), nu = -(zb - za) / l, nz = (b - a) / l, back = d * .12, p = (u, zz, dd) => [u, zz, d0 + dd];
      this.quad([p(a, z + t, back), p(b, z + t, back), p(b, zb, back), p(a, za, back)], [0, 0, 1], look, o.orn && !o.round ? { orn: o.orn, uv: [[(a - u0) / (u1 - u0), 0], [(b - u0) / (u1 - u0), 0], [(b - u0) / (u1 - u0), (zb - z - t) / (h - t)], [(a - u0) / (u1 - u0), (za - z - t) / (h - t)]] } : {});
      this.quad([p(a, za, back), p(b, zb, back), p(b, zb, d * .8), p(a, za, d * .8)], [-nu, -nz, 0], look, { open: .6 }); this.quad([p(a, za, d * .8), p(b, zb, d * .8), p(b, zb + t * .55, d * .8), p(a, za + t * .55, d * .8)], [0, 0, 1], look); this.quad([p(a, za + t * .55, d * .8), p(b, zb + t * .55, d * .8), p(b, zb + t, d), p(a, za + t, d)], [0, -.5, .8], look); this.quad([p(a, za + t, d), p(b, zb + t, d), p(b, zb + t * 1.1, 0), p(a, za + t * 1.1, 0)], [nu, nz, 0], look); }
    this.lids.push([u0, u1, z + h, d0 + d]);
  }
  /** A stone railing: rails, posts every so many metres, balusters between. */
  balustrade(u0, u1, z, h, d, look, cut, o = {}) {
    const t = o.thick ?? .3, d0 = d - t, e = h * .16; this.block(u0, u1, z, z + e, d, look, { d0, skip: 'b' }); this.mould(u0, u1, z + h - e, PROFILE.band(e, t * 1.25), look, { d0: d0 - t * .1, caps: true, lid: false }); this.quad([[u1, z + h - e, d0], [u0, z + h - e, d0], [u0, z + h, d0], [u1, z + h, d0]], [0, 0, -1], look);
    this.row(u0, u1, o.every ?? 4, (u, i, w) => { const p = o.post ?? .5; this.block(u - w / 2 - (i ? p / 2 : 0), u - w / 2 + p / (i ? 2 : 1), z, z + h, d + .03, look, { d0: d0 - .03, shade: false }); const a = u - w / 2 + p / (i ? 2 : 1), b = u + w / 2 - p / 2, r = Math.max(1, Math.round((b - a) / (h * .32))) / 8; for (const [q, s] of [[d - t * .3, 1], [d0 + t * .3, -1]]) this.quad(s > 0 ? [[a, z + e, q], [b, z + e, q], [b, z + h - e, q], [a, z + h - e, q]] : [[b, z + e, q], [a, z + e, q], [a, z + h - e, q], [b, z + h - e, q]], [0, 0, s], cut, { orn: 'balusters', uv: [[0, .12], [r, .12], [r, .88], [0, .88]], open: .85 }); }); this.block(u1 - (o.post ?? .5), u1, z, z + h, d + .03, look, { d0: d0 - .03, shade: false });
  }
  /** Letters cut into the wall or, with a cutout surface, set on it: h is the height of a capital. Returns how wide they are. o.at: middle, left. */
  text(words, u, z, h, look, o = {}) {
    const [, high] = LETTERS_AT, k = h / 27, wide = [...words].reduce((s, c) => s + (LETTERS[c]?.[1] ?? 14) * k * (o.wide ?? 1), 0); let x = o.at === 'left' ? u : u - wide / 2;
    for (const c of words) { const l = LETTERS[c], w = (l?.[1] ?? 14) * k * (o.wide ?? 1); if (l) this.quad([[x, z - 7.4 * k, o.d ?? .004], [x + w, z - 7.4 * k, o.d ?? .004], [x + w, z + (high - 7.4) * k, o.d ?? .004], [x, z + (high - 7.4) * k, o.d ?? .004]], [0, 0, 1], look, { orn: 'letters', uv: [[l[0] / 1024, 0], [(l[0] + l[1]) / 1024, 0], [(l[0] + l[1]) / 1024, 1], [l[0] / 1024, 1]] }); x += w; } return wide;
  }
  /** Steps going down and out from the wall: `n` of them from height z to the ground. They run round their ends too if o.wrap. */
  steps(u0, u1, z, n, tread, look, o = {}) { const r = z / n; for (let i = 0; i < n; i++) { const d = (o.d || 0) + tread * (i + 1), e = o.wrap ? tread * i : 0; this.block(u0 - e, u1 + e, 0, z - r * i, d, look, { d0: o.d || 0, skip: 'b', shade: false }); } }
}
