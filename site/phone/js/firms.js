// Private companies, one circle per building. Figures are estimates. Data: tools/business/.
import * as THREE from 'three';

export const SIZES = [{ key: 'jobs', title: 'Jobs', at: 3, one: 1 }, { key: 'revenue', title: 'Revenue', at: 4, one: 250 }, { key: 'value', title: 'Value', at: 6, one: 120 }];
const PAINT = { day: ['#0f4c81', '#e8f1f8'], night: ['#6db7f2', '#0b1c2b'] };
/** Thousands of dollars, in words short enough for a panel. */
export const dollars = k => k === null || k === undefined ? 'Unknown' : k >= 1e6 ? '$' + +(k / 1e6).toPrecision(2) + ' billion' : k >= 1000 ? '$' + +(k / 1000).toPrecision(2) + ' million' : '$' + (+k.toPrecision(2)).toLocaleString('en-US') + ',000';

export class Firms {
  constructor(raw) {
    this.industries = raw.industries; this.basis = raw.basis; this.size = SIZES[0]; this.trade = null;
    this.sites = raw.sites.map(([x, y, list]) => ({ x, y, all: list.map(([name, trade, basis, jobs, revenue, low, high]) => ({ name, trade, basis, hidden: jobs === undefined, jobs, revenue, low, high })) }));
    for (const s of this.sites) for (const f of s.all) f.site = s;
    const n = this.sites.length, g = new THREE.InstancedBufferGeometry(), disc = new THREE.CircleGeometry(1, 20).rotateX(-Math.PI / 2); g.setAttribute('position', disc.attributes.position); g.setIndex(disc.index); g.instanceCount = 0;
    this.spot = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3); g.setAttribute('spot', this.spot);
    this.uniforms = { uFar: { value: 1 }, uFill: { value: new THREE.Color() }, uRim: { value: new THREE.Color() }, uPick: { value: new THREE.Vector2(1e9, 1e9) } };
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, uniforms: this.uniforms,
      vertexShader: 'attribute vec3 spot; uniform float uFar; uniform vec2 uPick; varying float vR, vMine; void main() { vR = length(position.xz); vMine = 1. - step(.5, distance(spot.xy, uPick)); vec3 p = vec3(spot.x, 1.5, -spot.y) + position * spot.z * uFar * (1. + .3 * vMine); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }',
      fragmentShader: 'uniform vec3 uFill, uRim; varying float vR, vMine; void main() { float rim = smoothstep(.80, .88, vR); gl_FragColor = vec4(mix(mix(uFill, vec3(1., .69, 0.), vMine), uRim, rim), mix(.62, .9, max(rim, vMine))); }' }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 5; this.object = new THREE.Group(); this.object.add(this.mesh); this.object.visible = false; this.sort();
  }
  get on() { return this.object.visible; }
  figure(f) { return this.size.key === 'value' ? (f.low + f.high) / 2 || 0 : f[this.size.key] || 0; }
  choose(size, trade) { if (size) this.size = SIZES.find(s => s.key === size); if (trade !== undefined) this.trade = trade; this.sort(); }
  /** Work out each building's circle for the chosen size and industry, biggest first so small ones stay on top. */
  sort() {
    this.shown = []; this.count = 0;
    for (const s of this.sites) { s.list = this.trade === null ? s.all : s.all.filter(f => f.trade === this.trade); if (!s.list.length) continue; this.count += s.list.length; let sum = 0; for (const f of s.list) sum += this.figure(f); s.r = 5 + 1.5 * Math.sqrt(Math.min(sum / this.size.one, 4000)); this.shown.push(s); }
    this.shown.sort((a, b) => b.r - a.r); this.shown.forEach((s, i) => this.spot.setXYZ(i, s.x, s.y, s.r)); this.spot.needsUpdate = true; this.mesh.geometry.instanceCount = this.shown.length;
  }
  update(D, night) { this.far = Math.max(1, D / 2200) ** (this.trade === null ? .4 : .62); this.uniforms.uFar.value = this.far; const [a, b] = PAINT[night ? 'night' : 'day']; this.uniforms.uFill.value.setStyle(a, THREE.LinearSRGBColorSpace); this.uniforms.uRim.value.setStyle(b, THREE.LinearSRGBColorSpace); }
  pick(s) { this.uniforms.uPick.value.set(s ? s.x : 1e9, s ? s.y : 1e9); }
  /** The circle under a point; the smallest wins where they overlap. */
  nearest(x, y, slack) { let best = null, least = 1; for (const s of this.shown) { const d = Math.hypot(s.x - x, s.y - y) / (s.r * this.far + slack); if (d < least) { least = d; best = s; } } return best; }
  search(q) { const hit = []; for (const s of this.sites) for (const f of s.all) { const i = f.name.toLowerCase().indexOf(q); if (i === 0 || i > 0 && !/[a-z0-9]/i.test(f.name[i - 1])) hit.push([i > 0, -(f.jobs || 0), f]); } return hit.sort((a, b) => a[0] - b[0] || a[1] - b[1]).slice(0, 8).map(v => v[2]); }
}
