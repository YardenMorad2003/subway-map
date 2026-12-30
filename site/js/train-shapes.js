// Train cars as they look from close by: their shapes, built from a few numbers for each kind of car, and the material that paints them.
// railway.js decides which cars are close enough and where they stand.
//
// A car lies along z from its tail (0) to its nose (1), so the same matrix fits the plain car used further off. x is to the right, y up, in metres.
// Doors, windows, signs and what is behind the glass are painted by the shader from the place on the car, without extra corners. The proportions follow the
// kinds of car in use (three doors on the narrow numbered lines, four on the lettered ones). Riders, seats and advertisements inside are made up.
import * as THREE from 'three';
import { bullet } from './network.js';
import { goes } from './picture.js';

/** What a face is made of. */
const MADE = { MATT: 0, SIDE: 1, FRONT: 2, ROOF: 3, METAL: 4, LAMP: 5 }, { MATT, SIDE, FRONT, ROOF, METAL } = MADE;
const { cos, sin, PI, hypot } = Math;
// L length, W half width, H height; doors on a side, metres from one to the next, half of one; windows between two doors and at the ends, width of one; lower and upper edge of the windows
const CARS = [
  { L: 15.6, W: 1.38, H: 3.72, doors: 3, pitch: 5.0, half: .66, panes: [2, 1], pane: 1.52, y: [1.93, 2.78], style: 0, seat: [.42, .10, .11] },    // numbered lines
  { L: 18.4, W: 1.50, H: 3.76, doors: 4, pitch: 4.65, half: .66, panes: [2, 1], pane: 1.42, y: [1.93, 2.80], style: 1, seat: [.13, .24, .42] },   // lettered lines
  { L: 22.9, W: 1.50, H: 3.76, doors: 4, pitch: 5.85, half: .66, panes: [3, 1], pane: 1.36, y: [1.95, 2.78], style: 2, seat: [.72, .33, .08] },   // the long older cars
  { L: 25.9, W: 1.52, H: 3.95, doors: 2, pitch: 14.2, half: .66, panes: [7, 3], pane: 1.62, y: [1.95, 2.85], style: 3, seat: [.11, .16, .30], nose: .55 },   // LIRR, Metro-North
  { L: 15.5, W: 1.40, H: 3.70, doors: 3, pitch: 4.9, half: .66, panes: [2, 1], pane: 1.48, y: [1.93, 2.80], style: 4, seat: [.10, .22, .46], nose: .3 },    // PATH
  { L: 25.9, W: 1.52, H: 4.35, doors: 2, pitch: 21.2, half: .62, panes: [10, 1], pane: 1.66, y: [2.62, 3.34], style: 5, seat: [.10, .13, .26], nose: .35 }, // NJ Transit, two floors
  { L: 25.9, W: 1.50, H: 3.85, doors: 2, pitch: 23.4, half: .42, panes: [12, 0], pane: 1.72, y: [2.02, 2.68], style: 6, seat: [.10, .17, .28] },            // Amtrak
  { L: 25.9, W: 1.48, H: 3.90, doors: 2, pitch: 21.6, half: .38, panes: [0, 0], pane: 1.5, y: [2.1, 2.8], style: 7, seat: [.1, .1, .1], nose: 1.5 },        // electric engine
  { L: 27.4, W: 1.34, H: 3.55, doors: 4, pitch: 6.1, half: .64, panes: [2, 1], pane: 1.9, y: [1.75, 2.75], style: 8, seat: [.10, .20, .42], nose: .9 },      // light rail
  { L: 15.6, W: 1.38, H: 3.72, doors: 3, pitch: 5.0, half: .64, panes: [2, 1], pane: 1.46, y: [1.95, 2.76], style: 0, face: 1, seat: [.70, .30, .07] },   // numbered lines, the older cars with a steel front and rolled signs
  { L: 18.4, W: 1.50, H: 3.76, doors: 4, pitch: 4.65, half: .74, panes: [1, 0], pane: 2.05, y: [1.90, 2.84], style: 1, face: 2, seat: [.10, .20, .44] },   // lettered lines, the newest cars: wide doors, a dark blue front and band
];
// Which cars run where: the fleet one sees most on a line (the MTA moves cars between lines, so single trains differ).
const OLDER = new Set(['1', '3', '6', '6X', 'GS']), NEWEST = new Set(['A', 'C', 'SI']);
const LIGHT_RAIL = new Set(['NJ4', 'NJ8', 'NJ13', 'NJ15']);
/** Which of CARS a car is: car c, counted from the front, of a train on this route. */
export function kindOf(route, length, c) {
  const line = route.slice(0, 2); if (LIGHT_RAIL.has(route)) return 8;
  if (line === 'LI' || line === 'MN' || route === 'NJ6' || route === 'NJ14') return 3; if (line === 'PA') return 4; if (line === 'NJ') return c ? 5 : 7; if (line === 'AM') return c ? 6 : 7;
  return length < 17 ? OLDER.has(route) ? 9 : 0 : length < 20 ? NEWEST.has(route) ? 10 : 1 : 2;
}

