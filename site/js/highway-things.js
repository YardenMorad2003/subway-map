// What stands on a highway: lamps on tall masts, the concrete wall between the two directions, and green signs on gantries. Computers only, near the camera.
// Built from the highways' lanes that bridges.js has loaded for the cars (highways.json, with the heights of cuts and raised junctions), one square of 2 km at a time.
// Real: where the carriageways run and how many lanes they have, and in the city where each gantry and each arm with a sign stands and how long it is (the city's outlines, tools/opendata/signs.py). Made up: every lamp and wall, gantries outside the city, and the words on the signs,
// which name the part of the region that lies ahead of the road (see AHEAD); no exit numbers, no route shields, no logos.
import * as THREE from 'three';
import { covered, listed } from './city-signs.js';
const { max, min, hypot, abs, floor, round, PI } = Math, STEP = 20, NEAR = 1500, FAR = 2600, HIGH = 1300;
const CONCRETE = [.47, .46, .44], STEEL = [.50, .52, .53], DARK = [.20, .21, .22], GREEN = [.03, .30, .16];
/** Places a sign can name, on the map in metres: the one that lies most nearly ahead is written on it. */
export const AHEAD = [['Manhattan', -2500, 3500], ['Brooklyn', -1500, -8500], ['Bronx', 5500, 13500], ['Queens', 9000, 500], ['Staten Island', -17000, -17500], ['New Jersey', -21000, 2000], ['Long Island', 34000, 3000], ['New England', 17000, 27000], ['Upstate', -1000, 36000], ['Kennedy Airport', 14500, -9900], ['LaGuardia Airport', 6600, 5300], ['Newark Airport', -19500, -4200]];

/** Collects boxes and flat pieces with a colour for each corner. */
class Heap {
  constructor() { this.p = []; this.n = []; this.c = []; this.u = []; this.i = []; }
  /** Four corners in turn [x, y, h] (map), a colour, and for a sign its place on the sheet of words. */
  quad(q, color, uv = null) {
    const [a, b, c] = q, ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2]; let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = hypot(nx, ny, nz) || 1, k = this.p.length / 3;
    q.forEach((v, j) => { this.p.push(v[0], v[2], -v[1]); this.n.push(nx / l, nz / l, -ny / l); this.c.push(...color); this.u.push(...(uv ? uv[j] : [-1, -1])); }); this.i.push(k, k + 1, k + 2, k, k + 2, k + 3);
  }
  /** Four corners with a colour each. */
  fade(q, colors) { const k = this.p.length / 3; q.forEach((v, j) => { this.p.push(v[0], v[2], -v[1]); this.n.push(0, 1, 0); this.c.push(...colors[j]); this.u.push(-1, -1); }); this.i.push(k, k + 1, k + 2, k, k + 2, k + 3); }
  /** A box: its middle on the ground plan, from z0 to z1, along (ux, uy) half as long as `long`, half as wide as `wide`; `top`: how much narrower it is above. */
  box(x, y, z0, z1, ux, uy, long, wide, color, top = 1) {
    const at = (s, t, z, k) => [x + ux * s * long * k - uy * t * wide * k, y + uy * s * long * k + ux * t * wide * k, z], ring = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
    for (let e = 0; e < 4; e++) { const [s0, t0] = ring[e], [s1, t1] = ring[(e + 1) % 4]; this.quad([at(s0, t0, z0, 1), at(s1, t1, z0, 1), at(s1, t1, z1, top), at(s0, t0, z1, top)], color); }
    this.quad(ring.map(([s, t]) => at(s, t, z1, top)), color);
  }
  geometry(ox, oy) {
    const g = new THREE.BufferGeometry(), p = Float32Array.from(this.p); for (let i = 0; i < p.length; i += 3) { p[i] -= ox; p[i + 2] += oy; }
    g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(Int8Array.from(this.n, v => round(v * 127)), 3, true)); g.setAttribute('color', new THREE.BufferAttribute(Uint8Array.from(this.c, v => round(min(1, v) * 255)), 3, true)); g.setAttribute('word', new THREE.BufferAttribute(Float32Array.from(this.u), 2));
    g.setIndex(new THREE.BufferAttribute(Uint32Array.from(this.i), 1)); g.computeBoundingSphere(); g.boundingSphere.radius += 120; return g;
  }
}

