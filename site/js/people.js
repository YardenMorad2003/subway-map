// Census figures: the ground, and the buildings on it, coloured by neighborhood, or by census tract close up. Data: tools/census/.
import * as THREE from 'three';
import earcut from '../vendor/earcut.js';
import { tag, rough } from './homes.js';
import { once } from './bytes.js';
import { floored, ribbon, ribbonMaterial, shared } from './railway.js';

const RAMP = { day: ['#f7e8c0', '#e59a3c', '#8a2f0c'], night: ['#33261a', '#c26a1c', '#ffe3ad'] }, SPLIT = { day: ['#2f6f9f', '#f1ece0', '#c2561a'], night: ['#5fb0e6', '#2b2c30', '#ff9a4d'] };
// Two candidates: purple and orange, which belong to no party. The first of the pair, the one with fewer votes in the whole city, is purple.
const PAIR = { day: ['#5b3a94', '#f1ece0', '#d2700f'], night: ['#b79be8', '#2b2c30', '#ffab57'] };
const CLOSE = 7000, SIZE = 2048;

export const points = (ring, out = []) => { let x = 0, y = 0; for (let i = 0; i < ring.length; i += 2) out.push(x += ring[i], y += ring[i + 1]); return out; };
export const inside = (rings, x, y) => { let hit = false; for (const r of rings) for (let i = 0, j = r.length - 2; i < r.length; j = i, i += 2) if (r[i + 1] > y !== r[j + 1] > y && x < (r[j] - r[i]) * (y - r[i + 1]) / (r[j + 1] - r[i + 1]) + r[i]) hit = !hit; return hit; };

/** How a figure reads. A value of money ending in 1 means "or more". */
export function say(m, v, short) {
  if (v === null || v === undefined) return 'No figure';
  if (m.unit === 'pct') return (v > 0 && v < 1 ? '<1' : Math.round(v)) + '%';
  if (m.unit === 'lead') { const n = Math.round(v); return n ? `${m.pair[n > 0 ? 1 : 0]} +${Math.abs(n)}` : 'Even'; }
  if (m.unit === 'change') { const n = Math.round(v); return (n > 0 ? '+' : n < 0 ? '−' : '') + Math.abs(n) + '%'; }
  if (m.unit === 'price') return short ? tag(v) : rough(v);
  if (m.unit === 'usd') { const more = v % 10 === 1 ? '+' : ''; return '$' + (short && v >= 10000 ? Math.round(v / 1000) + 'k' : (v - (more ? 1 : 0)).toLocaleString('en-US')) + more; }
  if (m.unit === 'num') return short ? (v >= 1000 ? Math.round(v / 1000) + 'k' : String(v)) : (Math.round(v / 100) * 100).toLocaleString('en-US');
  return m.unit === 'min' ? Math.round(v) + ' min' : short ? String(Math.round(v)) : v.toFixed(1) + ' years';
}

/** The figures for the counties around the city, added to the city's own. */
export function widen(raw, more) {
  const n = raw.hoods.length; raw.inner = [n, raw.tracts.length]; raw.hoods.push(...more.hoods); raw.places.push(...more.places);
  for (const [hood, ...rest] of more.tracts) raw.tracts.push([hood + n, ...rest]); return raw;
}