/** Collects faces, and turns them into one geometry. */
class Faces {
  constructor(L) { this.L = L; this.p = []; this.n = []; this.t = []; this.s = []; this.i = []; this.tint = [0, 0, 0, 0]; }
  paint(color, made = MATT) { const v = parseInt(color.slice(1), 16); this.tint = [v >> 16, v >> 8 & 255, v & 255, made]; return this; }
  corner(p, n, slant = 0) { this.p.push(...p); this.n.push(...n); this.t.push(...this.tint); this.s.push(slant); return this.p.length / 3 - 1; }
  /** Corners in turn, seen from outside. */
  quad(a, b, c, d) { this.i.push(a, b, c, a, c, d); }
  box(x0, x1, y0, y1, z0, z1, sides = 63) {
    const C = [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]];
    [[1, 2, 6, 5, 1, 0, 0], [0, 4, 7, 3, -1, 0, 0], [3, 7, 6, 2, 0, 1, 0], [0, 1, 5, 4, 0, -1, 0], [4, 5, 6, 7, 0, 0, 1], [0, 3, 2, 1, 0, 0, -1]].forEach(([a, b, c, d, ...n], k) => { if (sides >> k & 1) this.quad(...[a, b, c, d].map(v => this.corner(C[v], n))); });
  }
  /** A wheel on its axle, or any other drum across the car. */
  drum(x0, x1, y, z, r, n = 10) {
    const out = x1 > 0 ? 1 : -1, x = out > 0 ? x1 : x0; const hub = this.corner([x, y, z], [out, 0, 0]); let was = null, ring = null;
    for (let k = 0; k <= n; k++) {
      const a = k / n * 2 * PI, c = cos(a), s = sin(a), e = this.corner([x, y + r * s, z + r * c], [out, 0, 0]), f = [this.corner([x0, y + r * s, z + r * c], [0, s, c]), this.corner([x1, y + r * s, z + r * c], [0, s, c])];
      if (k) { if (out > 0) this.i.push(hub, e, ring); else this.i.push(hub, ring, e); this.quad(was[0], f[0], f[1], was[1]); } ring = e; was = f;
    }
  }
  geometry() {
    const g = new THREE.BufferGeometry(), P = Float32Array.from(this.p); for (let k = 2; k < P.length; k += 3) P[k] /= this.L;
    g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(Int8Array.from(this.n, v => Math.round(v * 127)), 3, true));
    g.setAttribute('tint', new THREE.BufferAttribute(Uint8Array.from(this.t), 4, true)); g.setAttribute('slant', new THREE.BufferAttribute(Float32Array.from(this.s, v => v / this.L), 1));
    const I = Uint16Array.from(this.i); for (let k = 0; k < I.length; k += 3) { const v = I[k + 1]; I[k + 1] = I[k + 2]; I[k + 2] = v; }   // the matrix of a car mirrors it, so its corners run the other way round
    g.setIndex(new THREE.BufferAttribute(I, 1)); return g;
  }
}

/** The outline of a car seen from the front, right half, from the floor up to the middle of the roof. */
function outline({ W, H, style }) {
  if (style === 6) return [[.92 * W, .92], [W, 1.35], [W, 2.75], [.95 * W, 3.12], [.80 * W, 3.48], [.52 * W, 3.74], [.24 * W, 3.83], [0, H]];
  const y = H - .62; return [[.965 * W, .95], [W, 1.08], [W, y - .02], [.985 * W, y + .08], [.90 * W, y + .32], [.70 * W, y + .50], [.40 * W, y + .59], [0, H]];
}
const unit = (x, y) => { const l = hypot(x, y) || 1; return [x / l, y / l]; };

