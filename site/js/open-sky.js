// What surrounds the camera, worked out on the graphics chip in one small texture for all materials. Its upper part: how much of the sky one sees from each place on the ground, so that courtyards, narrow streets, the feet of walls and the ground under trees are darker than open squares. Its last rows: a picture of everything around the camera, for what is shiny (reflected() in light.js).
//
// It starts from the houses as they are drawn: a picture of their heights from above. For each place on the ground, how high they stand all around it, then a little blur; for each direction from the camera, whether one meets a house or the sky. Only done anew after the view has moved some way, one step a frame.
import * as THREE from 'three';
import { light, SKYSHARE } from './light.js';
import { SKY } from './sky.js';
import { KINDS } from './trees-near.js';
import { aside, blank } from './ready.js';

// SKYSHARE (SHARE in light.js): for every place in the picture of heights, ground or roof, how much of the sky the houses around it leave, in four quarters of the horizon turned like Manhattan's streets.
// Four directions in each quarter, twelve steps out to about 260 m. Written down as seen from the ground, with the height of what stands in the way, so that the shader finds the horizon at any height above that place.
const SCAN = n => `uniform float uWhich; float high(vec2 p) { float v = texture2D(uFrom, p).r; v *= v * ${TOP}.; return v > 2.5 ? v : 0.; }
  void main() {
    float own = high(vUv), j1 = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))), j2 = fract(j1 * 7.31 + .37), px = uSize / ${n}.; vec4 sn = vec4(0.), tp = vec4(0.);
    for (int s = 0; s < 4; s++) {
      float sum = 0., tops = 0.;
      for (int j = 0; j < 4; j++) {
        float a = .5103 + float(s) * 1.5708 + (float(j) + j1 - 2.) * .3927, steep = 0., top = own, r = max(px, 1.5) * (.75 + .5 * j2); vec2 d = vec2(cos(a), -sin(a)) / uSize;
        for (int k = 0; k < 12; k++) { float h = high(vUv + d * r), t = (h - own) / r; if (t > steep) { steep = t; top = h; } r *= 1.6; }
        float si = steep * inversesqrt(1. + steep * steep); sum += si; tops += top * si;
      }
      sn[s] = sum / 4.; tp[s] = sum > 0. ? tops / sum : own + 1.;
    }
    vec4 t0 = sn * inversesqrt(max(1. - sn * sn, 1e-4)) * tp / max(tp - own, 3.);   // on a roof: the line drawn on down to the ground
    gl_FragColor = uWhich < .5 ? inversesqrt(1. + t0 * t0) : sqrt(clamp(tp / ${TOP}., 0., 1.));
  }`;
// Evened out, but only among places of about the same height, so that a roof and the street below it do not mix.
// Near the eye, where a pixel is less than two metres, the rim of a house takes on what the ground in front of it sees. The street reads between pixels, and along a wall that runs aslant to them it would otherwise read the roof's light in every other place: dark teeth on the sidewalk.
const EVEN = n => `uniform sampler2D uHigh; uniform float uWhich; float high(vec2 p) { float v = texture2D(uHigh, p).r; v *= v * ${TOP}.; return v > 2.5 ? v : 0.; }
  void main() {
    float own = high(vUv), all = 0., out_ = 0., rim = own > 0. && uSize < ${(2 * n).toFixed(1)} ? 1. : 0.; vec4 sum = vec4(0.), street = vec4(0.);
    for (int i = -2; i <= 2; i++) for (int j = -2; j <= 2; j++) { vec2 p = clamp(vUv + vec2(i, j) / ${n}., .5 / ${n}., 1. - .5 / ${n}.); float h = high(p), g = exp(-float(i * i + j * j) * .3), w = abs(h - own) < 3. ? g : 0.; vec4 v = texture2D(uFrom, vec2(p.x, (p.y + uWhich) * .5)); sum += v * w; all += w; if (rim > 0. && h <= 0. && i * i + j * j < 6) { street += v * g; out_ += g; } }
    gl_FragColor = out_ > 0. ? street / out_ : sum / all;
  }`;

