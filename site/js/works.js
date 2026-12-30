// Harbours, rail yards, bus depots, oil tanks, power stations, sewage works and the tramway: what stands there and is no house. Computers only, in the realistic look.
//
// Data: site/data/works.json, made by tools/works (its pack.py says what is measured and what is made up). work-shapes.js builds the shapes in a worker. Everything of a kind is drawn in one go, from lists that are sorted by squares of 500 m
// and put together anew only when other squares come into view. The airports' ground and planes are in airfield.js and planes.js.
import * as THREE from 'three';
import { shared } from './railway.js';
import { bytes } from './bytes.js';
import { geometry, made } from './maker.js';
import { MADE, sag } from './work-shapes.js';
import { within } from './cull.js';
import { breath } from './helper.js';

const CELL = 500, TOP = 4200, { max, min, hypot, floor } = Math;   // metres: the squares of the lists; how high the camera may be
/** For each kind: how near the detailed shape is used, how far it is drawn at all, and how high it is. */
const REACH = { crane: [700, 9000, 90], gantry: [500, 4200, 25], stack: [0, 3600, 15], tank: [700, 7500, 30], basin: [600, 4500, 8], pool: [0, 4000, 4], car: [420, 3800, 5], wagon: [0, 3400, 5], tanker: [350, 3000, 5], engine: [350, 2600, 5], bus: [350, 2600, 4], trailer: [300, 2600, 5], carts: [450, 1100, 3], lift: [450, 1500, 6], fuel: [450, 1500, 4], chimney: [900, 9000, 160], heap: [500, 5000, 20], pylon: [380, 3600, 40], wire: [300, 1300, 40], ball: [500, 6000, 45], rack: [0, 2600, 6], jib: [420, 4500, 35], copter: [400, 1800, 5], pad: [0, 3000, 1], transformer: [400, 1800, 6], gate: [300, 1800, 12] };
const NOISE = 'float dice(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); } float cloudy(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(dice(i), dice(i + vec2(1., 0.)), f.x), mix(dice(i + vec2(0., 1.)), dice(i + 1.), f.x), f.y); }';
/** spot: x, z, direction, height of its foot; big: length, height, width; dye: its own colour and a number of its own. */
const PLACE = `attribute vec4 spot, dye; attribute vec3 big; vec3 turned(vec3 p) { float c = cos(spot.z), s = sin(spot.z); return vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s); }`;