export function carShape(kind, fine) {
  const car = CARS[kind], { L, W, H, style, nose = 0 } = car, f = new Faces(L), half = outline(car), n = half.length;
  const ring = [...half, ...half.slice(0, -1).reverse().map(([x, y]) => [-x, y])], m = ring.length;   // from the right sill over the roof to the left one
  const normal = ring.map((p, k) => { const a = ring[Math.max(0, k - 1)], b = ring[Math.min(m - 1, k + 1)]; return unit(b[1] - a[1], a[0] - b[0]); });
  const back = y => nose * Math.max(0, Math.min(1, (y - (style === 7 ? 1.9 : 1.75)) / (H - 1.9))) ** (style === 7 ? 1.1 : 1.3);   // how far a cab leans back at this height
  const rows = fine ? [[0, .965], [.10, 1], [L - .10, 1], [L, .965]] : [[0, 1], [L, 1]], at = [];
  rows.forEach(([z, wide], r) => {
    const end = z < 1 ? 1 : -1;
    for (let k = 0; k + 1 < m; k++) {
      const roof = Math.min(ring[k][1], ring[k + 1][1]) > H - .66, flat = !roof || k === n; f.paint(roof ? '#8d9194' : '#9da1a3', roof ? ROOF : SIDE); const one = [];
      for (const q of [k, k + 1]) { const [x, y] = ring[q], [nx, ny] = roof ? normal[q] : unit(ring[k + 1][1] - ring[k][1], ring[k][0] - ring[k + 1][0]); one.push(f.corner([x * wide, y, z], [nx, ny, 0], back(y) * end)); }
      (at[r] ||= []).push(one);
    }
  });
  for (let r = 0; r + 1 < rows.length; r++) for (let k = 0; k + 1 < m; k++) f.quad(at[r][k][0], at[r][k][1], at[r + 1][k][1], at[r + 1][k][0]);
  // the two ends, in strips from the floor up
  for (const [z, end] of [[0, -1], [L, 1]]) { const wide = fine ? .965 : 1; f.paint('#8f9396', FRONT); let was = null;
    for (const [x, y] of half) { const lean = nose ? unit(1, y > 1.75 ? nose / (H - 1.9) : 0) : [1, 0], one = [-x, x].map(v => f.corner([v * wide, y, z], [0, lean[1], lean[0] * end], -back(y) * end)); if (was) { const v = [was[0], was[1], one[1], one[0]]; f.quad(...(end > 0 ? v : v.reverse())); } was = one; } }
  // underneath
  const DARK = '#232425', truck = L * (style === 0 || style === 4 ? .325 : .345); f.paint('#1b1c1d'); f.box(-W * .95, W * .95, .84, .96, .1, L - .1, fine ? 11 : 8);
  for (const s of [-1, 1]) {
    const z = L / 2 + s * truck;
    if (!fine) { f.paint(DARK); f.box(-1.05, 1.05, .12, .88, z - 1.4, z + 1.4, 59 - 8); continue; }
    for (const a of [-1, 1]) for (const x of [-1, 1]) { f.paint('#4b4744', METAL); f.drum(x > 0 ? .66 : -.80, x > 0 ? .80 : -.66, .42, z + a * 1.03, .42, 12); f.paint('#35332f'); f.box(x > 0 ? .94 : -1.10, x > 0 ? 1.10 : -.94, .30, .60, z + a * 1.03 - .17, z + a * 1.03 + .17); }
    f.paint('#2c2b2a'); for (const x of [-1, 1]) { f.box(x > 0 ? .86 : -1.0, x > 0 ? 1.0 : -.86, .42, .66, z - 1.35, z + 1.35); f.box(x > 0 ? .84 : -1.06, x > 0 ? 1.06 : -.84, .60, .86, z - .32, z + .32); }
    f.box(-.86, .86, .48, .82, z - .3, z + .3, 60); f.paint('#5b2f1c'); if (style < 5) for (const x of [-1, 1]) f.box(x > 0 ? 1.06 : -1.36, x > 0 ? 1.36 : -1.06, .27, .33, z - .16, z + .16);   // shoes that touch the third rail
  }
  if (!fine) { f.box(-W * .8, W * .8, .38, .88, L * .36, L * .64, 51); return Object.assign(f.geometry(), { car, faces: f.i.length / 3 }); }
  let z = L / 2 - truck + 1.75; const to = L / 2 + truck - 1.75; for (let k = 0; z < to - .5; k++) { const long = [1.5, .8, 2.1, 1.1][(k * 7 + kind) % 4], deep = [.36, .50, .42, .56][(k * 5 + kind) % 4], side = k % 3 - 1; f.paint(['#2b2d2f', '#3b3d3e', '#242628', '#4a4b49'][(k * 3 + kind) % 4], k % 4 === 3 ? METAL : MATT); f.box(side > 0 ? -.2 : -W * .9, side < 0 ? .2 : W * .9, deep, .85, z, Math.min(to, z + long)); z += long + .22; }
  for (const [e, s] of [[0, -1], [L, 1]]) {   // couplers, the bumper that keeps cars from climbing on each other, and steps
    f.paint('#2a2a2a', METAL); f.box(-.13, .13, .50, .74, s < 0 ? -.26 : L - .5, s < 0 ? .5 : L + .26); f.paint(style === 7 ? '#2f3234' : '#6b6f72', METAL); f.box(-W * .62, W * .62, .93, 1.07, s < 0 ? -.09 : L - .05, s < 0 ? .05 : L + .09);
    if (style < 5) for (const x of [-1, 1]) { f.paint('#8e9396', METAL); f.box(x * (W - .13) - .018, x * (W - .13) + .018, 1.3, 2.5, s < 0 ? -.055 : L + .015, s < 0 ? -.015 : L + .055); }
  }
  // on the roof
  const top = H - .06; f.paint('#777c80', ROOF);
  if (style === 7) { f.paint('#3a3d40'); f.box(-.75, .75, top - .1, top + .16, L * .30, L * .48); f.box(-.75, .75, top - .1, top + .16, L * .54, L * .74); f.paint('#2a2c2e', METAL); for (const x of [-.62, .62]) { f.box(x - .03, x + .03, top, top + .34, L * .20, L * .20 + 1.9); } f.box(-.9, .9, top + .98, top + 1.04, L * .20 + .2, L * .20 + .28); f.box(-.9, .9, top + .98, top + 1.04, L * .20 + .5, L * .20 + .58);
    arm(f, [0, top + .32, L * .20 + 1.7], [0, top + .68, L * .20 + .1]); arm(f, [0, top + .68, L * .20 + .1], [0, top + 1.0, L * .20 + .4]); }
  else if (style === 8) { f.box(-.9, .9, top - .1, top + .22, L * .16, L * .36); f.box(-.9, .9, top - .1, top + .22, L * .60, L * .82); }
  else for (const s of [-1, 1]) { const c = L / 2 + s * L * .27; f.paint('#83888b', ROOF); f.box(-.82, .82, top - .14, top + .09, c - 1.6, c + 1.6, 55); f.paint('#3d4145'); for (const e of [-.8, .8]) f.box(-.5, .5, top + .09, top + .11, c + e - .5, c + e + .5, 4); }
  if (style < 3) { f.paint('#6f7478', ROOF); for (const c of [.5, .12, .88]) f.box(-.22, .22, top - .05, top + .08, L * c - .35, L * c + .35, 55); }
  return Object.assign(f.geometry(), { car, faces: f.i.length / 3 });
}
/** A thin bar between two places above the middle of the car. */
function arm(f, [, y0, z0], [, y1, z1]) { const n = unit(z1 - z0, y0 - y1), q = v => v.map(p => f.corner(p, [0, Math.abs(n[0]), 0])); const a = q([[-.05, y0, z0], [.05, y0, z0], [.05, y1, z1], [-.05, y1, z1]]); f.quad(...a); f.quad(...a.slice().reverse()); }

