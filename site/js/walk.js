// People walking, bikes and cars, street by street and hour by hour. All of it is our estimate (see tools/walk/, tools/bike/ and tools/cars/).
import * as THREE from 'three';
import { bytes, once } from './bytes.js';
import { shared } from './railway.js';
import { opening, sunk } from './cuts.js';
import { risen } from './junctions.js';

// Colours run from quiet to busy; pace is in metres an hour; lo and span set the ends of the colour scale.
export const FEET = { kind: 'feet', pace: 4700, lo: 40, span: 150, wide: [7.5, 12], up: .06, order: -10, day: ['.93,.66,.78', '.86,.16,.48', '.42,.0,.24'], night: ['.36,.13,.27', '.93,.25,.56', '1.,.87,.93'], dress: ['.86,.16,.48', '.95,.55,.7', '.45,.1,.28'], speed: [1.05, .5], bob: .07, most: [7000, 22000], grow: 230 };
export const BIKES = { kind: 'bikes', pace: 16000, lo: 8, span: 100, wide: [3.2, 4.2], up: .1, order: -9, day: ['.55,.80,.76', '.0,.56,.50', '.0,.20,.22'], night: ['.07,.29,.26', '.08,.80,.68', '.85,1.,.96'], dress: ['.0,.56,.50', '.95,.75,.2', '.0,.28,.3'], speed: [3.6, 2], bob: 0, most: [1500, 4000], grow: 200 };

// Turns a street's average level and weekly shape into people per hour right now.
const FLOW = `uniform highp sampler2D uShapes; uniform float uHour, uShapeScale;
  float cell(float h, float s) { float v = texelFetch(uShapes, ivec2(int(mod(h, 168.)), int(s + .5)), 0).r; return v * v * uShapeScale; }
  float flow(float level, float s) { float t = uHour - .5 + 168., h = floor(t); return level * mix(cell(h, s), cell(h + 1., s), t - h); }`;
const HAZE = `uniform vec3 uHaze; uniform float uHazeNear, uHazeFar, uDay;
  vec3 haze(vec3 c, float d) { return mix(c, uHaze, smoothstep(uHazeNear, uHazeFar, d)); }`;
export const CARS = { kind: 'cars', pace: 20000, lo: 50, span: 120, wide: [4, 4], up: .08, order: -11, day: ['.72,.70,.90', '.35,.28,.78', '.11,.06,.38'], night: ['.20,.17,.42', '.55,.48,1.', '.93,.91,1.'], dress: ['.93,.93,.92', '.96,.74,.10', '.35,.28,.78'], speed: [.85, .3], bob: 0, most: [2500, 9000], grow: 260, lamps: true };

/** Names as the city's traffic lists have them, cut short and with every number read as that of a street ("Cbe Northbound Exit 1st"), the way one says them. */
const LONG = { Expwy: 'Expressway', Exwy: 'Expressway', Expy: 'Expressway', Ep: 'Expressway', Drv: 'Drive', Rvr: 'River', Grnd: 'Grand', Cntrl: 'Central', Isld: 'Island', Isl: 'Island', Is: 'Island', Prk: 'Park', Brdg: 'Bridge', Br: 'Bridge', Bch: 'Beach', Av: 'Avenue', Bl: 'Boulevard', Bx: 'Bronx', Rp: 'Ramp', Ty: 'Thruway', Thrwy: 'Thruway', Chnnl: 'Channel', Tnnl: 'Tunnel', Trml: 'Terminal', Svc: 'Service', Lvl: 'Level', Shr: 'Shore', Hts: 'Heights', Eb: 'Eastbound', Wb: 'Westbound', Nb: 'Northbound', Sb: 'Southbound', Upperdeck: 'Upper Deck', Lowerdeck: 'Lower Deck',
  Bqe: 'Brooklyn-Queens Expressway', Cbe: 'Cross Bronx Expressway', Lie: 'Long Island Expressway', Gcp: 'Grand Central Parkway', Gwb: 'George Washington Bridge', Gw: 'George Washington', Lga: 'LaGuardia', Fdr: 'FDR', Jfk: 'JFK', Rfk: 'RFK', Uss: 'USS', Mlk: 'MLK' };