export class People {
  constructor(raw, renderer) {
    this.measures = raw.measures; this.mixes = raw.mixes; this.born = raw.born; this.renderer = renderer;
    const inner = raw.inner?.[1] ?? Infinity; this.inner = raw.inner?.[1];
    this.places = raw.places.map(([name, pop, values, mix]) => ({ name, pop, values, mix }));
    this.hoods = raw.hoods.map(([name, boro, kind, pop, x, y, values, mix, born, shape], i) => ({ i, name, boro, outer: boro > 5, kind, pop, x, y, values, mix, born, rings: shape.map(p => p.map(r => points(r))) }));
    this.tracts = raw.tracts.map(([hood, pop, popMoe, values, moe, shape]) => ({ hood, pop, popMoe, values, moe, rings: shape.map(p => p.map(r => points(r))) }));
    const P = [], owner = [], I = []; let box = [1e9, 1e9, -1e9, -1e9];
    this.tracts.forEach((t, k) => {
      t.box = [1e9, 1e9, -1e9, -1e9];
      for (const poly of t.rings) {
        const flat = [], holes = [], q = P.length / 3; poly.forEach((r, i) => { if (i) holes.push(flat.length / 2); for (const v of r) flat.push(v); });
        for (let i = 0; i < flat.length; i += 2) { const [x, y] = [flat[i], flat[i + 1]]; P.push(x, 0, -y); owner.push(k); t.box = [Math.min(t.box[0], x), Math.min(t.box[1], y), Math.max(t.box[2], x), Math.max(t.box[3], y)]; }
        for (const v of earcut(flat, holes)) I.push(q + v);
      }
      if (k < inner) box = [Math.min(box[0], t.box[0]), Math.min(box[1], t.box[1]), Math.max(box[2], t.box[2]), Math.max(box[3], t.box[3])];
    });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); this.owner = Uint16Array.from(owner); g.computeBoundingSphere(); once(g.index); once(g.attributes.position);
    this.colour = new THREE.BufferAttribute(new Uint8Array(owner.length * 4), 4, true); g.setAttribute('tint', this.colour);
    // Flat and drawn after the land but before parks and streets, which stay visible on top.
    const shader = (fog, out) => new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, side: THREE.DoubleSide, uniforms: { ...shared }, vertexShader: 'attribute vec4 tint; varying vec4 vT; varying float vD; void main() { vT = tint; vec4 p = modelMatrix * vec4(position, 1.); vD = distance(cameraPosition, p.xyz); gl_Position = projectionMatrix * viewMatrix * p; }',
      fragmentShader: `uniform vec3 uHaze; uniform float uHazeNear, uHazeFar; varying vec4 vT; varying float vD; void main() { if (vT.a < .5) discard; vec3 c = vT.rgb; ${fog ? 'c = mix(c, uHaze, smoothstep(uHazeNear, uHazeFar, vD));' : ''} gl_FragColor = vec4(c, 1.); ${out} }` });
    const ground = new THREE.Mesh(g, floored(shader(true, ''))); ground.renderOrder = -19.5; ground.frustumCulled = false;
    this.edge = ribbonMaterial({ color: '#fff', min: 900, opacity: .55 }); this.edge.depthTest = this.edge.depthWrite = false;
    this.edges = ribbon(this.hoods.flatMap(h => this.lines(h.rings, 1.1)), this.edge); this.edges.renderOrder = -12;
    this.ring = ribbonMaterial({ color: '#17181a', min: 1900, opacity: 1 }); this.ring.depthTest = this.ring.depthWrite = false; this.ring.transparent = true;
    this.object = new THREE.Group(); this.object.add(ground, this.edges); this.object.visible = false;
    // The same colours seen from straight above, so buildings can look up the colour under them.
    const [x0, y0, x1, y1] = box, w = Math.max(x1 - x0, y1 - y0); this.map = new THREE.WebGLRenderTarget(SIZE, SIZE, { depthBuffer: false, magFilter: THREE.NearestFilter, minFilter: THREE.NearestFilter });
    this.above = new THREE.OrthographicCamera(0, w, w, 0, 1, 10); this.above.up.set(0, 0, -1); this.above.position.set(x0, 5, -y0); this.above.lookAt(x0, 0, -y0); this.above.updateMatrixWorld();
    this.flat = new THREE.Scene(); this.flat.add(new THREE.Mesh(g, shader(false, ''))); this.flat.children[0].frustumCulled = false;
    this.window = new THREE.Vector4(x0, y0, w, 0); this.key = ''; this.at = 0; this.range();
  }
  lines(rings, half) { return rings.flatMap(poly => poly.map(r => { const pts = []; for (let i = 0; i < r.length; i += 2) pts.push([r[i], r[i + 1], 0]); pts.push(pts[0]); return { pts, half }; })); }
  get on() { return this.object.visible; }
  get measure() { return this.measures[this.at]; }
  choose(key) { this.at = Math.max(0, this.measures.findIndex(m => m.key === key)); this.range(); this.key = ''; }
  /** Home prices use the same shapes: their figures go after the census ones, for whole neighborhoods and towns only. */
  addHomes(raw) {
    const n = this.census = this.measures.length; this.measures.push(...raw.measures.map(m => ({ ...m, whole: true, family: 'homes' })));
    this.hoods.forEach((h, i) => { const v = raw.hoods[i] || []; if (v.some(x => x !== null) && !h.values) h.values = Array(n).fill(null); h.values?.push(...raw.measures.map((_, k) => v[k] ?? null)); });
    this.places.forEach((p, i) => p.values.push(...raw.measures.map((_, k) => raw.places[i]?.[k] ?? null))); this.key = '';
  }
  get homes() { return this.measure.family === 'homes'; }
  /** Election results use them too, down to the census tract. Their figures go after whatever is there; the counts behind them stay in `ballots`. */
  addVotes(raw) {
    const n = this.ballot = this.measures.length, inner = this.inner ?? this.tracts.length; this.ballots = raw.counts; this.measures.push(...raw.measures.map((m, slot) => ({ ...m, family: 'votes', slot })));
    this.hoods.forEach((h, i) => { const v = raw.hoods[i]; if (v && v.some(x => x !== null) && !h.values) h.values = Array(n).fill(null); h.values?.push(...raw.measures.map((_, k) => v?.[k] ?? null)); });
    this.places.forEach((p, i) => p.values.push(...raw.measures.map((_, k) => raw.places[i]?.[k] ?? null)));
    this.tracts.forEach((t, i) => { t.votes = i < inner ? raw.tracts[i] : null; }); this.key = '';
  }
  get votes() { return this.measure.family === 'votes'; }
  /** Which of the three kinds of figure is showing: 'people', 'homes' or 'votes'. */
  get family() { return this.measure.family || 'people'; }
  /** The votes counted in a neighborhood (0), a tract (1) or a borough or the city (2), for the measure that is showing. */
  counted(level, i) { return this.ballots?.[this.measure.slot]?.[level][i] ?? null; }
  /** Colours run between the 4th and 96th percentile of neighborhoods, so one unusual place doesn't wash out the rest. */
  range() {
    const v = this.hoods.filter(h => h.values && h.values[this.at] !== null).map(h => h.values[this.at]).sort((a, b) => a - b), q = p => v[Math.round((v.length - 1) * p)];
    this.lo = q(.04); this.hi = q(.96); if (this.measure.unit === 'change' || this.measure.unit === 'lead') { this.hi = Math.max(-this.lo, this.hi); this.lo = -this.hi; } this.sorted = v;
  }
  share(v) { return Math.min(1, Math.max(0, (v - this.lo) / (this.hi - this.lo || 1))); }
  ramp(night) { return (this.measure.unit === 'lead' ? PAIR : this.measure.unit === 'change' ? SPLIT : RAMP)[night ? 'night' : 'day']; }
  /** Neighborhoods are ranked among the city's, and towns among the towns. */
  rank(h) { const v = h.values[this.at], all = this.hoods.filter(o => o.outer === h.outer && o.values && o.values[this.at] !== null).map(o => o.values[this.at]); return { high: all.filter(x => x > v).length + 1, low: all.filter(x => x < v).length + 1, of: all.length }; }

  update(D, night) {
    const close = this.close ? D < CLOSE * 1.1 : D < CLOSE; this.close = close; const key = [this.at, night, close].join(); if (key === this.key) return; this.key = key;
    const stops = this.ramp(night).map(c => { const k = new THREE.Color(); k.setStyle(c, THREE.LinearSRGBColorSpace); return k; }), a = this.colour.array, c = new THREE.Color(), tint = this.tracts.map(t => {
      const m = this.measure, fine = close && !m.whole, v = fine ? m.family === 'votes' ? t.votes?.[m.slot] : t.values?.[this.at] : this.hoods[t.hood].values?.[this.at]; if (v === null || v === undefined) return null;
      const s = this.share(v) * 2; c.copy(s < 1 ? stops[0] : stops[1]).lerp(s < 1 ? stops[1] : stops[2], s < 1 ? s : s - 1); return [c.r * 255, c.g * 255, c.b * 255];
    });
    this.owner.forEach((k, i) => { const t = tint[k]; if (t) { a[i * 4] = t[0]; a[i * 4 + 1] = t[1]; a[i * 4 + 2] = t[2]; a[i * 4 + 3] = 255; } else a[i * 4 + 3] = 0; });
    this.colour.needsUpdate = true; this.edge.uniforms.uColor.value.set(night ? '#0d0f12' : '#ffffff'); this.ring.uniforms.uColor.value.set(night ? '#ffffff' : '#17181a');
    const r = this.renderer, clear = r.getClearAlpha(), auto = r.shadowMap.autoUpdate; r.setClearAlpha(0); r.setRenderTarget(this.map); r.clear(); r.render(this.flat, this.above); r.setRenderTarget(null); r.setClearAlpha(clear); r.shadowMap.autoUpdate = auto;
  }
  holds({ box: b, rings }, x, y) { return x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3] && rings.some(p => inside(p, x, y)); }
  /** The neighborhood, and the tract inside it, at a point on the ground. */
  find(x, y) {
    const t = this.tracts.find(t => this.holds(t, x, y)); return t ? { hood: this.hoods[t.hood], tract: t } : null;
  }
  pick(h) {
    if (this.picked === h) return; this.picked = h; if (this.outline) { this.object.remove(this.outline); this.outline.geometry.dispose(); this.outline = null; }
    if (h) { this.outline = ribbon(this.lines(h.rings, 3.2), this.ring); this.outline.renderOrder = -8; this.object.add(this.outline); }
  }
}
