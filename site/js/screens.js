// The lit screens of Times Square, and large advertising signs all over the city: adverts for things that do not exist, on the real walls. All brands, shows and pictures are invented and drawn here in code.
// Where the screens hang and how large they are comes from tools/places/times.py (squares.json, `screens`), for the rest of the city from boards.mjs (`boards`).
//
// A screen shows three adverts in turn. Each is put together in the shader from a moving background, a picture and a name out of one sheet that is drawn when the first screen comes near,
// so that an advert fits a tower as well as a ribbon, and nothing has to be downloaded or written anew while it runs.
import * as THREE from 'three';
import { AIR, light } from './light.js';
import { floored, shared } from './railway.js';
import { made } from './maker.js';
import { sheet } from './sheets.js';
import { drawnOnce, handOver } from './unpack.js';
import { CitySigns, listed } from './city-signs.js';

const SHOW = `const float FITS[12] = float[12](3., 2., 12., 11., 4., 5., 6., 7., 8., 10., 14., 15.), ELSE[12] = float[12](0., 2., 1., 11., 4., 5., 6., 7., 8., 9., 13., 15.);   // which names suit a picture
  uniform sampler2D uSheet; uniform float uNow, uDay; varying vec2 vAt, vSize; varying vec3 vAbout, vRay; ${AIR}
  float die(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float smoke(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(die(i), die(i + vec2(1., 0.)), f.x), mix(die(i + vec2(0., 1.)), die(i + 1.), f.x), f.y); }
  float strip(float x, float every, float wide, float w) { float d = abs(x - floor(x / every + .5) * every); return clamp((wide * .5 - d) / w + .5, 0., 1.) * clamp(wide / w, 0., 1.); }
  vec3 hue(float h, float s, float v) { return v * mix(vec3(1.), clamp(abs(fract(h + vec3(1., .667, .333)) * 6. - 3.) - 1., 0., 1.), s); }
  /** A cell of the sheet; q runs from 0 to 1 over it, w is the width of a pixel in that measure. */
  vec4 cell(vec2 from, vec2 size, vec2 q, vec2 w) { if (q.x < 0. || q.x > 1. || q.y < 0. || q.y > 1.) return vec4(0.); return textureLod(uSheet, from + size * vec2(q.x, 1. - q.y), max(0., log2(max(w.x * size.x, w.y * size.y) * 2048.))); }
  /** One advert on a screen s metres large, at place p on it. */
  vec3 advert(float n, vec2 p, vec2 s, float t, float w) {
    vec4 h = fract(sin((n + 1.) * vec4(12.9898, 78.233, 37.719, 93.989)) * 43758.5453); float tint = h.x, wide = s.x / s.y; vec2 u = p / s; vec3 c; int way = int(h.y * 5.);
    vec3 deep = hue(tint, .86, .16 + .30 * h.z), strong = hue(tint + .06 + .10 * h.w, .84, .95), other = hue(tint + .5 + .2 * (h.z - .5), .70, 1.);
    vec2 q = p / min(s.x, s.y); float drift = smoke(q * 1.7 + vec2(t * .22, -t * .13)) * .65 + smoke(q * 4.1 - t * .3) * .35;
    if (way == 0) c = mix(deep, strong, smoothstep(.15, .95, u.y * .6 + drift * .6)); else if (way == 1) { float r = length(q - .5 * s / min(s.x, s.y)); c = mix(strong * 1.05, deep, smoothstep(.1, 1.1, r + .12 * sin(r * 14. - t * 2.2))); }
    else if (way == 2) { float b = fract((q.x + q.y) * 1.6 - t * .16), e = min(.5, w / min(s.x, s.y) * 4. + .01); c = mix(strong, other, smoothstep(.5 - e, .5 + e, b) - smoothstep(1. - e, 1., b)); }
    else if (way == 3) { c = mix(vec3(.93, .92, .89), strong, smoothstep(.55, .75, drift + .25 * (u.x - .5))); } else c = mix(deep * .4, other, pow(drift, 3.) * 1.6);
    // sparks that rise
    { vec2 g = q * 9. + vec2(sin(t * .3) * .6, -t * (.5 + h.z)), i = floor(g); float r = die(i + n); vec2 o = fract(g) - .5 - .3 * vec2(sin(r * 40.), cos(r * 17.)); c += vec3(1., .95, .85) * smoothstep(.10 * r + .02, .0, length(o)) * step(.72, r) * .5; }
    float pic = floor(h.w * 12.), other_ = step(.5, fract(h.z * 7.3)), name = wide > 6. ? floor(fract(h.z * 7.3) * 16.) : mix(FITS[int(pic)], ELSE[int(pic)], other_); vec4 a, b; float dark = way == 3 ? 1. : way == 2 ? step(.75, dot(strong, vec3(.3, .59, .11))) : 0.; vec3 ink = mix(vec3(1., .99, .96), deep * .5, dark);
    if (wide > 6.) {   // a ribbon: the name runs along it
      float high = s.y * .92, run = high * 4.; float x = p.x + t * 2.2, k = floor(x / (run * 1.25)); vec2 v = vec2((x - k * run * 1.25) / run, p.y / s.y); float which = mod(k * 5. + name, 16.); b = cell(vec2(mod(which, 4.) * .25, .75 + floor(which / 4.) * .0625), vec2(.25, .0625), vec2(v.x, (v.y - .04) / .92), vec2(w / run, w / high)); return mix(c * .55, vec3(1.), b.a);
    }
    float breathe = 1. + .035 * sin(t * .9 + n), size; vec2 mid, text; float room;
    if (wide > 1.25) { size = min(s.y * 1.02, s.x * .55); mid = vec2(s.x * (h.y > .5 ? .27 : .73), s.y * .5); room = min(s.x * .46, s.y * 1.9); text = vec2(s.x * (h.y > .5 ? .74 : .26), s.y * .5); } else { size = min(s.x * 1.02, s.y * .72); mid = vec2(s.x * .5, s.y * .60); room = s.x * .92; text = vec2(s.x * .5, s.y * .14); }
    size *= breathe; mid.y += .015 * s.y * sin(t * .7 + n * 2.); vec2 v = (p - mid) / size + .5; float glow_ = exp(-dot(v - .5, v - .5) * 5.); c += strong * .28 * glow_;
    { vec4 sh = cell(vec2(mod(pic, 4.), floor(pic / 4.)) * .25, vec2(.25), v + vec2(-.025, .03), vec2(max(w / size, .02))); c *= 1. - .35 * sh.a; } a = cell(vec2(mod(pic, 4.), floor(pic / 4.)) * .25, vec2(.25), v, vec2(w / size)); c = mix(c, a.rgb / max(a.a, .02), a.a);
    float in_ = smoothstep(.2, 1.1, fract(t / 7.) * 7.); vec2 z = (p - text - vec2((1. - in_) * room * .2, 0.)) / vec2(room, room * .25) + .5; b = cell(vec2(mod(name, 4.) * .25, .75 + floor(name / 4.) * .0625), vec2(.25, .0625), z, vec2(w / room, w / room * 4.)); vec4 bs = cell(vec2(mod(name, 4.) * .25, .75 + floor(name / 4.) * .0625), vec2(.25, .0625), z + vec2(-.004, .02), vec2(w / room + .006)); c *= 1. - .45 * bs.a * in_ * (1. - dark); return mix(c, ink, b.a * in_);
  }
  /** The sign of a shop or a filling station: one to three plain panels above each other, each with a name. */
  vec3 panels(float n, vec2 p, vec2 s, float w) {
    float rows = s.y > .78 * s.x ? 3. : s.y > .48 * s.x ? 2. : 1., high = s.y / rows, k = floor(p.y / high), v = p.y - k * high; vec4 h = fract(sin((n * 3. + k + 1.) * vec4(12.9898, 78.233, 37.719, 93.989)) * 43758.5453);
    float tint = h.x < .34 ? .0 : h.x < .58 ? .60 : h.x < .70 ? .36 : h.x < .82 ? .13 : .07; bool pale = h.y < .40, night = h.y > .88; vec3 strong = hue(tint, .84, tint == .13 ? .86 : .62), back = pale ? vec3(.86, .86, .83) : night ? vec3(.07, .075, .085) : strong, ink = pale ? strong * .9 : tint == .13 && !night ? vec3(.09) : vec3(.93);
    float room = min(s.x * .84, high * 2.9), name = floor(h.z * 16.); vec2 z = (vec2(p.x, v) - vec2(s.x, high) * .5) / vec2(room, room * .25) + .5; vec4 b = cell(vec2(mod(name, 4.) * .25, .75 + floor(name / 4.) * .0625), vec2(.25, .0625), z, vec2(w / room, w / room * 4.));
    vec3 c = mix(back, ink, b.a); float line = min(min(v, high - v), min(p.x, s.x - p.x)); return mix(vec3(.16, .165, .17), c, smoothstep(.03, .03 + max(w, .01), line));
  }`;