export const title = t => t.replace(/\b(Exit|I|Us|Route|Rte|Terminal) (\d+)(?:st|nd|rd|th)?( ?[a-z])?(?= (?!St|Av|Road|Dr|Pl|Lane|Bl)|$)/gi, (_, k, n, x = '') => `${k}${k === 'I' ? '-' : ' '}${n}${x.trim().toUpperCase()}`).replace(/^Drive M L King( Jr)?/, 'Dr. M. L. King Jr.').replace(/\b[A-Z]-[a-z]\b/g, w => w.toUpperCase()).replace(/ To /g, ' to ').replace(/\bMc ([A-Z])/g, 'Mc$1').replace(/\b[A-Z][a-z]+\b/g, w => LONG[w] || w);

/** A person standing, or a person on a bike or a car facing along x. */
function figure(kind) {
  const parts = [], add = (g, ...at) => { g = g.index ? g.toNonIndexed() : g; parts.push(g.translate(...at)); };
  if (kind === 'feet') { add(new THREE.CylinderGeometry(.17, .3, 1.35, 6), 0, .68, 0); add(new THREE.OctahedronGeometry(.19, 0), 0, 1.55, 0); }
  else if (kind === 'cars') { add(new THREE.BoxGeometry(4.5, .8, 1.8), 0, .7, 0); add(new THREE.CylinderGeometry(1.15, 1.6, .65, 4, 1).rotateY(Math.PI / 4).scale(1.15, 1, .72), -.25, 1.42, 0); }
  else {
    for (const x of [-.52, .52]) add(new THREE.TorusGeometry(.33, .055, 4, 10), x, .36, 0);
    add(new THREE.BoxGeometry(.75, .07, .07).rotateZ(.35), .05, .68, 0); add(new THREE.BoxGeometry(.07, .75, .07).rotateZ(.25), .5, .72, 0); add(new THREE.BoxGeometry(.08, .06, .5), .42, 1.06, 0);
    add(new THREE.CylinderGeometry(.17, .2, .75, 6).rotateZ(-.6), .0, 1.2, 0); add(new THREE.CylinderGeometry(.08, .1, .75, 5).rotateZ(.25), .06, .65, .1); add(new THREE.OctahedronGeometry(.18, 0), .27, 1.68, 0);
  }
  return parts;
}
function joined(parts, g) { for (const k of ['position', 'normal']) g.setAttribute(k, new THREE.Float32BufferAttribute(parts.flatMap(p => [...p.attributes[k].array]), 3)); return g; }