function painted(uniforms) {
  const placed = s => { s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n${PLACE}`); return s; };
  const cast = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }); cast.onBeforeCompile = s => { placed(s); s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed = turned(position * big) + vec3(spot.x, spot.w, spot.y);'); };
  const m = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide, alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); m.customProgramCacheKey = () => 'works';
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms); placed(s);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 tint; attribute vec2 own; varying vec4 vTint, vDye; varying vec2 vOwn; varying vec3 vWhere, vBig, vShape, vUp;').replace('#include <beginnormal_vertex>', 'vec3 objectNormal = normalize(turned(normal / big));')
      .replace('#include <begin_vertex>', 'vec3 transformed = turned(position * big) + vec3(spot.x, spot.w, spot.y); vTint = tint; if (abs(tint.a * 255. - '+MADE.WIRE+'.) < .5) transformed.y += own.x * big.z; vDye = dye; vOwn = own; vWhere = transformed; vBig = big; vShape = position; vUp = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uDay; varying vec4 vTint, vDye; varying vec2 vOwn; varying vec3 vWhere, vBig, vShape, vUp; vec3 reflected(vec3 r, float rough); ${NOISE}
      float bit(float x, float a, float b, float w) { return clamp((x - a) / w + .5, 0., 1.) * clamp((b - x) / w + .5, 0., 1.); }`)
      .replace('#include <color_fragment>', `
        int made = int(vTint.a * 255. + .5); vec3 own = pow(vDye.rgb, vec3(2.2)), base = pow(vTint.rgb, vec3(2.2)), glow = vec3(0.); float seed = floor(vDye.a * 255. + .5) * .38, night = 1. - uDay, shine = 0., solid = 1., px = max(length(fwidth(vWhere)) * .7, .004); vec2 q = vOwn, w = max(fwidth(q), .004); bool top = abs(vUp.y) > .7;
        float grime = px < 3. ? cloudy(vWhere.xz * .31 + vWhere.y * .17) : .5;
        if (made == ${MADE.OWN}) { base = own * (.82 + .30 * grime); shine = .12; }
        else if (made == ${MADE.STACK}) {   // containers: ribs, doors, and another colour for each box of a stack
          float tiers = floor(vBig.y / 2.6 + .5), lay = top ? tiers - 1. : floor(vShape.y * tiers * .9999), k = dice(vec2(lay + seed, floor(vWhere.x * .1) * 0. + seed * 3.1)); vec3 mix_ = k < .27 ? vec3(.26, .055, .040) : k < .42 ? vec3(.045, .10, .21) : k < .55 ? vec3(.42, .20, .06) : k < .66 ? vec3(.10, .20, .14) : k < .82 ? vec3(.42, .43, .42) : k < .92 ? vec3(.20, .21, .22) : vec3(.36, .06, .045);
          base = lay > tiers - 1.5 ? own : mix_; float along = abs(vUp.x) > .5 ? vShape.z * vBig.z : vShape.x * vBig.x, up = top ? vShape.z * vBig.z + 1.3 : fract(vShape.y * tiers) * 2.6; float fine = 1. - smoothstep(.10, .30, px);
          if (top) base *= 1. - .16 * fine * step(.5, fract(along / .56)); else { base *= mix(.90, .78 + .24 * smoothstep(.2, .8, abs(fract(along / .28) - .5) * 2.), fine); base *= 1. - .72 * (1. - bit(up, .10, 2.5, max(px, .03))) * (1. - .4 * smoothstep(1., 3., px)); if (abs(vUp.x) > .5) base *= 1. - .5 * bit(abs(along), -1., .04, max(px, .01)) * fine; }
          float half_ = abs(vUp.x) > .5 ? vBig.z * .5 : vBig.x * .5; base *= 1. - .5 * bit(half_ - abs(along), -1., .07, max(px, .02)); base *= .84 + .3 * grime; }
        else if (made == ${MADE.TANK} || made == ${MADE.LID}) {
          float R = vBig.x, H = vBig.y; base = own; if (made == ${MADE.TANK}) { float around = q.x * R, up = vShape.y * H; float run = cloudy(vec2(around * .8 + seed * 7., up * .10)), rust = cloudy(vec2(around * .35 + seed, up * .5)); base *= .80 + .32 * run; base = mix(base, vec3(.20, .10, .05), .30 * smoothstep(.66, .92, rust) * vDye.a); float ring = bit(mod(up, 2.4), 0., .05, max(px, .03)) * (1. - smoothstep(.15, .6, px)); base *= 1. - .25 * ring; base *= 1. - .35 * bit(up, H - .5, H - .3, max(px, .05)); base *= mix(.75, 1., smoothstep(0., 1.6, up)); }
          else { float r = length(vShape.xz) * R; bool floats = fract(seed * 1.7) > .45 && R > 9.; if (floats) { base = mix(base * .62, vec3(.24, .235, .22), .45); float in_ = 1. - bit(r, -1., R - 1.1, max(px, .05)); base = mix(base, own * .95, bit(r, R - .5, R + 1., max(px, .05))); base *= 1. - .55 * bit(r, R - 1.4, R - .5, max(px, .05)); float a = atan(vShape.z, vShape.x); base *= 1. - .10 * step(.5, fract(a * 6.)) * step(r, R * .8); base = mix(base, own, .8 * bit(r * sin(a - seed), -.5, .5, max(px, .05)) * step(0., cos(a - seed))); } else { float a = atan(vShape.z, vShape.x) / 6.2832; base *= .88 + .12 * step(.5, fract(a * 10. + .02 * r)); base *= 1. - .2 * bit(r, -1., .8, max(px, .05)); base *= 1. - .3 * bit(r, R - .35, R, max(px, .05)); } base *= .80 + .34 * cloudy(vWhere.xz * .23 + seed); }
          glow = base * vec3(1., .72, .42) * night * .16; }
        else if (made == ${MADE.WATER}) { float r = length(vShape.xz), a = atan(vShape.z, vShape.x); base = mix(vec3(.060, .066, .040), vec3(.030, .040, .034), vDye.a) * (.85 + .3 * cloudy(vWhere.xz * .4)); float round_ = step(abs(vBig.x - vBig.z), .01); base = mix(base, vec3(.28, .27, .22), .35 * smoothstep(mix(.30, .55, round_), mix(1., .8, round_), round_ > .5 ? cloudy(vec2(a * 3., r * 9.)) : cloudy(vWhere.xz * vec2(.35, .12) + seed)) * mix(.30, smoothstep(.35, .9, r), round_)); base = mix(base, vec3(.33, .32, .29), round_ * bit(r, .885, .90, px / vBig.x)); shine = 1.; }
        else if (made == ${MADE.CAR}) {   // the side of a railcar: ribbed steel, windows, doors, the stripe of its line
          float x = (q.x - .5) * vBig.x, y = q.y, whole = vBig.x; base = vec3(.42, .43, .44) * (.9 + .16 * step(.5, fract(y / .16)) * (1. - smoothstep(.06, .2, px))); bool door = false; float n = whole > 20. ? 2. : 3.; float every = whole / n, d = abs(mod(x + every * .5 * (n - 1.) + every * .5, every) - every * .5), pane = bit(y, 2.05, 2.95, max(w.y, .02));
          float win = pane * bit(mod(x + .9, 1.8), .16, 1.64, max(px, .02)) * step(abs(x), whole * .5 - 1.0), leaf = bit(d, -1., .66, max(px, .02)); base = mix(base, vec3(.018, .022, .026), mix(win, .72 * pane, smoothstep(.5, 1.6, px)) * (1. - leaf)); base = mix(base, vec3(.33, .34, .35), leaf * .8); base = mix(base, vec3(.02), leaf * pane * bit(d, .10, .52, max(px, .02))); if (vDye.a > .02) base = mix(base, own, bit(y, 1.45, 1.85, max(w.y, .03))); if (vDye.a > .7) base = mix(own, base, max(win, leaf)); glow = vec3(1., .93, .78) * win * night * step(.75, fract(seed)) * .7; shine = .25; }
        else if (made == ${MADE.CARTOP}) { float x = (q.x - .5) * vBig.x; base = vec3(.30, .305, .305) * (.72 + .5 * cloudy(vec2(x * .35, q.y * 1.1 + seed))); float side = abs(q.y - 1.95); base *= 1. - .45 * bit(side, -1., .85, max(px, .03)) * max(bit(abs(x), vBig.x * .22, vBig.x * .36, max(px, .03)), bit(abs(x), -1., 1.1, max(px, .03))) ; base *= 1. - .14 * step(.5, fract(x / .55)) * (1. - smoothstep(.15, .5, px)); shine = .06; }
        else if (made == ${MADE.BUS}) { bool end = abs(vUp.x) > .5; float x = q.x, y = q.y + .32; base = vec3(.030, .085, .27); float pane = bit(y, 1.18, 2.42, max(w.y, .02)), win = pane * (end ? bit(x, .25, 2.3, max(px, .02)) : bit(mod(x, 1.5), .06, 1.44, max(px, .02))); if (vDye.a > .5) base = own; base = mix(base, vec3(.62, .52, .06), bit(y, .98, 1.10, max(w.y, .02)) * .8); base = mix(base, vec3(.02, .024, .028), win); base *= mix(.4, 1., smoothstep(.35, .6, y)); if (!end) for (int i = 0; i < 2; i++) { float r = length(vec2(x - (i == 0 ? 2.9 : 9.0), y - .42)); if (r < .5) base = vec3(.016); } shine = .3; }
        else if (made == ${MADE.BUSTOP}) { base = vec3(.52, .535, .54) * (.8 + .3 * cloudy(vec2(q.x * .6 + seed, q.y))); base *= 1. - .4 * bit(mod(q.x, 4.1), 1.6, 2.4, max(px, .03)) * bit(abs(q.y - 1.28), -1., .35, max(px, .03)); }
        else if (made == ${MADE.HEAP}) { base = (dye_(vDye) ? own : base) * (.68 + .36 * cloudy(vWhere.xz * .9 + vWhere.y) + .28 * (px < .5 ? cloudy(vWhere.xz * 6.) : .5)); }
        else if (made == ${MADE.WINDOWS}) { float win = bit(q.y, .8, 2.1, max(w.y, .02)) * bit(mod(q.x, 1.3), .1, 1.2, max(w.x, .02)); base = mix(base, vec3(.022, .028, .032), win); glow = vec3(1., .85, .6) * win * night * .5; shine = win; }
        else if (made == ${MADE.TUNNEL}) { if (q.y < 8.) { float win = bit(q.y, 1.05, 2.0, max(w.y, .02)) * bit(mod(q.x, 2.6), .35, 2.25, max(w.x, .02)); base *= 1. - .16 * step(.5, fract(q.x / .5)) * (1. - smoothstep(.12, .4, px)); base = mix(base, vec3(.03, .037, .042), win); glow = vec3(1., .88, .66) * win * night * .8; shine = win * .8; } else base *= .84 + .24 * grime; }
        else if (made == ${MADE.WOOD}) { float along = (abs(vUp.x) > .5 ? vShape.z * vBig.z : vShape.x * vBig.x), across = vShape.z * vBig.z, up = vShape.y * vBig.y, near_ = 1. - smoothstep(.12, .4, px); float pile = abs(fract(along / .42) - .5) * 2.; base = own * (.62 + .6 * grime) * (.8 + .35 * dice(vec2(floor(along / .42), seed))); if (top) { base *= mix(1., .35 + .8 * step(.32, abs(fract(along / 1.3) - .5) * 2.), smoothstep(.95, .6, abs(across)) * .9); base = mix(base, vec3(.20, .185, .16), .35); } else { base *= mix(.85, .45 + .65 * (1. - pile * pile), near_); base *= mix(.45, 1., smoothstep(.8, 2.4, up)); } }
        else if (made == ${MADE.CONCRETE}) base *= .72 + .44 * grime;
        else if (made == ${MADE.GLASS}) { base = vec3(.022, .028, .033); shine = 1.; glow = vec3(1., .86, .62) * night * .5; }
        else if (made == ${MADE.RED}) glow = vec3(1., .05, .03) * mix(3., .25, uDay);
        else if (made == ${MADE.BANDS}) {   // chimneys: rings of paint or courses, soot at the top; also plain sheds
          float up = vShape.y * vBig.y; base = vDye.a < .01 && vBig.x < 1.5 && vBig.y < 1.5 ? base : own; if (vBig.y > 8.) { if (vDye.a > .5) { float top_ = vBig.y - up; base = mix(base, vec3(.50, .06, .045), step(top_, 40.) * step(.5, fract(top_ / 26. + .5))); } base *= 1. - .6 * smoothstep(vBig.y - 6., vBig.y, up); base *= .82 + .3 * cloudy(vec2(q.x * vBig.x * .6, up * .07)); base *= 1. - .2 * bit(mod(up, 9.), 0., .3, max(px, .05)); if (vBig.y - up < 3.) glow = vec3(1., .05, .03) * night * step(.93, fract(q.x * .4775)) * 2.; } else base *= .84 + .28 * grime; }
        else if (made == ${MADE.LATTICE}) { base *= .9; solid = 1.; }
        else if (made == ${MADE.GRID}) base *= .55 + .6 * step(.4, fract((q.x + q.y) / .4)) * (1. - smoothstep(.1, .5, px)) + .3 * smoothstep(.1, .5, px);
        else if (made == ${MADE.PAD}) { vec2 p = q * vBig.xz, a = abs(p); float R = min(vBig.x, vBig.z) * .5, r = length(p), e = max(px, .03); base = own * (.84 + .3 * grime); float H = max(bit(a.x, R * .20, R * .30, e) * bit(a.y, -1., R * .36, e), bit(a.y, -1., R * .05, e) * bit(a.x, -1., R * .25, e)); H = max(H, bit(r, R * .74, R * .82, e)); base = mix(base, vec3(.72), H * .92); glow = night * vec3(.1, .9, .4) * bit(r, R * .90, R * .95, e) * step(.9, fract(atan(p.y, p.x) * 1.91)); }
        else base *= .82 + .32 * grime;
        diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); glow += base * vec3(1., .78, .50) * night * .07; diffuseColor.a = solid;`)
      .replace('#include <opaque_fragment>', `if (shine > 0.) { vec3 v = normalize(vWhere - cameraPosition), n = normalize((vec4(normal, 0.) * viewMatrix).xyz), r = reflect(v, n); float edge = .04 + .96 * pow(1. - max(dot(-v, n), 0.), 5.); outgoingLight = mix(outgoingLight, reflected(r, shine > .9 ? .05 : .5), shine * edge * (1. - .6 * night)); } outgoingLight += glow;\n#include <opaque_fragment>`)
      .replace('void main() {', 'bool dye_(vec4 d) { return d.a > .001; }\nvoid main() {');
  }; return [m, cast];
}