/** The shape of a list of screens, around the middle of them all: [x, y, x, y, foot, top, kind, seed] on the map, the first end on the left of someone looking at the screen. Kind 0 has a frame, 1 has none, 2 is printed and hangs still.
 *  For one picture that runs round a corner follow where on it this piece begins, and its whole length. Boards on a roof have the height of that roof as an eleventh number and stand on legs. */
function hung(rows, thick) {
  const P = [], A = [], S = [], B = [], I = []; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const [a, b, c, d] of rows) { x0 = Math.min(x0, a, c); x1 = Math.max(x1, a, c); y0 = Math.min(y0, b, d); y1 = Math.max(y1, b, d); } const mx = Math.round((x0 + x1) / 2), my = Math.round((y0 + y1) / 2);
  const quad = (p, at, size, about) => { const n = P.length / 3; for (const [x, y, z] of p) P.push(x - mx, z, -(y - my)); for (const v of at) A.push(...v); for (let i = 0; i < 4; i++) { S.push(...size); B.push(...about); } I.push(n, n + 1, n + 2, n, n + 2, n + 3); }, none = [[0, 0], [0, 0], [0, 0], [0, 0]];
  for (const [ax, ay, bx, by, low, high, kind, seed, from = 0, whole, roof] of rows) {
    const w = Math.hypot(bx - ax, by - ay), h = high - low, ux = (bx - ax) / w, uy = (by - ay) / w, nx = uy, ny = -ux, deep = kind === 2 ? .3 : thick, rim = kind === 1 ? 0 : .22, W = whole || w, f = [seed, kind, 1]; const at = (u, v, o) => [ax + ux * u + nx * o, ay + uy * u + ny * o, low + v];
    quad([at(0, 0, 0), at(w, 0, 0), at(w, h, 0), at(0, h, 0)], [[from, 0], [from + w, 0], [from + w, h], [from, h]], [W, h], [seed, kind, 0]);
    for (const [u, U, v, V] of rim ? [[-rim, w + rim, h, h + rim], [-rim, w + rim, -rim, 0], [-rim, 0, 0, h], [w, w + rim, 0, h]] : []) quad([at(u, v, .06), at(U, v, .06), at(U, V, .06), at(u, V, .06)], none, [1, 1], f);
    /** Four sides of a box from u to U along the board, v to V up and o to O outwards; a board has a lid, a floor and a back too. */
    const box = (u, U, v, V, o, O, all) => { quad([at(u, v, o), at(u, v, O), at(u, V, O), at(u, V, o)], none, [1, 1], f); quad([at(U, v, O), at(U, v, o), at(U, V, o), at(U, V, O)], none, [1, 1], f); quad([at(U, v, o), at(u, v, o), at(u, V, o), at(U, V, o)], all ? [[0, 0], [U - u, 0], [U - u, V - v], [0, V - v]] : none, [1, 1], all && kind !== 2 && w > 2 ? [seed, kind, 2] : f); if (all) { quad([at(u, V, O), at(U, V, O), at(U, V, o), at(u, V, o)], none, [1, 1], f); quad([at(u, v, o), at(U, v, o), at(U, v, O), at(u, v, O)], none, [1, 1], f); } else quad([at(u, v, O), at(U, v, O), at(U, V, O), at(u, V, O)], none, [1, 1], f); };
    box(-rim, w + rim, -rim, h + rim, -deep, .06, true);
    if (roof) for (let n = Math.max(2, Math.round(w / 3.5)), i = 0; i < n; i++) { const u = w * (i + .5) / n; box(u - .09, u + .09, roof - low - .3, h * .8, -.55, -.35); box(u - .07, u + .07, roof - low - .3, .3, -2.3, -2.15); }
  }
  const g = new THREE.BufferGeometry(); for (const [k, v, n] of [['position', P, 3], ['at', A, 2], ['size', S, 2], ['about', B, 3]]) g.setAttribute(k, new THREE.Float32BufferAttribute(v, n)); g.setIndex(I); g.computeBoundingSphere(); return { g, x: mx, y: my, box: [x0, y0, x1, y1] };
}