export class Flow {
  constructor(raw, style, small) {
    this.style = style; const v3 = c => `vec3(${c})`, ramp = c => `mix(${v3(c[0])}, mix(${v3(c[1])}, ${v3(c[2])}, smoothstep(.6, 1., vF)), smoothstep(.0, .65, vF))`;
    this.small = small; this.names = raw.names; this.scale = raw.shapeScale; this.walking = raw.walking; this.object = new THREE.Group(); this.object.visible = false;
    const count = bytes(raw.count), shape = bytes(raw.shape), level = bytes(raw.level), P = new Int16Array(bytes(raw.pieces).buffer), n = P.length / 4;
    this.shapes = bytes(raw.shapes); this.shape = shape; this.level = Float32Array.from(level, v => Math.exp(v / 255 * Math.log(10000))); this.name = new Uint16Array(bytes(raw.name).buffer);
    this.counted = new Map(raw.counted.map(([i, ...v]) => [i, v])); this.P = P; this.owner = new Uint32Array(n); this.half = new Float32Array(n);
    this.forward = raw.forward ? bytes(raw.forward) : null;
    const halves = raw.half && bytes(raw.half); this.mph = raw.mph && bytes(raw.mph); this.link = raw.link && bytes(raw.link); this.speeds = raw.speeds && bytes(raw.speeds);
    const lift = new Map(raw.bridges), y = this.y = new Float32Array(n * 2).fill(style.up);
    let k = 0; count.forEach((c, i) => { for (let j = c & 63; j--; k++) { this.owner[k] = i; this.half[k] = halves ? halves[i] / 10 : style.wide[c & 64 ? 1 : 0]; if (lift.has(i)) y[k * 2] = y[k * 2 + 1] = lift.get(i); } });
    for (const [k, a, b] of raw.lifts || []) { y[k * 2] = Math.max(a, style.up); y[k * 2 + 1] = Math.max(b, style.up); }
    const tex = new THREE.DataTexture(this.shapes, 168, this.shapes.length / 168, THREE.RedFormat); tex.unpackAlignment = 1; tex.needsUpdate = true;
    this.uniforms = { ...shared, uShapes: { value: tex }, uHour: { value: 12 }, uShapeScale: { value: this.scale }, uTime: { value: 0 }, uPick: { value: -1 }, uNear: { value: 0 } };

    const decked = v => ({ DECKED: `(max(${v}) > ${(style.up + .5).toFixed(2)})` });   // for hills.js
    const paint = () => new THREE.ShaderMaterial({ defines: decked('lift.x, lift.y'), transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: this.uniforms,
      vertexShader: `${FLOW} attribute vec4 ends, info; attribute vec2 lift; varying float vF, vD, vPick, vAcross; uniform float uPick;
        void main() {
          float people = flow(info.x, info.y); vF = clamp(log(max(people, .01) / ${style.lo}.) / log(${style.span}.), 0., 1.); vPick = 1. - step(.5, abs(info.w - uPick));
          vec2 a = ends.xy, b = ends.zw, t = normalize(b - a + 1e-4), m = mix(a, b, position.x); float y = mix(lift.x, lift.y, position.x); vD = distance(cameraPosition, vec3(m.x, y, -m.y));
          float w = max(info.z, vD * (.0004 + .0017 * vF)); w *= 1. + .25 * vPick; vAcross = position.y;
          m += (position.x * 2. - 1.) * t * min(w, 14.) * .5 + vec2(-t.y, t.x) * position.y * w;
          gl_Position = projectionMatrix * viewMatrix * vec4(m.x, y, -m.y, 1.);
          if (vF <= .0 && vPick < .5) gl_Position = vec4(2., 2., 2., 1.);
        }`,
      fragmentShader: `${HAZE} varying float vF, vD, vPick, vAcross; uniform float uNear;
        void main() {
          vec3 day = ${ramp(style.day)};
          vec3 night = ${ramp(style.night)};
          vec3 c = mix(night, day, uDay); float far = smoothstep(7000., 30000., vD), a = mix(mix(.25, .0, far), .95, smoothstep(.25 * far, .5 + .25 * far, vF)) * mix(1., .55, uNear);
          float edge = step(.8, abs(vAcross)) * vPick; c = mix(c, mix(vec3(1.), vec3(.08), uDay), edge); a = max(a, max(edge, vPick * .5));
          gl_FragColor = vec4(haze(c, vD), a);
        }` });
    // Lines on the ground are flat things for hills.js, which lays them over the slopes; lines on bridges and in cuts stand by themselves.
    this.streets = [true, false].map(flat => { const m = new THREE.Mesh(new THREE.InstancedBufferGeometry(), Object.assign(paint(), { flat })); m.frustumCulled = false; m.renderOrder = style.order; return m; }); this.lay();
    if (!small) { sunk.then(dip => { if (dip) this.sink(dip); }); if (style.kind === 'cars') risen.then(high => { if (high) this.climb(high); }); }

    // One small figure per person, close up.
    const f = this.figure = joined(figure(style.kind), new THREE.InstancedBufferGeometry());
    this.most = style.most[small ? 0 : 1]; f.instanceCount = 0;
    this.A = {}; for (const k of ['ends', 'info', 'who']) f.setAttribute(k, this.A[k] = new THREE.InstancedBufferAttribute(new Float32Array(this.most * 4), 4).setUsage(THREE.DynamicDrawUsage));
    f.setAttribute('rise', this.A.rise = new THREE.InstancedBufferAttribute(new Float32Array(this.most * 2), 2).setUsage(THREE.DynamicDrawUsage));
    this.people = new THREE.Mesh(f, new THREE.ShaderMaterial({ defines: decked('info.z, info.z + rise.x'), uniforms: this.uniforms,
      vertexShader: `${FLOW} attribute vec4 ends, info, who; attribute vec2 rise; uniform float uTime; varying float vD, vL, vX; varying vec3 vC;
        void main() { vX = position.x;
          // info: level, shape, height (rise.x adds to it by the far end, rise.y is metres an hour), place in the queue; who: start, speed (sign is direction), distance from the middle, colour
          vec2 a = ends.xy, b = ends.zw; float len = distance(a, b), shown = step(info.w, flow(info.x, info.y) * len / rise.y);
          float u = fract(who.x + uTime * who.y / len); vec2 t = (b - a) / len, m = mix(a, b, u) + vec2(-t.y, t.x) * who.z;
          vec3 at = vec3(m.x, info.z + rise.x * u, -m.y); vec2 go = t * sign(who.y); vD = distance(cameraPosition, at); float s = shown * clamp(vD / ${style.grow}., 1., 3.2);
          vec3 p = position * s, N = normal; p.xz = p.x * vec2(go.x, -go.y) + p.z * vec2(go.y, go.x); N.xz = N.x * vec2(go.x, -go.y) + N.z * vec2(go.y, go.x); p.y += abs(sin(uTime * 5.5 + who.x * 40.)) * ${style.bob.toFixed(2)} * s; vL = .68 + .32 * dot(normalize(N), normalize(vec3(.4, .8, .45)));
          vC = who.w < .45 ? ${v3(style.dress[0])} : who.w < .62 ? vec3(.98, .96, .93) : who.w < .8 ? vec3(.16, .17, .2) : who.w < .9 ? ${v3(style.dress[1])} : ${v3(style.dress[2])};
          gl_Position = projectionMatrix * viewMatrix * vec4(at + p, 1.);
        }`,
      fragmentShader: `${HAZE} varying float vD, vL, vX; varying vec3 vC; void main() { gl_FragColor = vec4(haze(mix(${style.lamps ? 'vX > .8 ? vec3(1., .96, .82) : vX < -1. ? vec3(1., .16, .12) : vC * .5 + .12' : 'mix(vC, vec3(1., .95, .9), .8)'}, vC, uDay) * vL, vD), 1.); }` }));
    this.people.frustumCulled = false; this.object.add(...this.streets, this.people); this.at = null; this.from = new Uint32Array(this.most * 2); this.gone = null;   // from: which street piece and place in the queue each figure has
  }
  /** Hand the lines of the streets to the graphics card: those on the ground, and those above or below it. */
  lay() {
    const { P, y, owner, half } = this, up = Math.fround(this.style.up), n = owner.length, off = k => y[k * 2] !== up || y[k * 2 + 1] !== up || this.bridged?.has(k); let high = 0; for (let k = 0; k < n; k++) if (off(k)) high++;
    this.streets.forEach((m, which) => {
      const count = which ? high : n - high, ends = new Float32Array(count * 4), info = new Float32Array(count * 4), lift = new Float32Array(count * 2), g = new THREE.InstancedBufferGeometry(); g.instanceCount = count; let q = 0;
      for (let k = 0; k < n; k++) if (off(k) === !!which) { const i = owner[k], a = k * 4; for (let e = 0; e < 4; e++) ends[q * 4 + e] = P[a + e]; info[q * 4] = this.level[i]; info[q * 4 + 1] = this.shape[i]; info[q * 4 + 2] = half[k]; info[q * 4 + 3] = i; lift[q * 2] = y[k * 2]; lift[q * 2 + 1] = y[k * 2 + 1]; q++; }
      g.setAttribute('position', new THREE.Float32BufferAttribute([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
      for (const [name, a, size] of [['ends', ends, 4], ['info', info, 4], ['lift', lift, 2]]) { g.setAttribute(name, new THREE.InstancedBufferAttribute(a, size)); once(g.attributes[name]); } m.geometry.dispose(); m.geometry = g; m.visible = count > 0;
    });
  }
  /** Highways in cuts (cuts.js) run below the ground there, and streets that cross a cut lie on its bridges. */
  sink(dip) {
    const { P, y, owner, style } = this, up = Math.fround(style.up), bridged = this.bridged = new Set(); let deep = false;
    for (let k = 0; k < owner.length; k++) {
      const a = k * 4, ax = P[a], ay = P[a + 1], bx = P[a + 2], by = P[a + 3]; if (y[k * 2] !== up || y[k * 2 + 1] !== up || !opening.near(ax, ay) && !opening.near(bx, by)) continue;
      const u = style.kind === 'cars' ? [dip(ax, ay, bx - ax, by - ay), dip(bx, by, bx - ax, by - ay)] : [0, 0]; if (u[0] > .5 || u[1] > .5) { y[k * 2] -= u[0]; y[k * 2 + 1] -= u[1]; deep = true; continue; }
      const steps = Math.ceil(Math.hypot(bx - ax, by - ay) / 12); for (let i = 0; i <= steps; i++) if (opening.over(ax + (bx - ax) * i / steps, ay + (by - ay) * i / steps)) { bridged.add(k); break; }
    }
    if (deep || bridged.size) { this.lay(); this.at = null; }
  }
  /** Where two highways cross, the upper one stands on posts there (junctions.js). */
  climb(high) {
    const { P, y, owner, style } = this, up = Math.fround(style.up); let any = false;
    for (let k = 0; k < owner.length; k++) {
      const a = k * 4, ax = P[a], ay = P[a + 1], bx = P[a + 2], by = P[a + 3]; if (y[k * 2] !== up || y[k * 2 + 1] !== up) continue;
      const u = high(ax, ay, bx - ax, by - ay), v = high(bx, by, bx - ax, by - ay); if (u > .5 || v > .5) { y[k * 2] += u; y[k * 2 + 1] += v; any = true; }
    }
    if (any) { this.lay(); this.at = null; }
  }
  get on() { return this.object.visible; }
  /** People per hour on street i at an hour of the week. */
  flow(i, hour) {
    const t = hour - .5 + 168, h = Math.floor(t), v = h => { const s = this.shapes[this.shape[i] * 168 + h % 168] / 255; return s * s * this.scale; };
    return this.level[i] * (v(h) + (v(h + 1) - v(h)) * (t - h));
  }
  hourly(i, h) { return this.flow(i, h + .5); }
  everyone(hour) { const t = hour - .5 + 168, h = Math.floor(t), a = this.walking[h % 168]; return a + (this.walking[(h + 1) % 168] - a) * (t - h); }

  update(x, y, D, hour, dt) {
    this.uniforms.uHour.value = hour; this.uniforms.uTime.value = (this.uniforms.uTime.value + dt) % 3600;
    this.uniforms.uNear.value = THREE.MathUtils.clamp(1.6 - D / 1100, 0, 1); this.people.visible = D < 1500;
    if (this.people.visible && (!this.at || Math.hypot(x - this.at[0], y - this.at[1]) > 90 || Math.abs(D / this.at[2] - 1) > .3)) this.crowd(x, y, D);
  }
  /** Fill the streets around (x, y) with as many figures as the busiest hour needs; the shader hides the rest. */
  crowd(x, y, D) {
    this.at = [x, y, D]; const R = Math.min(this.small ? 650 : 1000, 220 + D), near = [], { P, owner, half } = this;
    for (let k = 0; k < owner.length; k++) {
      const a = k * 4, dx = (P[a] + P[a + 2]) / 2 - x, dy = (P[a + 1] + P[a + 3]) / 2 - y, d = Math.hypot(dx, dy); if (d < R + 60) near.push([d, k]);
    }
    near.sort((a, b) => a[0] - b[0]); let n = 0; const { ends, info, who } = this.A;
    for (const [, k] of near) {
      const i = owner[k], a = k * 4, len = Math.hypot(P[a + 2] - P[a], P[a + 3] - P[a + 1]); if (len < 1) continue;
      const pace = this.mph ? this.mph[i] * 1609.34 : this.style.pace, metres = this.mph ? pace / 3600 : 1;
      let peak = 0; for (let h = 0; h < 168; h++) peak = Math.max(peak, this.shapes[this.shape[i] * 168 + h]); peak = (peak / 255) ** 2 * this.scale * this.level[i] * len / pace;
      let seed = k * 7919 % 233280; const rnd = () => (seed = (seed * 9301 + 49297) % 233280) / 233280; rnd();
      const first = rnd(); if (n + peak > this.most) break;
      for (let q = 0; q + first < peak; q++, n++) {
        const side = rnd() < .5 ? -1 : 1, on = this.forward ? rnd() * 255 < this.forward[i] : rnd() < .5, [v, w] = this.style.speed; ends.setXYZW(n, P[a], P[a + 1], P[a + 2], P[a + 3]); info.setXYZW(n, this.level[i], this.shape[i], this.y[k * 2], this.gone?.k === k && this.gone.q === q ? 1e9 : q + first); this.from[n * 2] = k; this.from[n * 2 + 1] = q; this.A.rise.setXY(n, this.y[k * 2 + 1] - this.y[k * 2], pace);
        // Walkers keep to the sidewalks. Bikes and cars keep to the right, and cars keep to a lane.
        const oneWay = this.forward && this.forward[i] % 255 === 0, lanes = Math.max(1, Math.round(half[k] / (oneWay ? 1.65 : 3.3))), lane = (Math.floor(rnd() * lanes) + .5) * 3.3 - (oneWay ? half[k] : 0);
        who.setXYZW(n, rnd(), (on ? 1 : -1) * (v + rnd() * w) * metres, this.style.kind === 'cars' ? (on ? -1 : 1) * lane : this.style.kind === 'feet' ? side * (half[k] - 2 + rnd() * 3.2) : (on ? -1 : 1) * (.6 + rnd() * (half[k] - 1)), rnd());
      }
    }
    this.figure.instanceCount = n; for (const v of Object.values(this.A)) v.needsUpdate = true;
  }
  /** The figure drawn closest to a tap, in pixels; `toScreen` turns a place on the map into pixels. Repeats the sums in the figure shader. */
  tapped(px, py, reach, camera, toScreen) {
    if (!this.on || !this.people.visible) return null; const { ends, info, who, rise } = this.A, hour = this.uniforms.uHour.value, time = this.uniforms.uTime.value, now = new Map(); let best = null;
    for (let n = 0; n < this.figure.instanceCount; n++) {
      const k = this.from[n * 2], i = this.owner[k], ax = ends.getX(n), ay = ends.getY(n), dx = ends.getZ(n) - ax, dy = ends.getW(n) - ay, len = Math.hypot(dx, dy); if (!now.has(i)) now.set(i, this.flow(i, hour));
      if (info.getW(n) > now.get(i) * len / rise.getY(n)) continue;
      const v = who.getX(n) + time * who.getY(n) / len, u = v - Math.floor(v), side = who.getZ(n), x = ax + dx * u - dy / len * side, y = ay + dy * u + dx / len * side, h = info.getZ(n) + rise.getX(n) * u;
      const grow = THREE.MathUtils.clamp(Math.hypot(camera.position.x - x, camera.position.y - h, camera.position.z + y) / this.style.grow, 1, 3.2), at = toScreen(x, h + .9 * grow, y); if (!at) continue;
      const d = Math.hypot(at[0] - px, at[1] - py); if (d < reach) { reach = d; best = { flow: this, gap: d, k, q: this.from[n * 2 + 1], u, x, y, h, speed: who.getY(n), side }; }
    }
    return best;
  }
  /** What street i is called. */
  title(i) { return title(this.names[this.name[i]]); }
  /** The street a piece belongs to, as `nearest` gives it. */
  piece(k) { const a = k * 4, i = this.owner[k], { P } = this; return { i, name: this.title(i), x: (P[a] + P[a + 2]) / 2, y: (P[a + 1] + P[a + 3]) / 2, flow: this }; }
  /** Street pieces by the corner they start or end at: corner → [piece, which end]. */
  get corners() {
    if (!this.meet) { this.meet = new Map(); for (let k = 0; k < this.owner.length; k++) for (const e of [0, 1]) { const c = this.P[k * 4 + e * 2] * 65536 + this.P[k * 4 + e * 2 + 1]; this.meet.has(c) ? this.meet.get(c).push([k, e]) : this.meet.set(c, [[k, e]]); } }
    return this.meet;
  }
  /** The street closest to a point on the ground. */
  nearest(x, y, reach) {
    let best = -1, bd = reach; const { P } = this;
    for (let k = 0; k < this.owner.length; k++) {
      const a = k * 4, ax = P[a], ay = P[a + 1], dx = P[a + 2] - ax, dy = P[a + 3] - ay, u = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1))), d = Math.hypot(ax + u * dx - x, ay + u * dy - y);
      if (d < bd) { bd = d; best = k; }
    }
    this.gap = bd; if (best < 0) return null; const i = this.owner[best], a = best * 4; return { i, name: this.title(i), x: (P[a] + P[a + 2]) / 2, y: (P[a + 1] + P[a + 3]) / 2 };
  }
  /** Average measured speed on a street now, where the city has sensors. */
  measured(i, hour) { const l = this.link?.[i] ?? 255; return l === 255 ? null : this.speeds[l * 168 + Math.floor(hour) % 168]; }
  pick(street) { this.uniforms.uPick.value = street ? street.i : -1; }
}