/** The round letters of the lines, and names of last stops in the light of a sign: one picture, filled as names come into view. */
export class Signs {
  constructor(routes) {
    const c = this.canvas = typeof document === 'undefined' ? null : Object.assign(document.createElement('canvas'), { width: 1024, height: 1024 }); this.at = new Map(); this.used = []; this.clock = 0; if (!c) return;
    const g = this.pen = c.getContext('2d', { willReadFrequently: false }); g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 1024); g.textAlign = 'center'; g.textBaseline = 'middle'; this.bullets = new Map(); let k = 0;
    for (const [id, r] of Object.entries(routes)) {
      const b = bullet(id); if (b.letter.length > 1 && b.letter !== 'SIR' || k > 29) continue; const x = k % 10 * 102 + 51, y = Math.floor(k / 10) * 96 + 48; this.bullets.set(id, ++k);
      g.fillStyle = r.color; g.beginPath(); if (b.diamond) { g.moveTo(x, y - 46); g.lineTo(x + 46, y); g.lineTo(x, y + 46); g.lineTo(x - 46, y); } else g.arc(x, y, 44, 0, 7); g.fill();
      g.fillStyle = r.text || '#fff'; g.font = `bold ${b.letter.length > 1 ? 36 : 66}px "Helvetica Neue", Helvetica, Arial, sans-serif`; g.fillText(b.letter, x, y + 4);
    }
    this.texture = new THREE.CanvasTexture(c); this.texture.colorSpace = THREE.SRGBColorSpace; this.texture.anisotropy = 4; this.texture.generateMipmaps = true; this.texture.minFilter = THREE.LinearMipmapLinearFilter; this.texture.flipY = false;
  }
  bullet(route) { return this.bullets?.get(route) || 0; }
  /** The place of a name in the picture, 1 to 92, or 0 if there is none. The one not seen for longest makes room. */
  name(text) {
    if (!this.pen || !text) return 0; let k = this.at.get(text); if (k) { this.used[k] = this.clock; return k; }
    if (this.at.size < 92) k = this.at.size + 1; else { let old = Infinity, name; for (const [t, q] of this.at) if (this.used[q] < old) { old = this.used[q]; name = t; } if (old === this.clock) return 0; k = this.at.get(name); this.at.delete(name); }
    this.at.set(text, k); this.used[k] = this.clock; const x = (k - 1) % 4 * 256, y = 288 + Math.floor((k - 1) / 4) * 32, g = this.pen; g.fillStyle = '#000'; g.fillRect(x, y, 256, 32); g.fillStyle = '#ffa21f'; g.font = '600 23px "Helvetica Neue", Helvetica, Arial, sans-serif'; g.fillText(text, x + 128, y + 17, 236); this.texture.needsUpdate = true; return k;
  }
}

