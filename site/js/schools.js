// School districts, which colour the ground like the census figures, and private schools and the city's public schools as dots. Data: tools/schools/.
import * as THREE from 'three';
import { People, inside, points } from './people.js';

const GREY = { day: '#8b877e', night: '#6a6e75' }, PLAIN = { private: { day: '#1f4e79', night: '#8cc4ee' }, public: { day: '#0b6b4f', night: '#63d6ac' } }, RIM = { day: '#ffffff', night: '#0d0f12' }, NEAR = 16000;
const colour = c => { const k = new THREE.Color(); k.setStyle(c, THREE.LinearSRGBColorSpace); return k; };

/** Districts in the form the census colours expect: one area each, painted in the order of the file. */
const areas = ({ measures, districts, city }, more) => ({
  measures: [...measures.filter(m => !m.spot), ...more, ...measures.filter(m => m.spot).map(m => ({ ...m, spot: 'private' }))], mixes: [], born: [], places: [], inner: [city, city],
  hoods: districts.map(([name, , , , , , , x, y, values, , shape]) => [name, 0, 0, values[4] || 0, x, y, values, null, null, shape]),
  tracts: districts.map(([, , , , , , , , , values, , shape], i) => [i, 0, 0, values, null, shape]),
});

export class Schools extends People {
  constructor(raw, open, renderer) {
    super(areas(raw, open.measures), renderer);
    this.states = raw.states.map(([name, reading, math, graduate]) => ({ name, reading, math, graduate }));
    raw.districts.forEach(([, title, state, county, layer, grades, year, , , , tests], i) => Object.assign(this.hoods[i], { title, state: this.states[state], county, layer, grades, year, tests, city: i < raw.city }));
    this.zones = raw.zones.map(([schools, note, shape]) => ({ schools: schools.map(([code, name, pupils, reading, math]) => ({ code, name, pupils, reading, math })), note, rings: shape.map(p => p.map(r => points(r))) }));
    this.links = raw.links; this.shsat = { takers: open.shsat[0], offers: open.shsat[1] }; this.typical = Object.fromEntries(open.fields.map((f, i) => [f, open.typical[i]]));
    const size = pupils => .8 + Math.min(1, Math.sqrt(pupils || 0) / 40) * .7, dot = { dx: 0, dy: 0 };
    this.private = raw.private.map(([name, x, y, place, type, special, grades, pupils, year, values, basis, range, low, priced, aid, fee, ivy]) => ({ ...dot, kind: 'private', name, x, y, place, type, special, grades, pupils, year, values, basis, range, low, priced, aid, fee, ivy, size: size(pupils) }));
    this.public = open.schools.map(([code, name, x, y, place, charter, program, level, grades, district, address, values]) => { const all = Object.fromEntries(open.fields.map((f, i) => [f, values[i]])); return { ...dot, kind: 'public', code, name, x, y, place, charter: !!charter, program, level, grades, district, address, all, values, pupils: all.students, size: size(all.students) }; });
    this.codes = new Map(this.public.map(s => [s.code, s])); this.tested = Object.entries(open.tests).map(([code, [kind, short, how]]) => Object.assign(this.codes.get(code), { test: { kind, short, how } })); this.fan(); this.spots = [...this.private, ...this.public]; this.spots.forEach((s, i) => s.id = i);
    this.dots = this.disc(); this.object.add(this.dots);
  }
  /** Every district at a point. Where lower and upper grades have their own, the one for lower grades comes first. */
  over(x, y) { return this.tracts.filter(t => this.holds(t, x, y)).map(t => this.hoods[t.hood]).sort((a, b) => (a.layer === 1) - (b.layer === 1)); }
  /** The city's elementary school zone at a point. */
  zone(x, y) { return this.zones.find(z => z.rings.some(p => inside(p, x, y))) || null; }
  /** How many private or public schools stand in a district. */
  within(h, kind) { return this[kind].filter(s => this.holds(this.tracts[h.i], s.x, s.y)).length; }
  /** Public schools often share a building: their dots stand in a ring around it, that stays as wide on the screen as the dots. */
  fan() {
    const at = new Map(); for (const s of this.public) { const k = `${s.x},${s.y}`; at.has(k) ? at.get(k).push(s) : at.set(k, [s]); }
    for (const list of at.values()) { if (list.length < 2) continue; const wide = 1.1 / Math.sin(Math.PI / list.length); list.forEach((s, i) => { const a = i / list.length * 2 * Math.PI; s.size = 1; s.dx = wide * Math.cos(a); s.dy = wide * Math.sin(a); s.shares = list; }); }
  }
  /** Where a school's dot stands now, for words drawn beside it. */
  spot(s, more) { const all = this; return { ...more, get x() { return s.x + s.dx * all.scale; }, get y() { return s.y + s.dy * all.scale; } }; }