/** A lane's line, [x, y, z, ...], as places every STEP metres with the way it runs. */
function places(path) {
  const out = [], n = path.length / 3; let run = 0, next = 0;
  for (let i = 0; i + 1 < n; i++) { const a = i * 3, b = a + 3, l = hypot(path[b] - path[a], path[b + 1] - path[a + 1]); if (l < .01) continue; const tx = (path[b] - path[a]) / l, ty = (path[b + 1] - path[a + 1]) / l;
    while (next <= run + l) { const t = (next - run) / l; out.push({ x: path[a] + (path[b] - path[a]) * t, y: path[a + 1] + (path[b + 1] - path[a + 1]) * t, z: path[a + 2] + (path[b + 2] - path[a + 2]) * t, tx, ty }); next += STEP; } run += l; }
  return out;
}

export class HighwayThings {
  constructor(shared, small = false) {
    this.small = small; this.object = new THREE.Group(); this.object.visible = false; this.made = new Map(); this.words = null;
    const m = this.material = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }), uniforms = { uDay: shared.uDay, uWords: { get value() { return m.sheet || null; } } };
    m.onBeforeCompile = s => { Object.assign(s.uniforms, uniforms);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 word; varying vec2 vWord;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWord = word;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uDay; uniform sampler2D uWords; varying vec2 vWord;').replace('#include <color_fragment>', `#include <color_fragment>
        if (vWord.x >= 0.) { float ink = texture2D(uWords, vWord).r; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.92), ink); diffuseColor.rgb *= mix(vec3(.55, .58, .62), vec3(1.), uDay * uDay); }   // signs mirror the headlights at night
        else diffuseColor.rgb *= mix(vec3(.10, .11, .14), vec3(1.), uDay * uDay);`); };
    m.customProgramCacheKey = () => 'highway-things';
    this.glow = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, fog: false }); this.day = shared.uDay;   // glow: what shines at night adds its colour to what is there
  }
  /** The sheet of words for the signs, drawn once: one row for each place of AHEAD. */
  sheet() {
    const c = document.createElement('canvas'); c.width = 512; c.height = 128 * 16; const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); g.fillStyle = '#fff'; g.textBaseline = 'middle'; g.textAlign = 'center';
    AHEAD.forEach(([name], k) => { g.font = '600 96px "Helvetica Neue", Arial, sans-serif'; const w = g.measureText(name).width; if (w > 480) g.font = `600 ${floor(96 * 480 / w)}px "Helvetica Neue", Arial, sans-serif`; g.fillText(name, 256, k * 128 + 68); });
    g.strokeStyle = '#fff'; g.lineWidth = 12; g.lineCap = 'round'; g.lineJoin = 'round'; for (let k = 0; k < 2; k++) { const y = (AHEAD.length + k) * 128 + 64; g.beginPath(); g.moveTo(256, y - 46); g.lineTo(256, y + 42); g.moveTo(226, y + 10); g.lineTo(256, y + 44); g.lineTo(286, y + 10); g.stroke(); }   // an arrow down to the lanes
    const t = new THREE.CanvasTexture(c); t.anisotropy = 4; t.flipY = false; t.needsUpdate = true; return t;
  }
  /** Green signs on gantries: one about every 900 m over a carriageway of two lanes or more, with the names of what lies ahead. */
  signs(sq, main, heap) {
    const ROWS = 16, WHITE = [.80, .82, .80];
    for (const r of main) r.p.forEach((q, i) => {
      if (i % 45 !== 18 + (r.k * 7) % 20 || !r.p[i + 2] || i < 2 || this.known?.(sq.x + q.x, sq.y + q.y)) return; const s = [-q.ty, q.tx], hw = r.wide / 2, left = q.mate ? q.mid : hw + 1.3, right = hw + 1.3, z = q.z, at = (o, f, h) => [q.x + s[0] * o - q.tx * f, q.y + s[1] * o - q.ty * f, z + h];
      (this.gantries ||= []).push([round(sq.x + q.x), round(sq.y + q.y), q.tx, q.ty]);
      heap.box(...at(left, 0, 0).slice(0, 2), z, z + 7.4, q.tx, q.ty, .16, .16, STEEL); heap.box(...at(-right, 0, 0).slice(0, 2), z, z + 7.4, q.tx, q.ty, .16, .16, STEEL);
      for (const h of [6.2, 7.3]) heap.box(...at((left - right) / 2, 0, 0).slice(0, 2), z + h - .07, z + h + .07, s[0], s[1], (left + right) / 2, .07, STEEL);   // two chords of the truss and its posts
      for (let o = -right + .9; o < left; o += 1.8) heap.box(...at(o, 0, 0).slice(0, 2), z + 6.2, z + 7.3, s[0], s[1], .05, .05, STEEL);
      const ahead = AHEAD.map(([name, x, y], k) => { const dx = x - sq.x - q.x, dy = y - sq.y - q.y, l = hypot(dx, dy); return [l > 3000 ? (dx * q.tx + dy * q.ty) / l : -2, k]; }).sort((a, b) => b[0] - a[0]), panels = r.lanes >= 3 ? [[hw / 2, ahead[0][1]], [-hw / 2, ahead[1][1]]] : [[0, ahead[0][1]]];
      for (const [o, k] of panels) { const W = min(4.6, r.lanes >= 3 ? hw - .5 : r.wide - .6) / 2, lo = 5.7, hi = 8.3, face = (f, w, a, b, color, uv) => heap.quad([at(o + w, f, b), at(o - w, f, b), at(o - w, f, a), at(o + w, f, a)], color, uv);
        face(.10, W + .08, lo - .08, hi + .08, WHITE); face(.13, W, lo, hi, GREEN); face(.16, W - .15, hi - 1.4, hi - .25, GREEN, [[0, k / ROWS], [1, k / ROWS], [1, (k + 1) / ROWS], [0, (k + 1) / ROWS]]);
        const a = AHEAD.length + (o < 0 ? 1 : 0); face(.16, W - .2, lo + .15, lo + 1.15, GREEN, [[0, a / ROWS], [1, a / ROWS], [1, (a + 1) / ROWS], [0, (a + 1) / ROWS]]); }
    });
  }
  /** The city's own gantries of one square, on the ground and on raised roads: [x, y, x, y, height, which end has a post, and for each road under it where, how wide, its lanes]. The heights are made up. */
  real(rows, dip) {
    const heap = new Heap(), ROWS = 16, WHITE = [.80, .82, .80];
    for (const [a, b, c, d, high, how, ...on] of rows) {
      const ax = a / 10, ay = b / 10, L = hypot(c - a, d - b) / 10, ux = (c - a) / 10 / L, uy = (d - b) / 10 / L, nx = -uy, ny = ux, mx = ax + ux * L / 2, my = ay + uy * L / 2, z = high > 5 ? high / 10 : -(dip?.(mx, my, nx, ny) || 0), at = (s, o, h) => [ax + ux * s + nx * o, ay + uy * s + ny * o, z + h], two = !how && L > 11, W2 = two ? .5 : .12, H = 5.9;
      const bar = (s, S, o, h, H, w = .07) => { const [x, y] = at((s + S) / 2, o, 0); heap.box(x, y, z + h, z + H, ux, uy, (S - s) / 2, w, STEEL); };
      for (const s of how === 1 ? [0] : how === 2 ? [L] : [0, L]) for (const o of two ? [-W2, W2] : [0]) bar(s - .15, s + .15, o, 0, H + 1.5, .15);
      for (const o of two ? [-W2, W2] : [0]) { for (const h of [H, H + 1.3]) bar(0, L, o, h, h + .14); const n = max(2, round(L / 2.2)); for (let k = 0; k < n; k++) { const s = L * k / n, S = L * (k + 1) / n, up = k % 2 ? 1 : 0, e = [H + .07 + (up ? 1.3 : 0), H + .07 + (up ? 0 : 1.3)]; heap.quad([at(s, o, e[0] - .06), at(S, o, e[1] - .06), at(S, o, e[1] + .06), at(s, o, e[0] + .06)], STEEL); } }   // two trusses side by side, or one on an arm
      if (two) { const n = round(L / 1.6); for (let k = 0; k <= n; k++) { const s = L * k / n; heap.quad([at(s - .05, -W2, H + 1.42), at(s + .05, -W2, H + 1.42), at(s + .05, W2, H + 1.42), at(s - .05, W2, H + 1.42)], STEEL); } }
      for (let k = 0; k < on.length; k += 3) {
        const mid = on[k] / 10, wide = on[k + 1] / 10, lanes = abs(on[k + 2]), g = on[k + 2] > 0 ? 1 : -1, tx = nx * g, ty = ny * g, lo = max(.3, mid - wide / 2), hi = min(L - .3, mid + wide / 2), room = hi - lo; if (room < 1.4) continue;
        const ahead = AHEAD.map(([name, x, y], k) => { const dx = x - mx, dy = y - my, l = hypot(dx, dy); return [l > 3000 ? (dx * tx + dy * ty) / l : -2, k]; }).sort((a, b) => b[0] - a[0]), n = lanes >= 3 && room > 8 ? 2 : 1, W = min(4.6, room / n - .5) / 2, high = W > 1.6 ? 2.7 : 1.7, h0 = H + .72 - high / 2, h1 = h0 + high;
        for (let j = 0; j < n; j++) { const s = n > 1 ? lo + room * (j ? .75 : .25) : how === 1 ? hi - W - .1 : how === 2 ? lo + W + .1 : mid, o = -(W2 + .22), word = ahead[min(j, 1)][1], face = (f, w, a, b, color, uv) => heap.quad([[-w, b], [w, b], [w, a], [-w, a]].map(([e, h]) => at(s + e * g, (o - f) * g, h)), color, uv);   // seen by who drives along (tx, ty)
          face(0, W + .08, h0 - .08, h1 + .08, WHITE); face(.03, W, h0, h1, GREEN); face(-.05, W + .08, h0 - .08, h1 + .08, [.27, .28, .28]); const line = min(1.15, high * .42); face(.06, W - .15, h1 - line - .22, h1 - .22, GREEN, [[0, word / ROWS], [1, word / ROWS], [1, (word + 1) / ROWS], [0, (word + 1) / ROWS]]); if (high > 2) { const a = AHEAD.length + j % 2; face(.06, W - .2, h0 + .15, h0 + 1.15, GREEN, [[0, a / ROWS], [1, a / ROWS], [1, (a + 1) / ROWS], [0, (a + 1) / ROWS]]); } }
      }
    }
    const x = floor(rows[0][0] / 10 / 2000) * 2000, y = floor(rows[0][1] / 10 / 2000) * 2000, m = new THREE.Mesh(heap.geometry(x, y), this.material); m.position.set(x, 0, -y); m.updateMatrix(); m.matrixAutoUpdate = false; return m;
  }
  /** Everything of one square of highways. */
  build(sq) {
    const heap = new Heap(), lights = new Heap(), roads = sq.traffic.map((t, k) => ({ k, lanes: t.lanes, wide: t.wide, bank: t.bank, p: places(t.path) })).filter(r => r.p.length > 2), main = roads.filter(r => r.lanes >= 2);
    const grid = new Map(), key = (x, y) => floor(x / 32) * 4096 + floor(y / 32); for (const r of main) r.p.forEach((q, i) => { const k = key(q.x, q.y); if (!grid.has(k)) grid.set(k, []); grid.get(k).push([r, i]); });
    for (const r of main) for (const q of r.p) {   // the other direction on the left: how far, and whose it is
      let best = 0, whose = null; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const [o, i] of grid.get(key(q.x - q.ty * 14 + a * 32, q.y + q.tx * 14 + b * 32)) || []) { if (o === r) continue; const e = o.p[i]; if (e.tx * q.tx + e.ty * q.ty > -.8 || abs(e.z - q.z) > 1.5) continue;
        const along = (e.x - q.x) * q.tx + (e.y - q.y) * q.ty, off = -(e.x - q.x) * q.ty + (e.y - q.y) * q.tx; if (abs(along) <= STEP * .6 && off > (r.wide + o.wide) / 2 + .3 && off < (r.wide + o.wide) / 2 + 14 && (!best || off < best)) { best = off; whose = o; } }
      q.mid = best / 2; q.mate = whose; }
    const every = new Map(); for (const r of roads) r.p.forEach(q => { const k = key(q.x, q.y); if (!every.has(k)) every.set(k, []); every.get(k).push([r, q]); });
    const clear = (r, x, y) => { for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const [o, e] of every.get(key(x + a * 32, y + b * 32)) || []) if (o !== r && hypot(e.x - x, e.y - y) < o.wide / 2 + 2.6) return false; return true; };   // no other lane or ramp runs here
    const RAIL = [.56, .58, .59];
    const lamp = (x, y, z, tx, ty, high, arms) => {   // a mast with one arm over the road on its left, or two
      heap.box(x, y, z, z + high, tx, ty, .13, .13, STEEL, .55);
      for (const s of arms) { const ax = -ty * s, ay = tx * s; heap.box(x + ax * 1.2, y + ay * 1.2, z + high - .1, z + high + .02, ax, ay, 1.25, .05, STEEL); heap.box(x + ax * 2.55, y + ay * 2.55, z + high - .16, z + high + .06, ax, ay, .42, .16, DARK);
        const hx = x + ax * 2.55, hy = y + ay * 2.55, u = z + high - .18, lit = [1, .84, .58], pool = [.085, .064, .034], none = [0, 0, 0], R = 19, r0 = 2.5, N = 10, g = z + .14;
        lights.quad([[hx - ax * .4 - tx * .16, hy - ay * .4 - ty * .16, u], [hx + ax * .4 - tx * .16, hy + ay * .4 - ty * .16, u], [hx + ax * .4 + tx * .16, hy + ay * .4 + ty * .16, u], [hx - ax * .4 + tx * .16, hy - ay * .4 + ty * .16, u]], lit);   // the lit glass, a small glow round it, and the pool of light on the road
        lights.quad([[hx - ax * .5, hy - ay * .5, u - .25], [hx + ax * .5, hy + ay * .5, u - .25], [hx + ax * .5, hy + ay * .5, u + .25], [hx - ax * .5, hy - ay * .5, u + .25]], lit); lights.quad([[hx - tx * .5, hy - ty * .5, u - .25], [hx + tx * .5, hy + ty * .5, u - .25], [hx + tx * .5, hy + ty * .5, u + .25], [hx - tx * .5, hy - ty * .5, u + .25]], lit);
        const px = x + ax * 3.6, py = y + ay * 3.6, ring = (k, r) => [px + Math.cos(k / N * 2 * PI) * r, py + Math.sin(k / N * 2 * PI) * r, g];
        for (let k = 0; k < N; k++) { lights.quad([[px, py, g], ring(k, r0), ring(k + 1, r0), [px, py, g]], pool); lights.fade([ring(k, r0), ring(k + 1, r0), ring(k + 1, R), ring(k, R)], [pool, pool, none, none]); } }
    };
    for (const r of roads) r.p.forEach((q, i) => {
      const paired = q.mate && r.k < q.mate.k, n = r.p[i + 1];
      if (r.lanes < 2) { if (i % 4 === 2) lamp(q.x + q.ty * (r.wide / 2 + 1.1), q.y - q.tx * (r.wide / 2 + 1.1), q.z, q.tx, q.ty, 9, [1]); return; }
      if (q.mate) { if (paired && i % 3 === 1) lamp(q.x - q.ty * q.mid, q.y + q.tx * q.mid, q.z + (q.z > -.5 ? .8 : 0), q.tx, q.ty, 11.5, [1, -1]); }
      else if (i % 3 === 1 && clear(r, q.x + q.ty * (r.wide / 2 + 1.4), q.y - q.tx * (r.wide / 2 + 1.4))) lamp(q.x + q.ty * (r.wide / 2 + 1.4), q.y - q.tx * (r.wide / 2 + 1.4), q.z, q.tx, q.ty, 11, [1]);
      if (n && q.z > -.5 && n.z > -.5 && (r.bank || q.z < .5 && n.z < .5)) { const o = r.wide / 2 + .95, a = [q.x + q.ty * o, q.y - q.tx * o], b = [n.x + n.ty * o, n.y - n.tx * o];   // a steel guard rail along the right edge, with a gap where a ramp leaves or joins
        if (clear(r, ...a) && clear(r, ...b) && clear(r, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) { heap.quad([[...a, q.z + .42], [...b, n.z + .42], [...b, n.z + .74], [...a, q.z + .74]], RAIL); for (const t of [0, .5]) heap.box(a[0] + (b[0] - a[0]) * t - q.ty * .08, a[1] + (b[1] - a[1]) * t + q.tx * .08, q.z, q.z + .7, q.tx, q.ty, .05, .05, DARK); } }
      if (paired && n && n.mate === q.mate && abs(n.mid - q.mid) < 1.2 && q.z > -.5 && n.z > -.5) {   // the wall between the two directions; in a cut cuts.js has built it
        const at = (e, o, z) => [e.x - e.ty * (e.mid + o), e.y + e.tx * (e.mid + o), e.z + z];
        heap.quad([at(q, -.3, 0), at(n, -.3, 0), at(n, -.1, .82), at(q, -.1, .82)], CONCRETE); heap.quad([at(n, .3, 0), at(q, .3, 0), at(q, .1, .82), at(n, .1, .82)], CONCRETE); heap.quad([at(q, -.1, .82), at(n, -.1, .82), at(n, .1, .82), at(q, .1, .82)], CONCRETE); }
    });
    this.signs?.(sq, main, heap);
    const group = new THREE.Group(); group.position.set(sq.x, 0, -sq.y); group.matrixAutoUpdate = false; group.updateMatrix();
    for (const [h, mat] of [[heap, this.material], [lights, this.glow]]) if (h.i.length) { const mesh = new THREE.Mesh(h.geometry(0, 0), mat); mesh.matrixAutoUpdate = false; if (mat === this.glow) mesh.glow = true; group.add(mesh); }
    return group;
  }
  /** Before each picture. `squares`: bridges.roads, the highways on the ground and on banks; `on`: the realistic look is switched on. */
  update(camera, on, squares, dip) {
    this.object.visible = on && !this.small && camera.position.y < HIGH; if (!this.object.visible || !squares) return; const p = camera.position, night = this.day.value < .35; let free = true;
    if (!this.material.sheet && typeof document !== 'undefined') this.material.sheet = this.sheet();
    if (this.city === undefined) { this.city = null; listed().then(v => { this.known = covered(v); const all = new Map(); for (const r of v.gantries) { const k = floor(r[0] / 20000) + '_' + floor(r[1] / 20000); if (!all.has(k)) all.set(k, { x: floor(r[0] / 20000) * 2000, y: floor(r[1] / 20000) * 2000, rows: [] }); all.get(k).rows.push(r); } this.city = [...all.values()]; }).catch(e => { this.city = []; console.warn('The city\'s sign gantries did not load', e); }); } if (!this.city) return;
    for (const c of this.city) { const d = hypot(max(c.x - p.x, 0, p.x - c.x - 2000), max(c.y + p.z, 0, -p.z - c.y - 2000)); if (!c.mesh && d < NEAR && free) { c.mesh = this.real(c.rows, dip); this.object.add(c.mesh); free = false; } if (c.mesh) c.mesh.visible = d < NEAR * 1.2; }
    for (const sq of squares) { if (!sq.traffic?.length) continue; const d = hypot(max(sq.x - p.x, 0, p.x - sq.x - (sq.wide || 2000)), max(sq.y + p.z, 0, -p.z - sq.y - (sq.wide || 2000))); let g = this.made.get(sq);
      if (!g && d < NEAR && free) { g = this.build(sq); this.made.set(sq, g); this.object.add(g); free = false; }   // one square a picture
      if (g && d > FAR) { this.object.remove(g); for (const m of g.children) m.geometry.dispose(); this.made.delete(sq); continue; }
      if (g) { g.visible = d < NEAR * 1.2; for (const m of g.children) if (m.glow) m.visible = night; } }
  }
}