const PAINT = `
  uniform float uDay, uL, uW, uH, uDoors, uPitch, uHalf, uPane, uStyle, uFace; uniform vec2 uPanes, uY; uniform vec3 uSeat, uHaze; uniform float uReach; uniform sampler2D uSigns;
  varying vec4 vTint, vOwn; varying vec3 vP, vRay, vN0; varying float vD;
  float chance(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
  float soft(float d, float a) { return 1. - smoothstep(-a, a, d); }   // 1 inside
  float round_(vec2 q, vec2 h, float r) { q = abs(q) - h + r; return length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r; }
  vec3 reflected(vec3 r, float rough); vec3 sky(vec3 r) { return reflected(r, 0.); }
  /** Where along the car: x the distance from the nearest door's middle, y from the middle of the nearest window, z the edge of the row of windows. */
  vec3 along(float z) {
    float m = z - uL * .5, k = clamp(floor(m / uPitch + uDoors * .5), 0., uDoors - 1.), l = m - (k - (uDoors - 1.) * .5) * uPitch, a = abs(l); bool end = (k < .5 && l < 0.) || (k > uDoors - 1.5 && l > 0.);
    float n = end ? uPanes.y : uPanes.x, u = end ? a - uHalf - (uL * .5 - (uDoors - 1.) * .5 * uPitch - uHalf) * .5 + (uStyle < 5. ? .12 : 0.) : uPitch * .5 - a, w = n * uPane * .5, t = u + w;
    return vec3(l, mod(t, uPane) - uPane * .5, abs(u) - w); }
  float pane(vec3 s, float y, vec2 rows, float a) { return s.z > 0. ? 0. : soft(round_(vec2(s.y, y - (rows.x + rows.y) * .5), vec2(uPane * .5 - .045, (rows.y - rows.x) * .5), .09), a); }
  /** A rider between here and there: colour, and how much of the view they fill. */
  vec4 rider(vec2 p, float cell, float seat, float seed, float often, float a) {
    float k = floor(p.x / cell), h = chance(vec2(k, seed)), g = chance(vec2(k + 7., seed)); if (h > often) return vec4(0.); float x = p.x - (k + .5 + (g - .5) * .2) * cell, y = p.y - seat - (g - .5) * .10;
    float head = length(vec2(x, (y - .75) * .86)) - .105, body = round_(vec2(x, y - .29), vec2(.215, .32), .13), all = min(head, body); if (cell > .7) { all = min(all, round_(vec2(abs(x) - .10, y + .45), vec2(.085, .62), .04)); } vec3 skin = mix(vec3(.62, .40, .28), vec3(.16, .085, .05), g * g), hair = mix(vec3(.02, .016, .014), vec3(.20, .12, .06), step(.7, fract(h * 37.)));
    float pick = fract(g * 53.), cap = step(fract(h * 29.), .34); vec3 coat = pick < .34 ? vec3(.022, .024, .03) : pick < .52 ? vec3(.03, .045, .09) : pick < .66 ? vec3(.10, .10, .11) : pick < .76 ? vec3(.11, .10, .055) : pick < .85 ? vec3(.30, .20, .10) : pick < .92 ? vec3(.22, .03, .04) : .10 + .32 * (.5 + .5 * cos(6.283 * (fract(h * 91.) + vec3(0., .33, .67)))); coat *= .6 + .6 * fract(h * 17.);   // winter coats: mostly dark, some camel, wine red or a bright one
    hair = mix(hair, mix(vec3(.03, .03, .035), coat.gbr * .8 + .02, step(.5, fract(h * 61.))), cap); vec3 c = head < body ? mix(skin * (1. - .3 * smoothstep(-.02, .1, x)), hair, smoothstep(.76, .80, y + abs(x) * .3 + cap * .035)) : coat * (1. - .35 * smoothstep(-.06, .2, x)) * (1. + .5 * smoothstep(.5, .62, y) * step(.8, fract(g * 23.)));
    return vec4(c, soft(all, a)); }
  vec3 rolled(vec3 c) { return uFace > .5 && uFace < 1.5 ? vec3(dot(c, vec3(.42))) : c; }   // older cars have white letters on a rolled sign, not lamps
  /** Looking through a window: seats, poles, riders, lights and the windows across. */
  vec3 inside(vec3 p, vec3 d, float fine, float seed, float floor_, float top, float often) {
    d = normalize(d); float s = p.x > 0. ? 1. : -1., W = uW - .11, x = max(-s * d.x, .02), seat = floor_ + .46, tx = (W + abs(p.x)) / x, ty = d.y < 0. ? (floor_ - p.y) / d.y : (top - p.y) / max(d.y, 1e-4), t = min(tx, ty), a = max(fine, .008) * (1. + .3 * t); vec3 q = p + d * t, c; vec3 at = along(q.z);
    bool open = abs(at.x) < uHalf + .16;
    if (ty < tx) c = d.y > 0. ? mix(vec3(.62, .64, .63), vec3(1.75, 1.72, 1.6), soft(abs(abs(q.x) - .62) - .11, a)) : vec3(.12, .115, .11) * (.85 + .3 * chance(floor(q.xz * 30.)));
    else { c = q.y > uY.y + .06 && !open ? .16 + .6 * pow(.5 + .5 * cos(6.283 * (chance(vec2(floor(q.z / .84), seed)) + vec3(0., .33, .67))), vec3(1.6)) * step(.05, fract(q.z / .84)) : vec3(.60, .61, .60); float g = open ? soft(round_(vec2(abs(at.x) - uHalf * .5, q.y - 2.32), vec2(.2, .46), .07), a) : pane(at, q.y, uY + floor_ - 1.15, a); c = mix(c, uHaze * mix(.10, .85, uDay), g); }
    float tf = (W - .46 + abs(p.x)) / x; vec3 v = p + d * tf; if (tf < t && v.y < seat && !(abs(along(v.z).x) < uHalf + .16)) { t = tf; c = uSeat * (.55 + .45 * smoothstep(floor_, seat, v.y)) * (.75 + .25 * step(.06, fract(v.z / .46))); }   // front of the bench across
    float tt = d.y < 0. ? (seat - p.y) / d.y : 1e4; v = p + d * tt; if (tt < t && abs(v.x) > W - .46 && !(abs(along(v.z).x) < uHalf + .16)) { t = tt; c = uSeat * (.95 + .35 * step(.07, fract(v.z / .46))); }   // its seat, or the one below this window
    for (int k = 0; k < 3; k++) { float tp = (k == 0 ? W - .26 + abs(p.x) : k == 1 ? abs(p.x) + .16 : .24) / x; if (tp > t) continue; v = p + d * tp; bool gap = abs(along(v.z).x) < uHalf + .3; if (k != 1 && gap) continue; if (k == 1) { float bar = soft(abs(mod(v.z, 2.3) - 1.15) - .018, a); c = mix(c, vec3(.75), bar * .8); }
      vec4 r = rider(vec2(v.z, v.y), k == 1 ? .82 : .48, k == 1 ? seat + .42 : seat, seed + float(k) * 3., k == 1 ? often * .55 : often, a); c = mix(c, r.rgb * (k == 2 ? .6 : 1.), r.a); }
    return c; }
  /** Text from the picture of signs. at: 0 to 1 from the left and from the top. */
  vec3 written(vec2 at, float name) { float k = name - 1.; return texture2D(uSigns, vec2((mod(k, 4.) + clamp(at.x, .004, .996)) / 4., (288. + (floor(k / 4.) + clamp(at.y, .03, .97)) * 32.) / 1024.)).rgb; }
  vec4 letter(vec2 at, float k, float a) { k -= 1.; vec2 mid = vec2(mod(k, 10.) * 102. + 51., floor(k / 10.) * 96. + 48.); vec3 c = texture2D(uSigns, (mid + clamp(at, -1., 1.) * vec2(44., -44.)) / 1024.).rgb; return vec4(c, soft(length(at) - .97, a)); }`;