  /** The chosen figure for a school. A private school's income that only reflects the area isn't used for colours. */
  figure(s) { const m = this.measure; if (m.spot !== s.kind) return null; const k = this.measures.filter(o => o.spot === s.kind).indexOf(m); return s.kind === 'private' && k < 2 && s.basis > 1 ? null : s.values[k] ?? null; }
  range() {
    if (!this.measure.spot) return super.range();
    const v = this[this.measure.spot].map(s => this.figure(s)).filter(x => x !== null).sort((a, b) => a - b), q = p => v[Math.round((v.length - 1) * p)]; this.lo = q(.04); this.hi = q(.96); this.sorted = v;
  }

  disc() {
    const g = new THREE.InstancedBufferGeometry(), round = new THREE.CircleGeometry(1, 20).rotateX(-Math.PI / 2), n = this.spots.length; g.setAttribute('position', round.attributes.position); g.setIndex(round.index); g.instanceCount = n;
    g.setAttribute('spot', new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('lean', new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('tint', new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3));
    this.uniforms = { uScale: { value: 1 }, uRim: { value: new THREE.Color() }, uPick: { value: -1 } };
    const mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, uniforms: this.uniforms,
      vertexShader: 'attribute vec3 spot, lean, tint; uniform float uScale, uPick; varying float vR, vMine; varying vec3 vT; void main() { vR = length(position.xz); vT = tint; vMine = 1. - step(.5, abs(lean.z - uPick)); vec3 p = vec3(spot.x + lean.x * uScale, 1.5, -spot.y - lean.y * uScale) + position * spot.z * uScale * (1. + .5 * vMine); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }',
      fragmentShader: 'uniform vec3 uRim; varying float vR, vMine; varying vec3 vT; void main() { gl_FragColor = vec4(mix(vT, mix(uRim, vec3(1., .69, 0.), vMine), smoothstep(.70, .80, vR)), 1.); }' }));
    mesh.frustumCulled = false; mesh.renderOrder = 5; return mesh;
  }
  update(D, night) {
    super.update(D, night); this.dots.visible = !!this.measure.spot || D < NEAR; this.scale = this.uniforms.uScale.value = Math.max(9, D * .0055);
    const key = `${this.at},${night}`; if (this.drawn === key) return; this.drawn = key;
    const mode = night ? 'night' : 'day', stops = this.ramp(night).map(colour), grey = colour(GREY[mode]), plain = { private: colour(PLAIN.private[mode]), public: colour(PLAIN.public[mode]) }, { spot, lean, tint } = this.dots.geometry.attributes, c = new THREE.Color(); this.uniforms.uRim.value.copy(colour(RIM[mode]));
    // Schools with a figure go last, so they stay on top of the grey ones.
    this.order = (this.measure.spot ? this[this.measure.spot] : this.spots).map(s => [s, this.figure(s)]).sort((a, b) => (a[1] !== null) - (b[1] !== null) || (a[1] ?? 0) - (b[1] ?? 0));
    this.order.forEach(([s, v], i) => {
      const faint = this.measure.spot && v === null, t = v === null ? 0 : this.share(v) * 2; s.radius = s.size * (faint && !s.shares ? .6 : 1);
      if (v === null) c.copy(faint ? grey : plain[s.kind]); else c.copy(t < 1 ? stops[0] : stops[1]).lerp(t < 1 ? stops[1] : stops[2], t < 1 ? t : t - 1);
      spot.setXYZ(i, s.x, s.y, s.radius); lean.setXYZ(i, s.dx, s.dy, s.id); tint.setXYZ(i, c.r, c.g, c.b);
    });
    spot.needsUpdate = lean.needsUpdate = tint.needsUpdate = true; this.dots.geometry.instanceCount = this.order.length;
  }
  /** Names and figures to write beside the dots, the largest schools first. */
  tags(write) { return this[this.measure.spot].filter(s => this.figure(s) !== null && !s.test).map(s => this.spot(s, { name: s.name, value: write(this.figure(s)) + (this.measure.key === 'ivy' && s.ivy[3] ? '+' : ''), drop: 24 })); }
  /** Labels for the schools that choose students by a test or an audition, with the chosen figure if there is one. They go wherever public schools show. */
  exams(write) { return this.measure.spot === 'private' ? [] : this.tested.map(s => { const v = this.figure(s); return this.spot(s, { school: s, name: s.test.short, kind: s.test.kind, value: v === null ? '' : write(v) }); }); }
  /** The school under a point. */
  nearest(x, y, slack) { let best = null, least = 1; if (this.dots.visible) for (const [s] of this.order) { const d = Math.hypot(s.x + s.dx * this.scale - x, s.y + s.dy * this.scale - y) / (s.radius * this.scale + slack); if (d < least) { least = d; best = s; } } return best; }
  mark(s) { this.uniforms.uPick.value = s ? s.id : -1; }
  /** Schools and districts with a word that starts like this. */
  search(q) {
    const at = name => { const i = name.toLowerCase().indexOf(q); return i === 0 || i > 0 && !/[a-z0-9]/i.test(name[i - 1]) ? i : -1; };
    return [...this.hoods.map(h => [at(h.title), h.pop, h]), ...this.spots.map(s => [at(s.name), s.pupils || 0, s])].filter(v => v[0] >= 0).sort((a, b) => (a[0] > 0) - (b[0] > 0) || b[1] - a[1]).slice(0, 8).map(v => v[2]);
  }
}