/** The one walker, cyclist or driver being looked at. Unlike the rest, they carry on past the corner instead of starting over. */
export class Followed {
  constructor(hit) {
    Object.assign(this, { flow: hit.flow, k: hit.k, q: hit.q, back: hit.speed < 0, pace: Math.abs(hit.speed), side: hit.side * Math.sign(hit.speed), pos: new THREE.Vector3(hit.x, hit.h, -hit.y) }); this.id = [hit.flow.style.kind, hit.k, hit.q].join();
    this.done = this.length * (this.back ? 1 - hit.u : hit.u); hit.flow.gone = { k: hit.k, q: hit.q }; hit.flow.at = null;
    const amber = '#ffb000', flat = { color: amber, depthTest: false, transparent: true, fog: false }; this.object = new THREE.Group(); this.big = { feet: 1, bikes: 1.5, cars: 3 }[hit.flow.style.kind];
    this.body = new THREE.Mesh(joined(figure(hit.flow.style.kind), new THREE.BufferGeometry()), new THREE.MeshLambertMaterial({ color: amber }));
    this.ring = new THREE.Mesh(new THREE.RingGeometry(.8, 1.05, 32).rotateX(-Math.PI / 2).scale(this.big, 1, this.big), new THREE.MeshBasicMaterial({ ...flat, opacity: .9 })); this.pin = new THREE.Mesh(new THREE.ConeGeometry(.42, .8, 4).rotateX(Math.PI), new THREE.MeshBasicMaterial(flat));
    this.ring.renderOrder = this.pin.renderOrder = 7; this.object.add(this.body, this.ring, this.pin); this.step(0, true);
  }
  get street() { return this.flow.owner[this.k]; }
  get length() { const { P } = this.flow, a = this.k * 4; return Math.hypot(P[a + 2] - P[a], P[a + 3] - P[a + 1]) || 1; }
  /** Straight on where possible, never the wrong way down a one-way street, and back again at a dead end. */
  turn() {
    const { P, forward, owner, mph } = this.flow, a = this.k * 4, end = this.back ? 0 : 1, way = this.back ? -1 : 1, dx = (P[a + 2] - P[a]) * way / this.length, dy = (P[a + 3] - P[a + 1]) * way / this.length; let best = null, straight = -2;
    for (const [k, e] of this.flow.corners.get(P[a + end * 2] * 65536 + P[a + end * 2 + 1]) || []) {
      if (k === this.k || forward && (e ? forward[owner[k]] === 255 : forward[owner[k]] === 0)) continue;
      const b = k * 4, w = e ? -1 : 1, x = (P[b + 2] - P[b]) * w, y = (P[b + 3] - P[b + 1]) * w, l = Math.hypot(x, y), s = l < 1 ? -2 : (x * dx + y * dy) / l; if (s > straight) { straight = s; best = [k, !!e]; }
    }
    const old = this.street; if (!best) { this.back = !this.back; return; } [this.k, this.back] = best; if (mph) this.pace *= mph[this.street] / (mph[old] || 1) || 1;
    const room = this.flow.half[this.k]; this.side = THREE.MathUtils.clamp(this.side, -room - 1, room + 1);
  }
  step(dt, jump = false) {
    this.done += this.pace * dt; for (let i = 0; i < 8 && this.done > this.length; i++) { this.done -= this.length; this.turn(); }
    const { P, y } = this.flow, a = this.k * 4, u = this.back ? 1 - this.done / this.length : this.done / this.length, way = this.back ? -1 : 1, tx = (P[a + 2] - P[a]) * way / this.length, ty = (P[a + 3] - P[a + 1]) * way / this.length;
    const x = P[a] + (P[a + 2] - P[a]) * u - ty * this.side, z = -(P[a + 1] + (P[a + 3] - P[a + 1]) * u + tx * this.side), h = y[this.k * 2] + (y[this.k * 2 + 1] - y[this.k * 2]) * u;
    // Corners are rounded off by easing towards where the street says they should be.
    const ease = jump ? 1 : 1 - Math.exp(-dt * 4); this.miss = jump ? new THREE.Vector3() : this.miss.multiplyScalar(1 - ease); const want = new THREE.Vector3(x, h, z), hop = this.want ? want.clone().sub(this.want).length() : 0; if (hop > this.pace * dt + 1.5) this.miss.add(this.want).sub(want); this.want = want;
    this.pos.copy(want).add(this.miss); let to = Math.atan2(ty, tx) - (this.facing ?? Math.atan2(ty, tx)); to = Math.atan2(Math.sin(to), Math.cos(to)); this.facing = (this.facing ?? Math.atan2(ty, tx)) + to * ease;
  }
  draw(camera) {
    const far = camera.position.distanceTo(this.pos), s = THREE.MathUtils.clamp(far / this.flow.style.grow, 1, 3.2) * 1.1, sign = Math.max(s, far / 190);
    this.object.position.copy(this.pos); this.body.scale.setScalar(s); this.body.rotation.y = this.facing; this.ring.scale.setScalar(sign); this.ring.position.y = .1; this.pin.scale.setScalar(sign * 1.1); this.pin.position.y = 2.1 * s + .9 * sign;
  }
  end() { this.flow.gone = null; this.flow.at = null; this.object.removeFromParent(); this.object.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); }); }
}