/** The material of one kind of car. All kinds share one program. */
export function trainMaterial(kind, signs, shared, reach) {
  const c = CARS[kind], u = v => ({ value: v }), uniforms = { uDay: shared.uDay, uHaze: shared.uHaze, uSigns: u(signs.texture), uReach: u(reach), uL: u(c.L), uW: u(c.W), uH: u(c.H), uDoors: u(c.doors), uPitch: u(c.pitch), uHalf: u(c.half), uPane: u(c.pane), uStyle: u(c.style), uFace: u(c.face ?? (c.style === 2 ? 1 : 0)), uPanes: u(new THREE.Vector2(...c.panes)), uY: u(new THREE.Vector2(...c.y)), uSeat: u(new THREE.Vector3(...c.seat)) };
  const m = goes(new THREE.MeshLambertMaterial()); m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 tint, own; attribute float slant; uniform float uL; varying vec4 vTint, vOwn; varying vec3 vP, vRay, vN0; varying float vD;')
      .replace('#include <begin_vertex>', `vec3 transformed = position; bool cab = position.z > .5 ? mod(own.x + .1, 2.) > 1. : own.x > 1.5; if (cab) transformed.z += slant;
        vP = vec3(transformed.xy, transformed.z * uL); vTint = vec4(tint.rgb, tint.a * 255.); vOwn = own; vN0 = normal; mat4 M = instanceMatrix; vec3 e = cameraPosition - M[3].xyz; e = vec3(dot(e, M[0].xyz) / dot(M[0], M[0]), 0., dot(e, M[2].xyz) / dot(M[2], M[2])); e.y = (cameraPosition.y - M[3].y - e.z * M[2].y) / M[1].y; vRay = vP - vec3(e.xy, e.z * uL); vD = length(vRay);`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\n${PAINT}`).replace('#include <color_fragment>', `
        int made = int(vTint.a + .5); vec3 p = vP, base = pow(vTint.rgb, vec3(2.2)), glow = vec3(0.), line = vColor.rgb, ray = normalize(vRay); float shine = 0., bump = 0., glass = 0., night = 1. - uDay, ends = floor(vOwn.x + .5), code = floor(vOwn.w + .5), seed = mod(code, 256.), slid = mod(floor(code / 256.), 16.) / 15. * step(0., code < 4095.5 ? p.x : -p.x) * uHalf * .94;   // slid: how far each leaf of the doors on the platform's side has moved
        vec3 fw = fwidth(p); float fine = max(length(fw.yz), .001), wide = max(length(fw.xy), .001), far = smoothstep(.46, .96, vD / uReach), flute = 0.;
        const vec3 STEEL = vec3(.40, .412, .42); vec3 steel = STEEL * (.95 + .08 * chance(vec2(floor(p.z / 1.45), seed)));
        if (made == 1) {
          vec3 at = along(p.z); float y = p.y, a = fine * .6, door = soft(abs(at.x) - uHalf, a) * step(y, 3.02) * step(1.08, y), belt = 1.80; base = steel; shine = .52;
          bool engine = uStyle > 6.5 && uStyle < 7.5, two = uStyle > 4.5 && uStyle < 5.5;
          float ribs = uStyle < 1.5 ? step(1.10, y) * step(y, 1.68) : uStyle < 2.5 ? step(1.10, y) * step(y, 1.72) + step(2.92, y) : uStyle > 5.5 && uStyle < 6.5 ? step(1.1, y) * step(y, 1.85) + step(2.8, y) : uStyle > 7.5 ? 0. : step(1.10, y) * step(y, 1.62); flute = ribs * (1. - door) * (1. - smoothstep(.02, .05, fw.y));
          ribs *= step(uFace, 1.5); flute *= step(uFace, 1.5); float ph = y * 6.2832 / .082; bump = cos(ph) * .42 * flute; base *= 1. - flute * (.10 + .14 * sin(ph)); base = mix(base, base * .90, ribs * (1. - door) * (1. - flute));
          if (uStyle > 7.5) base = mix(vec3(.72), line, step(y, 1.6)); if (engine) base = mix(vec3(.60, .61, .62), line * .8 + .02, smoothstep(1.55, 1.57, y) * step(y, 2.05));
          float stripe = soft(abs(y - belt) - (uStyle > 2.5 ? .085 : .05), a) * (1. - door) * step(uFace, 1.5); if (!engine) base = mix(base, line, stripe); shine *= 1. - stripe * .6;
          if (uFace > 1.5) { float band = soft(abs(y - (uY.x + uY.y) * .5) - ((uY.y - uY.x) * .5 + .14), a) * (1. - door); base = mix(base, vec3(.012, .03, .11), band); base = mix(base, vec3(.80, .56, .06), soft(abs(y - (uY.x - .19)) - .016, a) * (1. - door)); }
          if (!engine) {
            // doors: two leaves in a dark frame, each with a window
            float leaf = abs(at.x) - slid, hole = slid > 0. ? soft(abs(at.x) - slid, a) * door : 0., seam = soft(leaf - .012, a), frame = soft(abs(leaf - uHalf) - .02, a) * step(1.08, y) * step(y, 3.04) + soft(abs(y - 3.03) - .018, a) * step(leaf, uHalf); base = mix(base, steel * 1.06, door * .8);
            float gd = door * soft(round_(vec2(leaf - uHalf * .5, y - (two ? 2.45 : 2.32)), vec2(uHalf * .5 - .115, .47), .08), a); base *= 1. - .82 * clamp(seam * door + frame, 0., 1.); base *= 1. - .30 * door * smoothstep(2.86, 3.02, y);
            float gw = pane(at, y, uY, a) * (1. - door), rim = pane(at, y, uY + vec2(-.035, .035), a) * (1. - door); if (two) { gw = max(gw, pane(at, y, vec2(1.32, 1.98), a) * (1. - door) * step(at.z, 0.)); rim = gw; }
            base = mix(base, vec3(.018), max(rim, door * soft(round_(vec2(leaf - uHalf * .5, y - (two ? 2.45 : 2.32)), vec2(uHalf * .5 - .085, .50), .1), a))); glass = max(max(gw, gd) * (1. - hole), hole);
            if (gw > .1 && uStyle < 2.5) glass *= 1. - .8 * soft(abs(y - (uY.y - .23)) - .012, a);   // the part of a window that opens
            if (glass > .01) { float f0 = two && y > 2.1 ? 2.30 : two ? .72 : 1.15; vec3 c = fine < .09 ? inside(p, vRay, fine, seed, f0, two ? f0 + 1.75 : uH - .42, .42) : mix(vec3(.42, .41, .38), uSeat, .3); c *= mix(vec3(.74, .70, .60), vec3(.40), uDay); float e = 1. - abs(dot(ray, vN0)); float back = (.07 + .62 * e * e * e) * (1. - hole); c *= 1. + .5 * hole; vec3 m = sky(reflect(ray, vN0) * vec3(1.)); glow = mix(c, m, back) * glass; base *= 1. - glass; shine *= 1. - glass; }
            float up = uY.y + .165; vec2 q = vec2(p.z - uL * .5, y - up); q.x = abs(q.x) - (uDoors > 3.5 ? uPitch : uPitch * .5); float side = p.x > 0. ? 1. : -1., plate = soft(round_(q, vec2(.70, .105), .02), a);   // where the train is going
            if (uStyle < 4.5 && plate > 0.) { base = mix(base, vec3(.008), plate); shine *= 1. - plate; if (vOwn.z > .5 && fine < .06) { vec2 w = vec2((q.x * (p.z > uL * .5 ? 1. : -1.) * side + .66) / 1.32, .5 - q.y / .18); if (w.x > 0. && w.x < 1. && w.y > 0. && w.y < 1.) glow += rolled(written(w, floor(vOwn.z + .5))) * plate * 1.1; } }
            if (uStyle < 2.5 && vOwn.y > .5 && fine < .08) { float r = q.x * (p.z > uL * .5 ? 1. : -1.) * side + .86; base = mix(base, vec3(.008), soft(round_(vec2(r, q.y), vec2(.15, .105), .02), a)); vec4 b = letter(vec2(r, q.y) / .092, floor(vOwn.y + .5), a * 14.); base = mix(base, b.rgb * .5, b.a); glow += b.rgb * b.a * mix(.8, .3, uDay); }   // the line's letter beside it
            glow += vec3(1., .5, .12) * soft(round_(vec2(at.x, y - 3.10), vec2(.05, .022), .01), a) * .25 * (uStyle < 2.5 ? 1. : 0.);
          } else {   // an engine: a door and a window for the driver, and grilles
            float frame = soft(abs(abs(at.x) - uHalf) - .015, a) * step(y, 3.02); base *= 1. - .6 * frame; float g = soft(round_(vec2(at.x, y - 2.5), vec2(.24, .32), .06), a); glass = g; glow = sky(reflect(ray, vN0)) * .5 * g; base *= 1. - g;
            float m = abs(p.z - uL * .5), grille = step(m, uL * .30) * step(2.25, y) * step(y, 2.95) * step(.12, fract(p.z / 1.9)); base = mix(base, vec3(.10) * (1. + .8 * sin(y * 90.) * (1. - smoothstep(.02, .05, fw.y))), grille);
          }
          base *= mix(.72, 1., smoothstep(.95, 1.25, y)) * (.94 + .06 * smoothstep(.0, .5, chance(vec2(floor(p.z * 9.), seed + 3.))));   // dust from the track
        } else if (made == 2) {
          bool nose = p.z > uL * .5, cab = nose ? mod(ends + .1, 2.) > 1. : ends > 1.5; float x = p.x, y = p.y, a = wide * .6, s = nose ? -1. : 1.; base = steel; shine = .25;
          if (!cab) { base = mix(vec3(.10), vec3(.34), soft(uW - .20 - abs(x), a)); float g = soft(round_(vec2(x, y - 2.35), vec2(.26, .42), .05), a); base *= 1. - .5 * soft(abs(abs(x) - .40) - .015, a); glow = vec3(.62, .60, .54) * g * mix(1., .35, uDay); shine = 0.; }
          else if (uStyle > 6.5 && uStyle < 7.5) { base = mix(vec3(.60, .61, .62), line * .8 + .02, smoothstep(1.55, 1.57, y) * step(y, 2.05)); float g = soft(round_(vec2(x, y - 2.78), vec2(1.12, .40), .12), a) * (1. - soft(abs(x) - .025, a)); base = mix(base, vec3(.02), soft(round_(vec2(x, y - 2.78), vec2(1.2, .48), .14), a)); glass = g; }
          else {
            bool new_ = uFace < .5 || uFace > 1.5; float low = new_ ? 1.90 : 1.93; base = mix(base, line, soft(-(y - (uStyle > 2.5 ? 1.2 : 1.60)), a) * soft(y - (uStyle > 2.5 ? 1.82 : 1.84), a) * (1. - soft(abs(x) - .37, a) * step(uStyle, 2.5)));
            if (uFace > 1.5) { base = vec3(.012, .03, .11); base = mix(base, vec3(.80, .56, .06), max(soft(abs(abs(x) - (uW - .15)) - .018, a) * step(1.12, y), soft(abs(y - 1.80) - .018, a))); }
            float mask = new_ ? soft(round_(vec2(x, y - (low + uH - .42) * .5), vec2(uW - .10, (uH - .42 - low) * .5), .16), a) : soft(round_(vec2(abs(x) - .87, y - 2.36), vec2(.44, .46), .1), a) + soft(round_(vec2(x, y - 3.03), vec2(uW - .3, .15), .03), a); mask = min(mask, 1.); base = mix(base, vec3(.012, .013, .015), mask); shine = mix(shine, .5, mask);
            float seam = soft(abs(abs(x) - .37) - .012, a) * step(1.1, y) * step(y, 2.86); base *= 1. - .75 * seam * (1. - mask * .4); base += .05 * seam * mask;
            glass = soft(round_(vec2(abs(x) - (.44 + uW - .22) * .5, y - 2.36), vec2((uW - .66) * .5, .39), .07), a) + soft(round_(vec2(x, y - 2.36), vec2(.25, .38), .06), a); if (!new_) base = mix(base, vec3(.02), soft(round_(vec2(x, y - 2.36), vec2(.29, .42), .08), a));
            if (vOwn.y > .5) { vec2 q = vec2(x * s + .86 * uW / 1.5, y - 3.05) / .20; vec4 b = letter(q, floor(vOwn.y + .5), wide * 4.); base = mix(base, b.rgb * .55, b.a); glow += b.rgb * b.a * mix(.95, .42, uDay); shine *= 1. - b.a; }
            if (vOwn.z > .5) { vec2 w = vec2((x * s + .52) / 1.44, .5 - (y - 3.05) / .20); if (w.x > 0. && w.x < 1. && w.y > 0. && w.y < 1.) glow += rolled(written(w, floor(vOwn.z + .5))) * 1.1; }
          }
          if (cab) { if (glass > .01) { float e = 1. - abs(dot(ray, vN0)); glow += (mix(vec3(.030, .032, .036), sky(reflect(ray, normalize(vN0))), .16 + .5 * e * e * e) + vec3(.05, .042, .03) * night) * glass; base *= 1. - glass; shine *= 1. - glass; }
            float hy = uStyle > 6.5 && uStyle < 7.5 ? 1.32 : 1.40; vec2 l = vec2(abs(x) - (uW - .30), y - hy); float bulb = length(l) - .095, bulb2 = length(l + vec2(.25, 0.)) - .095, bezel = min(bulb, bulb2) - .035; base = mix(base, vec3(.03), soft(bezel, a)); vec3 lamp = nose ? vec3(1.5, 1.42, 1.18) : vec3(1.25, .05, .03);
            glow += lamp * (soft(bulb, a) + soft(bulb2, a) * (nose ? 1. : .0)); if (!nose) base = mix(base, vec3(.5), soft(bulb2, a)); if (nose) base = mix(base, vec3(.25, .01, .01), soft(length(l + vec2(.47, 0.)) - .05, a)); }
        } else if (made == 3) {
          float r = p.x * 6.2832 / .16, keep = 1. - smoothstep(.03, .09, fw.x + fw.z * .2); base = steel * .50 * vec3(1., .97, .93); base *= 1. - .16 * keep * (1. + sin(r)); base *= .86 + .14 * smoothstep(.0, 1., chance(vec2(floor(p.z * 2.), floor(p.x * 3.) + seed))) * keep + .0; base = mix(base, line, .06); shine = .10;
        } else if (made == 4) shine = .25;
        // Further off a car turns into the plain one in the colour of its line.
        if (far > 0. && made < 4) { vec3 o = made == 2 ? base : made == 3 ? line : mix(mix(line, vec3(.78), .16), vec3(.045, .055, .07), .36 * step(1.7, p.y)); base = mix(base, o, far); if (made != 2) glow *= 1. - far * uDay; shine *= 1. - far; }
        if (night > 0. && made == 3) glow += line * .03 * night;
        diffuseColor.rgb = base * mix(vec3(.30, .33, .40), vec3(1.), uDay);`)
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nvec3 plain = normal; normal = normalize(normal + mat3(viewMatrix) * vec3(0., bump, 0.));')
      .replace('#include <opaque_fragment>', `
        if (shine > 0.) { vec3 v = normalize((vec4(-vViewPosition, 0.) * viewMatrix).xyz), n = normalize((vec4(normal, 0.) * viewMatrix).xyz), r = reflect(v, n); float e = pow(1. - max(dot(-v, n), 0.), 4.); outgoingLight = mix(outgoingLight, sky(r), clamp(shine * (.62 + .9 * e), 0., 1.) * (made == 1 ? .8 : .5));
          #if NUM_DIR_LIGHTS > 0
            outgoingLight += shine * uDay * vec3(1., .94, .84) * .8 * pow(max(dot(reflect(-directionalLights[0].direction, normal), normalize(vViewPosition)), 0.), 24.) * clamp(dot(reflectedLight.directDiffuse, vec3(1.)) / max(dot(diffuseColor.rgb, vec3(.6)), .004), 0., 1.);
          #endif
        }
        outgoingLight += glow;\n#include <opaque_fragment>`);
  }; return m;
}
export { CARS };
