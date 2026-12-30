// A finer picture when the camera rests, as a photograph has it: every picture is then taken with the camera shifted by a part of a pixel, and all of them are added up. Edges, windows and leaves far away stop being stairs and dots. While anything moves the camera nothing here runs, and phones never load it.
//
// What moves by itself (trains, cars, people, boats) must stay out of the sum, or it would leave a smear. Such materials are given to goes() of picture.js. While the camera rests they write a 0 into the picture's fourth number, its alpha, which nobody sees; there the newest picture is shown. Everything else that changes, a shadow passing or a house arriving, is noticed by its colour: a sum that no longer lies between the colours now found around it is given up.
import * as THREE from 'three';
import { moving } from './picture.js';
import { light } from './light.js';

const NONE = [0, 0], PLACES = 32, MOST = 64, WAIT = 250;   // different shifts; how many pictures count at most; milliseconds of rest before it starts
const halton = (i, base) => { let f = 1, r = 0; for (; i > 0; i = Math.floor(i / base)) { f /= base; r += f * (i % base); } return r; };
const SHIFTS = Array.from({ length: PLACES }, (_, i) => i ? [halton(i, 2) - .5, halton(i, 3) - .5].map(v => v * .9) : [0, 0]);   // the first is not shifted, so nothing jumps when it starts
const quad = (uniforms, fragmentShader) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, blending: THREE.NoBlending, uniforms, vertexShader: 'in vec3 position; void main() { gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader });
export class Finer {
  constructor(renderer) {
    const gl = renderer.getContext(); Object.assign(this, { renderer, count: 0, since: 0, on: false, trial: false, slow: false, late: 0, used: 0, was: new Float64Array(35) });
    this.able = !!gl.getContextAttributes()?.alpha && (renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float'));
    // Light is added up, not the numbers of the screen, or small lamps and windows at night would fade: hence the squares and the roots. `about` holds, for every pixel, how bright it was on average and how much that went up and down with the shifts.
    this.add = quad({ uNow: { value: null }, uOld: { value: null }, uAbout: { value: null }, uFresh: { value: 1 } }, `precision highp float; uniform highp sampler2D uNow, uOld, uAbout; uniform float uFresh; layout(location = 0) out vec4 sum; layout(location = 1) out vec4 about;
      float bright(vec3 c) { return dot(c, vec3(.33, .45, .22)); }
      void main() {
        ivec2 p = ivec2(gl_FragCoord.xy), end = textureSize(uNow, 0) - 1; vec4 now = texelFetch(uNow, p, 0), old = texelFetch(uOld, p, 0); vec2 was = texelFetch(uAbout, p, 0).rg; about = vec4(0.);
        if (now.a < .99) {   // something on the move: half of the last picture, as far as its colour is still found here, calms the edges of leaves and leaves no trail
          vec3 low = now.rgb, top = low; for (int i = 0; i < 9; i++) if (i != 4) { vec3 c = texelFetch(uNow, clamp(p + ivec2(i % 3 - 1, i / 3 - 1), ivec2(0), end), 0).rgb; low = min(low, c); top = max(top, c); }
          sum = vec4(uFresh > .5 ? now.rgb * now.rgb : mix(clamp(old.rgb, low * low, top * top), now.rgb * now.rgb, now.a > .88 ? 1. : .5), 0.); return;   // rain writes .9, not 0: its drops are too thin to be halved
        }
        float own = bright(now.rgb), low = own, top = own, n = uFresh > .5 ? 0. : old.a; for (int i = 0; i < 9; i++) if (i != 4) { float b = bright(texelFetch(uNow, clamp(p + ivec2(i % 3 - 1, i / 3 - 1), ivec2(0), end), 0).rgb); low = min(low, b); top = max(top, b); }
        float far = max(low - was.x, was.x - top) - 1.4 * sqrt(max(was.y - was.x * was.x, 0.)); if (far > .02) n *= mix(.8, .25, smoothstep(.02, .14, far));   // what goes up and down by itself, as a window smaller than a pixel does, is no news
        n = min(n + 1., ${MOST}.); float k = 1. / n; sum = vec4(n < 1.5 ? now.rgb * now.rgb : mix(old.rgb, now.rgb * now.rgb, k), n); about.rg = mix(was, vec2(own, own * own), k);
      }`);
    this.show = quad({ uSum: { value: null }, uCount: { value: 0 } }, `precision highp float; uniform highp sampler2D uSum; uniform float uCount; out vec4 seen;
      void main() {
        ivec2 p = ivec2(gl_FragCoord.xy), end = textureSize(uSum, 0) - 1; vec4 c = texelFetch(uSum, p, 0); vec3 light = c.rgb, low = sqrt(light), top = low, all = vec3(0.); c.rgb = low; float n = c.a, many = 1.;
        for (int i = 0; i < 9; i++) if (i != 4) { vec4 q = texelFetch(uSum, clamp(p + ivec2(i % 3 - 1, i / 3 - 1), ivec2(0), end), 0); if (q.a > .5) { light += q.rgb; many++; } if (i % 2 == 1) { q.rgb = sqrt(q.rgb); low = min(low, q.rgb); top = max(top, q.rgb); all += q.rgb; n = min(n, q.a); } }
        vec3 fine = clamp(c.rgb + .55 * smoothstep(1., 12., n) * (c.rgb - all * .25), low - .02, top + .02);   // adding up softens a little, this takes it back
        float young = step(.5, c.a) * (1. - smoothstep(3., 12., c.a)) * smoothstep(1.2, 2.5, uCount / max(c.a, 1.));   // where somebody has just walked past, few pictures are added up yet: their grain is spread over the neighbours
        seen = vec4(mix(fine, sqrt(light / many), young), 1.);
      }`);
    this.scene = new THREE.Scene(); this.eye = new THREE.Camera(); this.sheet = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.sheet.frustumCulled = false; this.scene.add(this.sheet); this.scene.matrixWorldAutoUpdate = false;
  }
  /** Lets go of the memory. */
  drop() { this.now?.dispose(); this.sums?.forEach(t => t.dispose()); this.now = this.sums = null; this.count = 0; }
  /** Before drawing. `may`: whether the look is one that gets this; `ms` the time; `D` how far away the camera is; `force`: a single picture is wanted, all at once, so nothing is added up (unless `trial` is set, for test pictures). Shifts the camera's picture if it is at rest. */
  before(camera, may, ms, force, D) {
    const { was } = this, canvas = this.renderer.domElement, a = camera.matrixWorld.elements, b = camera.projectionMatrix.elements, room = .05 / (b[5] * canvas.height); let same = was[32] === canvas.width && was[33] === canvas.height;   // after a flight the camera glides on for a second or two, in the end by less than a fortieth of a pixel each time: that counts as rest
    for (let i = 0; i < 16; i++) { if (Math.abs(was[i] - a[i]) > (i > 11 ? room * D : room) || i % 4 < 2 && Math.abs(was[i + 16] - b[i]) > room) same = false; was[i] = a[i]; was[i + 16] = b[i]; } was[32] = canvas.width; was[33] = canvas.height;
    if (!same) this.since = ms; this.on = this.able && may && (this.trial || !this.slow && !force && same && ms - this.since > WAIT); if (!same || !this.on) this.count = 0;
    if (this.on && !this.trial) { this.late = this.count && ms - this.used > 110 ? this.late + 1 : 0; if (this.late > 8) { this.slow = true; this.on = false; this.count = 0; } }   // where nine such pictures in a row take that long, this device is spared from now on
    if (!this.on) { if (this.sums && ms - this.since > 0 && ms - this.used > 20000) this.drop(); return; }
    this.used = ms; this.kept = [b[8], b[9]]; const n = this.count, [now, flat] = [n, n && n * 11 + 3].map(k => { const [x, y] = SHIFTS[k % PLACES]; return [2 * x / canvas.width, 2 * y / canvas.height]; }); b[8] += now[0]; b[9] += now[1]; this.flat = flat; this.back = now; this.D = D; this.mark(false);   // flat: for the picture of the flat things that hills.js lays over the ground
  }
  /** Things on the move leave their mark from now on, or no longer. */
  mark(on) {
    const back = this.on ? this.back : NONE; light.uStill.value.set(back); for (const { m, within, still, thin } of moving) { const goes = this.on && this.D < within; m.blendDstAlpha = on && goes ? thin ? THREE.ConstantAlphaFactor : THREE.ZeroFactor : THREE.OneFactor; still?.value.set(goes ? back : NONE); }
  }
  /** After drawing: adds the picture to the sum and shows that instead. */
  after(camera) {
    if (!this.on) return; this.on = false; this.mark(false); this.on = true; const b = camera.projectionMatrix.elements; [b[8], b[9]] = this.kept;
    const r = this.renderer, w = this.was[32], h = this.was[33], { calls, triangles } = r.info.render, auto = r.autoClear, info = r.info.autoReset;
    if (this.now?.image.width !== w || this.now.image.height !== h) { this.drop(); this.now = new THREE.FramebufferTexture(w, h); this.sums = [0, 1].map(() => { const t = new THREE.WebGLRenderTarget(w, h, { count: 2, type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); t.textures[1].format = THREE.RGFormat; return t; }); }
    r.copyFramebufferToTexture(this.now); r.autoClear = false; r.info.autoReset = false; const [old, sum] = this.sums; this.sums.reverse();
    Object.assign(this.add.uniforms, { uNow: { value: this.now }, uOld: { value: old.textures[0] }, uAbout: { value: old.textures[1] }, uFresh: { value: this.count ? 0 : 1 } }); this.sheet.material = this.add; r.setRenderTarget(sum); r.render(this.scene, this.eye);
    this.show.uniforms.uSum.value = sum.textures[0]; this.show.uniforms.uCount.value = this.count + 1; this.sheet.material = this.show; r.setRenderTarget(null); r.render(this.scene, this.eye); this.count++;
    r.autoClear = auto; r.info.autoReset = info; Object.assign(r.info.render, { calls, triangles });
  }
}