/** Citi Bike docks: a disc each, wider when more rides start or end there. */
export class Docks {
  constructor(raw) {
    this.month = raw.month; this.list = raw.docks.map(([name, x, y, size, weekday, weekend, rank, electric, top, hours], i) => ({ i, name, x, y, size, weekday, weekend, rank, electric, top, hours }));
    this.mesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 1, 1, 18).translate(0, .5, 0), new THREE.MeshLambertMaterial({ color: '#fff' }), this.list.length); this.mesh.frustumCulled = false; this.m = new THREE.Matrix4(); this.key = '';
  }
  rides(d, hour) { const day = Math.floor(hour / 24) % 7, t = hour % 24 - .5, h = Math.floor(t), v = h => d.hours[(day < 5 ? 0 : 24) + (h + 24) % 24]; return v(h) + (v(h + 1) - v(h)) * (t - h); }
  update(D, hour, night, pick) {
    this.mesh.visible = D < 6500; if (!this.mesh.visible) return; const far = Math.max(1, D / 1400), key = [Math.floor(hour * 6), far.toFixed(1), night, pick?.i].join(); if (key === this.key) return; this.key = key;
    const plain = new THREE.Color(night ? '#c9fff3' : '#00544f'), mine = new THREE.Color('#ffb000');
    for (const d of this.list) { const r = (2 + Math.sqrt(this.rides(d, hour)) * .85) * far; this.mesh.setMatrixAt(d.i, this.m.makeScale(r, 2.2, r).setPosition(d.x, .1, -d.y)); this.mesh.setColorAt(d.i, d === pick ? mine : plain); }
    this.mesh.instanceMatrix.needsUpdate = this.mesh.instanceColor.needsUpdate = true;
  }
  nearest(x, y, reach) { let best = null; for (const d of this.list) { const q = Math.hypot(d.x - x, d.y - y); if (q < reach) { reach = q; best = d; } } return best; }
}