export class Screens {
  /** rows: the screens of Times Square, as in hung(). */
  constructor(rows, small) {
    this.object = new THREE.Group(); this.small = small; const { g, x, y, box } = hung(rows, 1.35); this.x = x; this.y = y;
    this.now = { value: 0 }; this.map = { value: null }; const uniforms = this.uniforms = { uNow: this.now, uSheet: this.map, uDay: shared.uDay, uAir: shared.uAir, uAirSun: shared.uAirSun, uSunWay: shared.uSunWay, uAirFrom: shared.uAirFrom, uFilm: light.uFilm, uFrame: light.uFrame };
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms, vertexShader: `attribute vec2 at, size; attribute vec3 about; varying vec2 vAt, vSize; varying vec3 vAbout, vRay; void main() { vAt = at; vSize = size; vAbout = about; vec4 p = modelMatrix * vec4(position, 1.); vRay = p.xyz - cameraPosition; gl_Position = projectionMatrix * viewMatrix * p; }`,
      fragmentShader: `${SHOW} void main() {
        vec3 c; bool print = vAbout.y > 1.5; float id = floor(vAbout.x + .5), w = max(length(dFdx(vAt)), length(dFdy(vAt))) * .8;   // rounded: a varying is never quite whole, and the dice below would fall differently in every pixel
        if (vAbout.z > .5 && vAbout.z < 1.5) c = vec3(.012, .013, .015) * (1. + 4. * uDay);
        else if (vAbout.z > 2.5) { vec3 n = normalize(cross(dFdx(vRay), dFdy(vRay))); c = vec3(.30, .305, .31) * (.7 + .5 * fract(vAbout.x * .37)) * mix(.12, .34 + .22 * n.y + .62 * max(dot(n, uSunWay), 0.), uDay); }   // posts and struts
        else if (vAbout.z > .5) {   // the back of a screen: cabinets in a frame of steel, and a gangway for every other row of them
          vec3 n = normalize(cross(dFdx(vRay), dFdy(vRay))); vec2 i = floor(vAt / 1.92); float post = strip(vAt.x, 1.92, .12, w), beam = strip(vAt.y, 1.92, .10, w), way = strip(vAt.y - 1.92, 3.84, .20, w), up = fract(vAt.y / 3.84 - .5);
          c = vec3(.066, .069, .074) * (.72 + .56 * die(i + vAbout.x)); c = mix(c, vec3(.19, .195, .20), max(post, beam) * .85); c = mix(c, vec3(.30, .30, .29), way) * (1. - .38 * smoothstep(.62, .97, up) * (1. - way)); c *= mix(.16, .62 + .60 * max(dot(n, uSunWay), 0.), uDay);
        }
        else if (vAbout.y > 2.5) {   // the sign of a shop on its posts, lit from inside at night
          vec3 n = normalize(cross(dFdx(vRay), dFdy(vRay))); c = film(panels(id, vAt, vSize, w) * mix(.82, .40 + .62 * max(dot(n, uSunWay), 0.), uDay));
        }
        else if (print) {   // paper or cloth: the sun lights it by day, a row of lamps along its foot at night
          vec3 n = normalize(cross(dFdx(vRay), dFdy(vRay))); vec2 e = min(vAt, vSize - vAt); c = advert(id * 3., vAt, vSize, 3. + id * 7., w); c = mix(vec3(.80, .79, .76), c, smoothstep(.10, .10 + max(w, .01), min(e.x, e.y))) * .82;
          c *= mix((.20 + .42 * exp(-vAt.y * .22)) * vec3(1., .93, .80), vec3(.40 + .62 * max(dot(n, uSunWay), 0.)), uDay); c = film(c);
        }
        else {
          float t = uNow + id * 1.37, turn = floor(t / 7.), part = fract(t / 7.) * 7., k = smoothstep(0., .55, part); vec2 p = vAt; float now = mod(turn, 3.) + id * 3., was = mod(turn - 1., 3.) + id * 3.; bool ribbon = vSize.x > vSize.y * 6.;
          if (ribbon) c = advert(id * 3., p, vSize, t, w); else { bool slide = mod(id, 2.) < 1.; float edge = slide ? p.x / vSize.x : 1. - p.y / vSize.y; c = advert(edge < k ? now : was, p, vSize, edge < k ? t : t, w); }
          vec2 d = vAt / .045; float near = 1. - smoothstep(.25, .55, w / .045); if (near > 0.) c *= mix(1., 1.35 * smoothstep(.50, .22, length(fract(d) - .5)), near * .8);   // single lamps, from close by
          { vec2 b = abs(fract(vAt / 1.92) - .5) * 1.92; c *= 1. - .10 * smoothstep(.945, .96, max(b.x, b.y)) * (1. - smoothstep(.02, .08, w)); }   // it is made of panels
          c = c * c * (3. - 2. * min(c, vec3(1.))) * .55 + c * .45; c = max(c, 0.) * mix(1.35, .95, uDay) + .03 * uDay;
        }
        gl_FragColor = vec4(aired(c, vRay), 1.);
        #include <colorspace_fragment>
      }` })); m.position.set(x, 0, -y); this.object.add(m); this.mesh = m; this.glow(rows, ...box).catch(e => console.warn('No light from the screens', e));
  }
  /** Signs all over the city. */
  hang(boards) { const b = hung(boards, .4), all = this.boards = new THREE.Mesh(b.g, this.mesh.material); all.position.set(b.x, 0, -b.y); this.object.add(all); if (!this.small) listed().then(v => { this.city = new CitySigns(this.mesh.material, v.boards); this.object.add(this.city.object); this.changed = true; }).catch(e => console.warn('The city\'s signs did not load', e)); }
  /** The light the screens throw on the ground; it brightens what is there. */
  async glow(rows, ...box) {
    const { data, n, m, box: [x0, y0, x1, y1] } = await made('glow', rows, ...box);
    const t = new THREE.DataTexture(data, n, m); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; const g = new THREE.PlaneGeometry(x1 - x0, y1 - y0).rotateX(-Math.PI / 2);
    const mesh = this.pool = new THREE.Mesh(g, floored(new THREE.ShaderMaterial({ transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.DstColorFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { uMap: { value: t }, uDay: shared.uDay, uNow: this.now }, vertexShader: `varying vec2 vAt; void main() { vAt = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`, fragmentShader: `uniform sampler2D uMap; uniform float uDay, uNow; varying vec2 vAt; void main() { vec3 c = texture2D(uMap, vec2(vAt.x, vAt.y)).rgb; float dark = 1. - uDay; gl_FragColor = vec4(c * (.05 + 1.5 * dark * dark * dark) * (.93 + .07 * sin(uNow * 1.3 + vAt.y * 9.)), 1.); }` }))); mesh.position.set((x0 + x1) / 2, 0, -(y0 + y1) / 2); mesh.renderOrder = -9; this.object.add(mesh);
    // Multiplying leaves black asphalt black: a second, adding layer puts the screens' colour on it at night (job 231).
    const add = this.shine = new THREE.Mesh(g, floored(new THREE.ShaderMaterial({ transparent: true, blending: THREE.AdditiveBlending, uniforms: mesh.material.uniforms, vertexShader: mesh.material.vertexShader.replace(/ gl_Position\.z = [^}]*\}$/, ' }'), fragmentShader: `uniform sampler2D uMap; uniform float uDay, uNow; varying vec2 vAt; void main() { vec3 c = texture2D(uMap, vAt).rgb; float f = .5 + .5 * sin(uNow * .35), s = .5 + .5 * sin(uNow * .23 + 2.); vec3 tint = mix(vec3(1., .55, .85), vec3(.55, .8, 1.), f) * (.8 + .2 * s); gl_FragColor = vec4(c * tint * .22 * (1. - uDay) * (.93 + .07 * sin(uNow * 1.3 + vAt.y * 9.)), 1.); }` }))); add.position.copy(mesh.position); add.renderOrder = -8.9; this.object.add(add);
  }
  /** Draws the sheet, on phones and in older browsers on the page itself. */
  async draw(side) {
    const own = () => { const c = document.createElement('canvas'); c.width = c.height = side; sheet(c); return Object.assign(new THREE.CanvasTexture(c), { flipY: false }); }, dress = t => { t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; return t; };
    if (this.small || !self.OffscreenCanvas) { this.map.value = drawnOnce(dress(own())); return; } this.map.value = dress(await made('adverts', side).then(d => handOver(new THREE.DataTexture(d, side, side)), own)); this.changed = true;
  }
  update(camera, on, ms) {
    const h = camera.position.y, d = Math.hypot(camera.position.x - this.x, camera.position.z + this.y), here = d < 9000, all = !!this.boards && h < (this.small ? 700 : 2600); this.object.visible = on && (here || all); if (!this.object.visible) return;
    this.now.value = ms / 1000 % 4200; if (!this.asked && (d < 7000 || all)) { this.asked = true; this.draw(this.small ? 1024 : 2048); } const lit = !!this.map.value; this.mesh.visible = lit && here; if (this.pool) this.pool.visible = d < 2500 && h < 1500; if (this.shine) this.shine.visible = this.pool.visible; if (this.boards) this.boards.visible = lit && all; if (this.city) { this.city.object.visible = lit && all; if (lit && all) this.city.update(camera.position); }
  }
}