export class Works {
  constructor() { this.object = new THREE.Group(); this.object.visible = false; this.kinds = []; this.was = ''; this.view = new THREE.Frustum(); this.mix = new THREE.Matrix4(); this.changed = false; }
  /** The file, for the airports too. */
  get file() { return this.read ||= fetch('data/works.json').then(r => { if (!r.ok) throw new Error('works.json'); return r.json(); }); }
  async start() {
    if (this.begun) return; this.begun = true; const d = await this.file; [this.material, this.cast] = painted({ uDay: shared.uDay });
    const kinds = []; for (const [name, k] of Object.entries(d.kinds)) { kinds.push(this.kind(name, k)); await breath(); } this.kinds = kinds; this.object.add(this.still = new THREE.Group());
    for (const [code, f] of Object.entries(d.fields)) this.alone(await made('jets', f.jets.map(([flip, v]) => { const p = []; let x = 0, y = 0; for (let i = 0; i < v.length; i += 2) p.push([(x += v[i]) / 10, (y += v[i + 1]) / 10]); return [flip, p]; })), 2600, 'jets ' + code);
    const t = this.tram = d.tram; if (t) { this.alone(await made('tram', t.at, t.high), 5000, 'tram'); this.cabins = this.mesh(await made('work', 'cabin', true), 2); this.cabins.visible = true; }
    this.was = ''; this.changed = true;
  }
  /** The trailers in the lots, a file of their own: nobody sees them from high up. */
  async lots() { this.low = true; const r = await fetch('data/lots.json'); if (!r.ok) throw new Error('lots.json'); this.kinds.push(...Object.entries(await r.json()).map(([name, k]) => this.kind(name, k))); this.was = ''; this.changed = true; }
  /** Shapes of which there is only one, already in their places. */
  alone(shape, far, name) {
    const g = geometry(shape); const p = shape.position.array, box = [Infinity, Infinity, -Infinity, -Infinity]; for (let i = 0; i < p.length; i += 3) { box[0] = min(box[0], p[i]); box[1] = min(box[1], -p[i + 2]); box[2] = max(box[2], p[i]); box[3] = max(box[3], -p[i + 2]); }
    const m = this.mesh(shape, 1, g); this.write(m, 0, 0, 0, 0, 0, 1, 1, 1, 0xffffff, 0); m.geometry.instanceCount = 1; m.name = name; m.userData = { box, far }; this.object.remove(m); this.still.add(m);
  }
  mesh(shape, most, from = geometry(shape)) {
    const g = new THREE.InstancedBufferGeometry(); for (const k of ['position', 'normal', 'tint', 'own']) g.setAttribute(k, from.attributes[k]); g.setIndex(from.index); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
    const lists = { spot: new THREE.InstancedBufferAttribute(new Float32Array(most * 4), 4), big: new THREE.InstancedBufferAttribute(new Float32Array(most * 3), 3), dye: new THREE.InstancedBufferAttribute(new Uint8Array(most * 4), 4, true) }; for (const [k, a] of Object.entries(lists)) { a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); }
    g.instanceCount = 0; const m = new THREE.Mesh(g, this.material); m.customDepthMaterial = this.cast; m.castShadow = m.receiveShadow = true; m.visible = false; this.object.add(m); return Object.assign(m, { lists, most, parts: null });
  }
  write(m, i, x, y, turn, foot, long, high, wide, colour, seed) { const { spot, big, dye } = m.lists; spot.array.set([x, -y, turn, foot], i * 4); big.array.set([long, high, wide], i * 3); dye.array.set([colour >> 16, colour >> 8 & 255, colour & 255, seed], i * 4); }
  /** One kind from the file: n things in the order of their squares. at: x and y as steps of a tenth of a metre from the thing before; turn: 1/256 of a circle; sizes: in tenths of a metre, one for all if the list is short; dye: indices into the colours. */
  kind(name, { n, x, y, turn, long, high, wide, foot, dye, seed, colours }) {
    const raw = (s, Kind) => new Kind(bytes(s).buffer), steps = s => { const v = raw(s, Int32Array); let t = 0; return v.map(d => t += d); }, X = steps(x), Y = steps(y), T = raw(turn, Uint16Array), size = s => typeof s === 'number' ? { at: () => s / 10 } : (v => ({ at: i => v[i] / 10 }))(raw(s, Uint16Array)), L = size(long), H = size(high), W = size(wide), F = size(foot), D = raw(dye, Uint8Array), S = raw(seed, Uint8Array), tones = colours.map(c => parseInt(c, 16));
    const all = { spot: new Float32Array(n * 4), big: new Float32Array(n * 3), dye: new Uint8Array(n * 4) }, m = { lists: Object.fromEntries(Object.entries(all).map(([k, array]) => [k, { array }])) }, cells = []; let last = null;
    for (let i = 0; i < n; i++) { const px = X[i] / 10, py = Y[i] / 10; this.write(m, i, px, py, T[i] / 65536 * 2 * Math.PI, F.at(i), L.at(i), H.at(i), W.at(i), tones[D[i]], S[i]); const cx = floor(px / CELL), cy = floor(py / CELL); if (!last || last.cx !== cx || last.cy !== cy) cells.push(last = { cx, cy, from: i, to: i }); last.to = i + 1; }
    return { name, n, all, cells, reach: REACH[name], forms: [null, null] };
  }
  /** The mesh of a kind in one of its forms; asked for when it is first seen. */
  form(k, fine) { if (k.forms[fine] === null) { k.forms[fine] = 0; made('work', k.name, !!fine).then(s => { k.forms[fine] = this.mesh(s, k.n); k.forms[fine].name = k.name + (fine ? ' close' : ''); k.forms[fine].faces = s.faces; this.was = ''; this.changed = true; }).catch(e => console.warn('works', k.name, e)); } return k.forms[fine]; }
  /** Each frame. `on`: the realistic look, nothing painted over it. t: seconds. */
  update(camera, on, D, t) {
    const c = camera.position; if (on && c.y < TOP) this.start().catch(e => { console.warn('The harbours did not load', e); }); this.object.visible = on && c.y < TOP && this.kinds.length > 0; if (!this.object.visible) return;
    if (!this.low && c.y < REACH.trailer[1]) this.lots().catch(e => console.warn('The lots did not load', e));
    const { planes } = this.view.setFromProjectionMatrix(this.mix.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)), X = c.x, Y = -c.z, sees = (x0, y0, x1, y1, top, far) => { const d = hypot(max(x0 - X, 0, X - x1), max(y0 - Y, 0, Y - y1), max(c.y - top, 0)); return d < far && within(planes, x0 - 60, y0 - 60, x1 + 60, y1 + 60, top + 40) ? d : -1; };
    for (const m of this.still?.children || []) { const b = m.userData.box; m.visible = sees(...b, 80, m.userData.far) >= 0; }
    if (this.cabins) this.glide(t); const still = this.mix.elements.every((v, i) => v === this.seen?.[i]) && !this.changed && this.was; if (still) return; this.seen = Array.from(this.mix.elements); const picks = [], key = []; let id = 0;
    for (const k of this.kinds) { const [near, far, top] = k.reach; for (const q of k.cells) { id++; const x = q.cx * CELL, y = q.cy * CELL, d = sees(x, y, x + CELL, y + CELL, top, far); if (d < 0) continue; const fine = d < near ? 1 : 0; picks.push([k, q, fine]); key.push(id * 2 + fine); } }
    const now = key.join(); if (now === this.was) return; this.was = now; for (const k of this.kinds) for (const m of k.forms) if (m) { m.count = 0; m.parts = []; }
    for (const [k, q, fine] of picks) { const m = this.form(k, fine) || this.form(k, 1 - fine); if (!m) continue; const n = q.to - q.from; for (const [name, size] of [['spot', 4], ['big', 3], ['dye', 4]]) m.lists[name].array.set(k.all[name].subarray(q.from * size, q.to * size), m.count * size); m.count += n; m.parts.push(q.cx * CELL - 60, q.cy * CELL - 60, (q.cx + 1) * CELL + 60, (q.cy + 1) * CELL + 60, k.reach[2]); }
    for (const k of this.kinds) for (const m of k.forms) if (m) { m.visible = m.count > 0; m.geometry.instanceCount = m.count; if (m.count) for (const a of Object.values(m.lists)) { a.clearUpdateRanges(); a.addUpdateRange(0, m.count * a.itemSize); a.needsUpdate = true; } }
  }
  /** The two cabins of the tramway: three minutes over, a stay of four and a half; which one is where is made up. */
  glide(t) {
    const { at, high } = this.tram, L = [0]; for (let i = 1; i < at.length; i++) L.push(L[i - 1] + hypot(at[i][0] - at[i - 1][0], at[i][1] - at[i - 1][1])); const all = L.at(-1), T = 900;
    for (let n = 0; n < 2; n++) { let u = ((t + n * T / 2) % T) / T * 2; const back = u > 1; u = back ? u - 1 : u; u = min(1, u * T / 2 / 180); u = u * u * (3 - 2 * u); const s = 6 + (all - 12) * (back ? 1 - u : u); let i = 0; while (i < at.length - 2 && L[i + 1] < s) i++; const l = L[i + 1] - L[i], k = (s - L[i]) / l, dx = (at[i + 1][0] - at[i][0]) / l, dy = (at[i + 1][1] - at[i][1]) / l, side = n ? 4.6 : -4.6; this.write(this.cabins, n, at[i][0] + dx * l * k - dy * side, at[i][1] + dy * l * k + dx * side, Math.atan2(dy, dx), high[i] + (high[i + 1] - high[i]) * k - sag(l, k), 1, 1, 1, 0xffffff, 0); }
    this.cabins.geometry.instanceCount = 2; for (const a of Object.values(this.cabins.lists)) a.needsUpdate = true;
  }
}