/** Bridges, tunnels and congestion zone entries where every vehicle is counted: a diamond each. */
export class Gates {
  constructor(raw) {
    this.list = raw.map(([name, kind, x, y, hours, trucks, taxis, extra], i) => ({ i, gate: true, name, kind, x, y, hours, trucks, taxis, extra }));
    this.mesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(1, 1, 1, 4), new THREE.MeshBasicMaterial({ color: '#fff', depthTest: false, transparent: true }), this.list.length); this.mesh.frustumCulled = false; this.mesh.renderOrder = 6; this.m = new THREE.Matrix4(); this.key = '';
  }
  update(D, night, pick) {
    this.mesh.visible = D < 60000; const far = Math.max(1, D / 1500), key = [far.toFixed(1), night, pick?.name, pick?.kind].join(); if (key === this.key) return; this.key = key; this.reach = 14 * far;
    for (const g of this.list) { this.mesh.setMatrixAt(g.i, this.m.makeScale(14 * far, 1, 14 * far).setPosition(g.x, 2, -g.y)); this.mesh.setColorAt(g.i, new THREE.Color(g === pick ? '#ffb000' : night ? '#efeaff' : '#24136b')); }
    this.mesh.instanceMatrix.needsUpdate = this.mesh.instanceColor.needsUpdate = true;
  }
  nearest(x, y, reach) { return Docks.prototype.nearest.call(this, x, y, Math.max(reach, this.reach || 0)); }
}