const TOP = 450, quad = 'varying vec2 vUv; void main() { vUv = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }', { smoothstep } = THREE.MathUtils;
/** A direction for each place in a square: the sky overhead in the middle, the horizon a diamond around it. The reverse is in reflected(). */
const AROUND = `vec3 way(vec2 p) { vec3 d = vec3(p.x, 1. - abs(p.x) - abs(p.y), p.y); if (d.y < 0.) d.xz = (1. - abs(d.zx)) * vec2(d.x < 0. ? -1. : 1., d.z < 0. ? -1. : 1.); return normalize(d); }`;
export class OpenSky {
  constructor(renderer, small, sky = SKYSHARE && !small) {
    this.renderer = renderer; this.sky = sky; this.n = small ? 384 : 768; this.side = this.n / (small ? 8 : 6); this.small = small; const target = (w, h, depthBuffer, filter) => new THREE.WebGLRenderTarget(w, h, { depthBuffer, minFilter: filter, magFilter: filter, generateMipmaps: false }), { n, side } = this;
    this.high = target(n, n, true, THREE.NearestFilter); this.rough = target(n, n, false, THREE.NearestFilter); this.done = target(n, n + side, false, THREE.LinearFilter); this.round = target(side, side, false, THREE.LinearFilter); this.key = this.seen = ''; this.due = 0; this.todo = [];
    this.stage = new THREE.Scene(); this.stage.matrixWorldAutoUpdate = false; this.stage.overrideMaterial = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: 'varying float vY; void main() { vec4 w = modelMatrix * vec4(position, 1.); vY = w.y; gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: `varying float vY; void main() { gl_FragColor = vec4(sqrt(clamp(vY / ${TOP}., 0., 1.)), 0., 0., 1.); }` });
    // Crowns of trees: how dense they are in green, how high in blue. Where they overlap, the larger number stays.
    this.card = new THREE.BufferAttribute(new Float32Array([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1]), 3); this.crowns = new THREE.Scene(); this.crowns.matrixWorldAutoUpdate = false; this.leaves = new THREE.ShaderMaterial({ side: THREE.DoubleSide, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, uniforms: { uSize: { value: 1 }, uKind: KINDS.uniform },
      vertexShader: `attribute vec4 tree; uniform float uSize; varying vec2 vAt; varying float vUp; ${KINDS.shape} void main() { int sort = int(tree.w) & 7; float big = abs(tree.z) * .88 * uSize; vec3 round3 = crowned(sort, big, fract(tree.w)); float mid = round3.z; vec2 lean = leaning(); vAt = position.xz; vUp = sqrt(clamp((mid + round3.y * .4) / ${TOP}., 0., 1.)); gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(tree.x + lean.x + position.x * round3.x * 1.15, mid, tree.y + lean.y + position.z * round3.x * 1.15, 1.); }`,
      fragmentShader: 'varying vec2 vAt; varying float vUp; void main() { float d = dot(vAt, vAt); if (d > 1.) discard; gl_FragColor = vec4(0., 1. - d * d, vUp, 1.); }' });
    this.above = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 1000); this.above.up.set(0, 0, -1);
    const pass = (uniforms, body) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms, vertexShader: quad, fragmentShader: `uniform sampler2D uFrom; uniform float uSize; varying vec2 vUv; ${body}` })); m.frustumCulled = false; const s = new THREE.Scene(); s.add(m); s.uniforms = m.material.uniforms; return s; }, from = t => ({ uFrom: { value: t.texture }, uSize: { value: 1000 } });
    this.look = pass(from(this.high), `vec4 at(vec2 p) { vec4 v = texture2D(uFrom, p); v.r *= v.r * ${TOP}.; return v; }
      void main() {
        float turn = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) * .5236, open = 0., rise = 0., high = 0.; vec4 here = at(vUv); vec2 leaf = vec2(here.g, here.b * here.g); float all = here.g, own = here.r > 2.5 ? here.r : 0.; if (own > 0.) turn = .2;
        for (int i = 0; i < 12; i++) {
          float a = float(i) * .5236 + turn, steep = 0., top = 0.; vec2 d = vec2(cos(a), sin(a)) / uSize; float r = 1.6 + turn * 1.2;
          for (int k = 0; k < 6; k++) { vec4 v = at(vUv + d * r); float t = (v.r - own) / r; if (t > steep) { steep = t; top = v.r; } if (k < 2) { leaf += vec2(v.g, v.b * v.g) * .5; all += v.g * .5; } r *= 2.15; }
          open += 1. / (1. + steep * steep); rise += top;
        }
        gl_FragColor = vec4(own > 0. ? 0. : max(open / 12., .02), sqrt(clamp(rise / 12. / ${TOP}., 0., 1.)), leaf.x / 13., leaf.y / max(all, .001));   // no red: a place inside a house
        if (own > 0.) gl_FragColor.ba = ${sky ? 'vec2(0.)' : `vec2(1. - open / 12., sqrt(min(2. * own / ${TOP}., 1.)))`};   // on a roof there are no crowns of trees; what darkens it are the higher houses beside it, written down as if it lay under a tree twice its height
      }`);
    this.blur = pass(from(this.rough), `void main() {   // places inside houses count for nothing, so that walls find the light of the street in front of them
        vec4 sum = vec4(0.); float all = 0., some = 0., tall = 0., roof = 1. - step(.01, texture2D(uFrom, vUv).r); for (int i = -2; i <= 2; i++) for (int j = -2; j <= 2; j++) { vec4 t = texture2D(uFrom, vUv + vec2(i, j) / ${n}.); float near = i * i + j * j > 7 ? .4 : 1., out_ = step(.01, t.r), w = (out_ + .002) * near, v = (abs(roof - out_) + .002) * near; sum += vec4(t.rg * w, vec2(t.b, t.a * t.b) * v); tall += t.b * v; some += v; all += w; }
        float o = sum.r / all; gl_FragColor = vec4(mix(.34, 1., pow(o, .9)), sum.g / all, sum.b / some, sum.a / max(tall, .0001));   // walls hand light on to each other, so it never gets quite dark
      }`);
    // Everything around the camera. Which house stands where is right, its colour and windows are not known here.
    this.around = null; this.make = sky => pass({ ...from(this.high), ...sky, uEye: { value: new THREE.Vector4() }, uBox: { value: new THREE.Vector2() } }, `${SKY} ${AROUND} uniform vec4 uEye; uniform vec2 uBox;
      float rnd(vec2 p) { vec3 q = fract(p.xyx * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
      void main() {
        vec3 d = way(vUv * 2. - 1.), c; vec2 flat_ = normalize(d.xz + 1e-5); float slope = d.y / max(length(d.xz), 1e-3), r = 2.5, hit = -1., down = slope < 0. ? uEye.y / -slope : 1e5;
        for (int k = 0; k < 40 && uEye.w > 0.; k++) { vec2 q = (uEye.xz + flat_ * r - uBox) / uSize; if (abs(q.x - .5) > .5 || abs(q.y - .5) > .5 || r > down) break; float h = texture2D(uFrom, vec2(q.x, 1. - q.y)).r; h *= h * ${TOP}.; if (h > uEye.y + slope * r) { hit = r; break; } r = r * 1.11 + .5; }
        vec3 ground = mix(vec3(.012, .014, .020), vec3(.105, .105, .105), uDay);
        if (hit > 0.) {
          float y = uEye.y + slope * hit; vec2 w = uEye.xz + flat_ * hit; float house = rnd(floor(w / 14.)), stripe = rnd(vec2(floor(y / 3.4), floor(dot(w, vec2(.7, .72)) / 2.6))), lit = max(dot(-flat_, uSunWay.xz), 0.) * smoothstep(6., 26., y);
          vec3 wall = house < .45 ? vec3(.30, .19, .14) : house < .8 ? vec3(.48, .42, .33) : vec3(.34, .34, .34); float pane = step(.5, fract(y / 3.4)) * step(.5, fract(dot(w, vec2(.7, .72)) / 2.6)) * step(.6, y), up = max(uEye.w - 1., 0.); pane = mix(pane, .25, up);
          c = wall * (uSkyTint * .42 + uSunTint * lit * 1.35) * (1. - .55 * pane) + (1. - uDay) * pane * mix(step(.66, stripe), .34, up) * vec3(.80, .56, .30); c = mix(c, uHaze, (1. - exp(-hit / 1500.)) * uDay);
          c = mix(c, vec3(dot(c, vec3(.3, .59, .11))) * mix(.25, .42, uDay), up);   // from high up, glass shows the lower, dark part of the streets, not the sunny walls or one lit window at the height of the eye
        } else if (d.y < 0.) c = mix(ground, uHaze, smoothstep(-.05, 0., d.y) * (uEye.w > 0. ? .4 : .7)); else c = skyAt(d);
        gl_FragColor = vec4(sqrt(clamp(c * .5, 0., 1.)), 1.);
      }`);
    this.soften = pass({ uFrom: { value: this.round.texture }, uSize: { value: this.side } }, `${AROUND} vec2 place(vec3 r) { vec2 p = r.xz / (abs(r.x) + abs(r.y) + abs(r.z)); if (r.y < 0.) p = (1. - abs(p.yx)) * vec2(p.x < 0. ? -1. : 1., p.y < 0. ? -1. : 1.); return p * .5 + .5; }
      void main() {   // five pictures in a row, each more blurred, with a rim so that reading between two pixels finds the right neighbour
        float n = floor(vUv.x * ${(n / side).toFixed(1)}), rough = n * .25; vec2 p = (fract(vUv.x * ${(n / side).toFixed(1)}) * vec2(1., 0.) + vUv * vec2(0., 1.) - .5) / ${(1 - 4 / side).toFixed(5)} * 2.; vec2 past = max(abs(p) - 1., 0.); if (past.x > 0. || past.y > 0.) p = past.x > past.y ? vec2((2. - abs(p.x)) * sign(p.x), -p.y) : vec2(-p.x, (2. - abs(p.y)) * sign(p.y));   // over the rim one comes back in on the other half
        vec3 d = way(p), a = normalize(cross(abs(d.y) > .9 ? vec3(1., 0., 0.) : vec3(0., 1., 0.), d)), b = cross(d, a), sum = vec3(0.); float all = 0.;
        for (int i = 0; i < 40; i++) { float t = float(i) * 2.399963, r = rough * rough * 1.6 * sqrt((float(i) + .5) / 40.) + .006 * rough; vec3 c = texture2D(uFrom, place(normalize(d + (a * cos(t) + b * sin(t)) * r))).rgb; float w = 1. - .5 * float(i) / 40.; sum += c * c * w; all += w; }
        gl_FragColor = vec4(n < .5 ? texture2D(uFrom, place(d)).rgb : sqrt(sum / all), 1.);
      }`);
    if (sky) {   // lower half: the horizon of the four quarters, upper half: the tops
      this.raw = target(n, n * 2, false, THREE.NearestFilter); this.share = target(n, n * 2, false, THREE.LinearFilter);
      this.scan = pass({ ...from(this.high), uWhich: { value: 0 } }, SCAN(n)); this.even = pass({ uFrom: { value: this.raw.texture }, uHigh: { value: this.high.texture }, uSize: { value: 1000 }, uWhich: { value: 0 } }, EVEN(n));
    }
    this.eye = new THREE.Camera(); renderer.domElement.addEventListener('webglcontextrestored', () => { this.key = this.seen = ''; this.todo = []; });
  }
  /** `x`, `z`: the middle; `camera`: where one looks from; `strong`: 0 to 1; `sky`: the values of the sky's material; `force`: all at once. */
  update(city, x, z, D, strong, camera, sky, ms, force) {
    const box = light.uOpenBox.value, { n, side } = this; strong *= this.small ? 1 - smoothstep(D, 450, 650) : this.sky ? 1 - smoothstep(D, 9000, 14000) : 1 - smoothstep(D, 1500, 2600);
    if (this.small && D > 700) { if (D > 1500 && this.key + this.seen) { light.uOpen.value.sourceTexture = null; for (const t of [this.high, this.rough, this.done, this.round]) t.dispose(); this.key = this.seen = ''; this.box = null; this.todo = []; } box[3] = light.uAround.value[0] = 0; return; }   // a phone has no room for this from high up, where one hardly sees it
    this.strong = strong; box[3] = this.box ? strong : 0; this.early ||= aside(this.renderer, this.eye, this.look, [...[this.look, this.blur, this.around ||= this.make(sky), this.soften, ...(this.sky ? [this.scan, this.even] : [])].map(s => [s.children[0], s.children[0].material]), [blank(), this.stage.overrideMaterial], [blank(), this.leaves]]);
    if (city.earth.amount <= 0 || !force && !this.early()) { light.uAround.value[0] = 0; return; }
    if (strong > 0 && !this.todo.length) {
      const size = D < 130 ? 700 : D < 350 ? 1200 : D < 900 ? 2000 : !this.sky || D < 1800 ? 3600 : D < 3600 ? 6400 : 11000, grid = size / n * 32, cx = Math.round(x / grid) * grid, cz = Math.round(z / grid) * grid, trees = [...city.trees.cells.values()].reduce((a, c) => a + c.parts.length, 0), key = [cx, cz, size, city.near.children.length, city.icons.children.length, trees, city.scale].join();
      if (key !== this.key && (force || ms >= this.due)) { this.key = key; this.due = ms + 400; this.todo = [() => this.heights(city, cx, cz, size), () => this.paint(this.look, this.rough, size), ...(this.sky ? [0, 1, 2, 3, 4, 5, 6, 7].map(k => () => { this.scan.uniforms.uWhich.value = k >> 2; this.paint(this.scan, this.raw, size, [0, (k >> 2) * n, n, n], this.eye, [0, (k >> 2) * n + (k & 3) * n / 4, n, n / 4]); }) : []), /* the scan in eight strips, one a frame, so that no frame pays for more than the old light did */ () => { if (this.sky) for (const k of [0, 1]) { this.even.uniforms.uWhich.value = k; this.paint(this.even, this.share, size, [0, k * n, n, n]); } this.size = size; this.paint(this.blur, this.done, size, [0, 0, n, n]); this.box = [cx - size / 2, cz - size / 2, 1 / size, size]; box.set([...this.box.slice(0, 3), this.strong]); this.ready(); this.seen = ''; }]; }
    }
    if (!this.todo.length) {   // look around
      const p = camera.position, low = D < 700 && strong > 0, seen = [low ? Math.round(p.x / 9) + '_' + Math.round(p.z / 9) + '_' + Math.round(p.y / 4) : 'high', Math.round(sky.uWind.value / 6), [...sky.uHaze.value.toArray(), ...sky.uSunTint.value.toArray(), ...light.uSunWay.value].map(v => Math.round(v * 40)).join('_'), this.key].join();
      if (seen !== this.seen && (force || ms >= (this.dueRound || 0))) { this.seen = seen; this.dueRound = ms + 250; this.around ||= this.make(sky); const u = this.around.uniforms, b = this.box; if (b) { u.uBox.value.set(b[0], b[1]); u.uSize.value = b[3]; } u.uEye.value.set(p.x, Math.min(Math.max(p.y, 1.5), 60), p.z, low && b ? 1 + smoothstep(p.y, 60, 160) : 0); this.todo = [() => { this.paint(this.around, this.round); this.paint(this.soften, this.done, 0, [0, n, n, side]); this.ready(); light.uAround.value[0] = 1; }]; }
    }
    do this.todo.shift()?.(); while (force && this.todo.length); if (force && this.box && !this.seen) this.update(city, x, z, D, strong, camera, sky, ms, true);
  }
  /** Draw without disturbing the main picture. */
  paint(what, target, size, view, eye = this.eye, strip, keep) {
    const r = this.renderer, was = r.getRenderTarget(), clear = r.getClearAlpha(), colour = r.getClearColor(new THREE.Color()), auto = r.autoClear, shades = r.shadowMap.autoUpdate; r.setClearColor(0, 0); r.autoClear = r.shadowMap.autoUpdate = false; if (size && what.uniforms) what.uniforms.uSize.value = size; if (view) target.viewport.set(...view); else target.viewport.set(0, 0, target.width, target.height);
    target.scissorTest = !!strip; if (strip) target.scissor.set(...strip); r.setRenderTarget(target); if (target.depthBuffer && !keep) r.clear(); for (const w of [what].flat()) r.render(w, eye); r.setRenderTarget(was); r.setClearColor(colour, clear); r.autoClear = auto; r.shadowMap.autoUpdate = shades;
  }
  heights(city, cx, cz, size) {
    const a = this.above; a.left = a.bottom = -size / 2; a.right = a.top = size / 2; a.position.set(cx, 800, cz); a.lookAt(cx, 0, cz); a.updateProjectionMatrix(); a.updateMatrixWorld(); city.object.updateMatrixWorld();
    this.leaves.uniforms.uSize.value = city.trees.size.value; const crowns = []; if (city.trees.object.visible) for (const c of city.trees.cells.values()) for (const p of c.parts) {
      if (Math.abs(p.x + 250 - cx) > size / 2 + 260 || Math.abs(p.y + 250 + cz) > size / 2 + 260 || !p.mesh.visible) continue; if (!p.crown) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', this.card); g.setIndex([0, 1, 2, 0, 2, 3]); for (const a of ['tree', 'crown']) g.setAttribute(a, p.mesh.geometry.attributes[a]); g.instanceCount = p.n; p.crown = new THREE.Mesh(g, this.leaves); p.crown.frustumCulled = false; p.crown.matrixAutoUpdate = false; }
      p.crown.matrixWorld.makeTranslation(p.mesh.position.x, 0, p.mesh.position.z); crowns.push(p.crown);
    }
    if (this.sky) return this.portions(city, cx, cz, size, crowns, a);
    city.above(cx, -cz, size, size / this.n); this.stage.children = [city.near, city.icons, city.tall]; this.crowns.children = crowns; this.paint([this.stage, this.crowns], this.high, 0, null, a); this.stage.children = []; this.crowns.children = [];
  }
  /** SKYSHARE: the same picture of heights, but for wide squares from simpler shapes and at most about 180,000 triangles a frame (350,000 for the small squares, which were drawn at once before); the rest follows in the next frames, before anything reads it. The main picture chooses again what it shows before each frame, so each portion asks the city anew. */
  portions(city, cx, cz, size, crowns, a, from = 0) {
    const step = size / this.n, count = g => (g.groups.length ? g.groups.reduce((n, q) => n + q.count, 0) : Number.isFinite(g.drawRange.count) ? g.drawRange.count : g.index?.count ?? g.attributes.position.count) / 3;
    city.above(cx, -cz, size, step, step > 6 ? 'big' : 'far', step > 12 ? 3 : step > 6 ? 2 : step > 3 ? 1 : 0); const all = []; for (const g of [city.near, city.icons, city.tall]) g.traverseVisible(m => { if (m.isMesh) all.push(m); });
    let to = from, sum = 0; while (to < all.length && (to === from || sum + count(all[to].geometry) < (step > 3 ? 180000 : 350000))) sum += count(all[to++].geometry);
    this.stage.children = all.slice(from, to); this.paint(this.stage, this.high, 0, null, a, null, from > 0); this.stage.children = [];
    this.todo.unshift(to < all.length ? () => this.portions(city, cx, cz, size, crowns, a, to) : () => this.crownsNext(crowns, a));
  }
  /** The trees' crowns last, as they are written over the roofs: two triangles each, at most about 180,000 a frame. */
  crownsNext(crowns, a, from = 0) {
    let to = from, sum = 0; while (to < crowns.length && (to === from || sum + crowns[to].geometry.instanceCount * 2 < 180000)) sum += crowns[to++].geometry.instanceCount * 2;
    this.crowns.children = crowns.slice(from, to); this.paint(this.crowns, this.high, 0, null, a, null, true); this.crowns.children = []; if (to < crowns.length) this.todo.unshift(() => this.crownsNext(crowns, a, to));
  }
  /** How thickly the trees stand around a place in the map's axes, 0 to 1: about a dozen within 28 metres close the roof of leaves over a street. */
  leafy(city, x, z) {
    let n = 0; if (city.trees.object.visible) for (const c of city.trees.cells.values()) for (const p of c.parts) {
      const u = x - p.mesh.position.x, v = z - p.mesh.position.z, a = p.mesh.geometry.attributes.tree.array; if (!p.mesh.visible || Math.abs(p.x + 250 - x) > 540 || Math.abs(p.y + 250 + z) > 540) continue; for (let i = 0; i < p.n * 4; i += 4) if ((a[i] - u) ** 2 + (a[i + 1] - v) ** 2 < 784) n++;
    }
    return Math.min(1, n / 12);
  }
  ready() { const { n, side } = this; if (this.sky) { light.uSky.value.sourceTexture = this.renderer.properties.get(this.share.texture).__webglTexture; light.uSkyAt.value.set([(this.size || 1000) / n, 1, .5 / n]); } light.uOpen.value.sourceTexture = this.renderer.properties.get(this.done.texture).__webglTexture; light.uAround.value.set([n / (n + side), side / n, .5 * (1 - 4 / side)], 1); }
}
