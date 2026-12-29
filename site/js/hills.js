// A trial of real hills, only with ?hills in the address, only on computers and only between Edgewater, the Bronx River, 96th Street and Yonkers. Without it none of this is loaded.
//
// The whole map goes on living in a flat world: places, shadows, what hides what, the camera, the mirror of the water. Only at the very end, when the graphics card
// works out where on the screen a corner lies, is it lifted by the height of the ground there, less the height of the ground one looks at. So the middle of the picture stays where it was.
// Two things make that work without touching a single one of the map's shaders:
//  - What stands: LIFT is put behind the last line of every vertex shader on its way to the graphics card. From the place on the screen it works out where in the world the corner is.
//  - What lies flat (streets, lawns, water, photos, shade): these are large pieces, painted one over the other. They are drawn first, flat as ever, into a picture of their own, and that is then laid over the ground: a net of
//    triangles that are small nearby and large far away.
import * as THREE from 'three';
import { light } from './light.js';
import { LEVEL } from './water.js';

const UNIT = 31, WIDER = 1.3, AROUND = 288, OUT = 260;   // the last of the graphics card's places for textures, which three.js never reaches; how much more than the screen the flat picture shows, for what a hill brings into view; the net
const HEIGHT = `
layout(std140) uniform Hills { vec4 hEye, hRight, hUp, hBack, hLens, hBox, hMore; }; uniform highp sampler2D hHeights;
float hillAt(vec2 w) { vec2 q = (vec2(w.x, -w.y) - hBox.xy) * hBox.zw, e = min(q, 1. - q); return e.x <= 0. || e.y <= 0. ? 0. : textureLod(hHeights, q, 0.).r * smoothstep(0., .04, e.x) * smoothstep(0., .04, e.y); }
`;
/** hMore: the height that counts as nothing, whether to lift, the third number of the lens, and whether houses stand level (1) or lean with the ground (0). */
const LIFT = house => `
  if (hMore.y > 0. && gl_Position.xyz != vec3(2.)) { vec4 g_ = gl_Position; vec3 v_ = vec3((g_.x - hLens.z * g_.w) / hLens.x, (g_.y - hLens.w * g_.w) / hLens.y, -g_.w), w_ = hEye.xyz + hRight.xyz * v_.x + hUp.xyz * v_.y + hBack.xyz * v_.z; float h_ = hillAt(w_.xz);
    ${house ? 'if (hMore.w > 0.) { float own_ = hillAt((modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz); h_ = position.y > .5 ? own_ : min(h_, own_); }' : ''}
    vec3 d_ = (h_ - hMore.x) * vec3(hRight.y, hUp.y, hBack.y); gl_Position += vec4(hLens.x * d_.x - hLens.z * d_.z, hLens.y * d_.y - hLens.w * d_.z, hMore.z * d_.z, -d_.z); }
`;

export class Hills {
  constructor(renderer, scene, level) {
    this.renderer = renderer; this.scene = scene; this.level = level; const gl = this.gl = renderer.getContext(); this.data = new Float32Array(28); this.on = false; this.zero = 0; this.triangles = 0;
    const source = gl.shaderSource.bind(gl), use = gl.useProgram.bind(gl), known = new WeakSet();
    gl.shaderSource = (s, text) => source(s, this.lifted(text));
    gl.useProgram = p => { use(p); if (p && !known.has(p)) { known.add(p); const at = gl.getUniformLocation(p, 'hHeights'); if (at) gl.uniform1i(at, UNIT); } };
    this.block = gl.createBuffer(); gl.bindBuffer(gl.UNIFORM_BUFFER, this.block); gl.bufferData(gl.UNIFORM_BUFFER, 112, gl.DYNAMIC_DRAW); gl.bindBufferBase(gl.UNIFORM_BUFFER, 0, this.block);
    const { shadowMap } = renderer, shade = shadowMap.render.bind(shadowMap); shadowMap.render = (lights, scene, camera) => { const { mask } = camera.layers, was = this.on; camera.layers.mask = -1; this.say(false); shade(lights, scene, camera); camera.layers.mask = mask; this.say(was); };   // shadows belong to the flat world
    this.net();
  }
  lifted(text) {
    if (!text.includes('gl_Position') || text.includes('hillAt(') || text.includes('gl_Position.w * .999;')) return text;   // the sky stays where it is
    const main = text.search(/void\s+main\s*\(/), end = text.lastIndexOf('}'); return text.slice(0, main) + HEIGHT + text.slice(main, end) + LIFT(/attribute vec4 wall, look/.test(text) && /attribute vec2 spot/.test(text)) + text.slice(end);
  }
  async load(url) {
    const all = new Uint8Array(await fetch(url).then(r => { if (!r.ok) throw new Error(url); return r.arrayBuffer(); })), cut = all.indexOf(10), [x, y, step, w, h] = JSON.parse(new TextDecoder().decode(all.subarray(0, cut)));
    const d = new Uint8Array(await new Response(new Blob([all.subarray(cut + 1)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()), n = w * h, a = this.heights = new Float32Array(n);
    for (let j = 0, i = 0; j < h; j++) for (let k = 0; k < w; k++, i++) { const v = (d[i] | d[n + i] << 8) << 16 >> 16; a[i] = v + (k ? a[i - 1] : j ? a[i - w] : 0); } for (let i = 0; i < n; i++) a[i] /= 4;
    Object.assign(this, { x: x - step / 2, y: y - step / 2, step, w, h }); const { gl } = this, t = this.texture = gl.createTexture(), half = new Uint16Array(n); for (let i = 0; i < n; i++) half[i] = THREE.DataUtils.toHalfFloat(a[i]);
    this.bound(() => { gl.bindTexture(gl.TEXTURE_2D, t); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
      const kept = [gl.UNPACK_FLIP_Y_WEBGL, gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, gl.UNPACK_ALIGNMENT].map(k => [k, gl.getParameter(k)]); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 2); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16F, w, h, 0, gl.RED, gl.HALF_FLOAT, half); for (const [k, v] of kept) gl.pixelStorei(k, v); });
    this.data.set([this.x, this.y, 1 / (w * step), 1 / (h * step)], 20); return this;
  }
  bound(what) { const { gl } = this, was = gl.getParameter(gl.ACTIVE_TEXTURE); gl.activeTexture(gl.TEXTURE0 + UNIT); what(); gl.activeTexture(was); }
  /** The height of the ground at a place of the map, the same as hillAt() above. */
  at(x, y) {
    if (!this.heights) return 0; const { w, h, step } = this, u = (x - this.x) / step - .5, v = (y - this.y) / step - .5; if (u < -.5 || v < -.5 || u > w - .5 || v > h - .5) return 0;
    const c = (i, n) => Math.max(0, Math.min(n - 1, i)), i = Math.floor(u), j = Math.floor(v), s = u - i, t = v - j, g = (i, j) => this.heights[c(j, h) * w + c(i, w)], edge = q => THREE.MathUtils.smoothstep(Math.min(q, 1 - q), 0, .04);
    return ((g(i, j) * (1 - s) + g(i + 1, j) * s) * (1 - t) + (g(i, j + 1) * (1 - s) + g(i + 1, j + 1) * s) * t) * edge((u + .5) / w) * edge((v + .5) / h);
  }
  /** By how much something on the ground at (x, y) shows higher than the flat world says. */
  lift(x, y) { return this.at(x, y) - this.zero; }
  /** The flat place that shows under a ray, for taps: the ray is followed until it meets the ground. Turns the ray so that it leads there in the flat world. */
  bend(ray) {
    const { origin: o, direction: d } = ray; let a = 0; const under = t => o.y + d.y * t < this.lift(o.x + d.x * t, -o.z - d.z * t);
    for (let t = 2; t < 6e4; t *= 1.02) { if (!under(t)) { a = t; continue; } let b = t; for (let k = 0; k < 20; k++) { const m = (a + b) / 2; if (under(m)) b = m; else a = m; } d.set(o.x + d.x * a, 0, o.z + d.z * a).sub(o).normalize(); return true; } return false;
  }
  say(on) { const { gl } = this; this.on = on; this.data[25] = on ? 1 : 0; gl.bindBuffer(gl.UNIFORM_BUFFER, this.block); gl.bufferSubData(gl.UNIFORM_BUFFER, 0, this.data); }
  /** The ground: a fan of triangles from the foot of the camera to the horizon. */
  net() {
    const P = new Float32Array((AROUND + 1) * (OUT + 1) * 3), I = new Uint32Array(AROUND * OUT * 6); let n = 0; for (let j = 0; j <= OUT; j++) for (let i = 0; i <= AROUND; i++) { P[n++] = i / AROUND * 2 - 1; P[n++] = j / OUT; n++; }
    n = 0; for (let j = 0; j < OUT; j++) for (let i = 0; i < AROUND; i++) { const a = j * (AROUND + 1) + i, b = a + AROUND + 1; I.set([a, a + 1, b, a + 1, b + 1, b], n); n += 6; } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setIndex(new THREE.BufferAttribute(I, 1));
    const u = this.uniforms = { uFlat: { value: null }, uFan: { value: new THREE.Vector4() }, uFlatLens: { value: new THREE.Matrix4() }, uSunWay: light.uSunWay, uAirSun: light.uAirSun, uShow: { value: 0 } };
    const m = this.ground = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: u, vertexShader: `${HEIGHT} uniform vec4 uFan; uniform mat4 uFlatLens; varying vec4 vFlat; varying vec3 vAt;
      void main() { float turn = uFan.x + position.x * uFan.y, far = uFan.z * exp(position.y * uFan.w); vec2 w = hEye.xz + vec2(cos(turn), sin(turn)) * far; float h = hillAt(w), low = ${LEVEL.toFixed(2)} * smoothstep(1., 0., h);
        vec3 p = vec3(w.x, low, w.y); vFlat = uFlatLens * vec4(p, 1.); vAt = vec3(w.x, h, w.y); p.y += h - hMore.x; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.);
        vec4 back = projectionMatrix * viewMatrix * vec4(p + (p - hEye.xyz) * min(.5 / max(distance(p, hEye.xyz), 1.) + .004, .2), 1.); gl_Position.z = back.z / back.w * gl_Position.w; }`,   // a little behind, so that what lies on the ground is not cut by it
      fragmentShader: `${HEIGHT} uniform sampler2D uFlat; uniform vec3 uSunWay; uniform vec4 uAirSun; uniform float uShow; varying vec4 vFlat; varying vec3 vAt;
      void main() { vec2 q = vFlat.xy / vFlat.w * .5 + .5; vec3 c = texture2D(uFlat, clamp(q, .001, .999)).rgb; float s = 24.; vec3 n = normalize(vec3(hillAt(vAt.xz - vec2(s, 0.)) - hillAt(vAt.xz + vec2(s, 0.)), 2. * s, hillAt(vAt.xz - vec2(0., s)) - hillAt(vAt.xz + vec2(0., s))));
        float sun = max(uSunWay.y, .15), lit = clamp(dot(n, uSunWay) / sun, .35, 1.5); c *= pow(mix(1., lit, .6 * uAirSun.w), .45);   // slopes turned to the sun are brighter
        if (uShow > .5) c = vec3(vAt.y / 100., q); gl_FragColor = vec4(c, 1.); }` }));
    m.frustumCulled = false; m.renderOrder = -20; m.visible = false; this.scene.add(m);
  }
  /** Before anything is chosen for the picture. (x, y): the place looked at, D metres away. Gives a camera that sees a little more, for choosing: hills may bring things into view that would be just outside. */
  look(camera, x, y, D) {
    const e = camera.position, r = Math.min(400, D * .06); let z = 0; for (const [i, j] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) z += this.at(x + i * r, y + j * r) / 5; const own = this.at(e.x, -e.z), up = Math.max(z, own - Math.max(e.y - Math.min(e.y, 1.6 + D * .05), 0)); this.zero = up;
    const c = this.wide ||= camera.clone(); c.copy(camera); const more = 1 + Math.min(1, 70 / Math.max(D, 60)) * .8; c.projectionMatrix.elements[0] /= more; c.projectionMatrix.elements[5] /= more; c.projectionMatrixInverse.copy(c.projectionMatrix).invert(); c.updateMatrixWorld(); return c;
  }
  /** The picture: first what lies flat, then all else with the ground. */
  draw(camera) {
    const { renderer: r, scene, gl, data, uniforms: u, ground } = this; if (!this.texture) return r.render(scene, camera);
    const E = camera.matrixWorld.elements, L = camera.projectionMatrix.elements, e = camera.position; data.set([E[12], E[13], E[14], 0, E[0], E[1], E[2], 0, E[4], E[5], E[6], 0, E[8], E[9], E[10], 0, L[0], L[5], -L[8], -L[9]]); data[24] = this.zero; data[26] = L[10]; data[27] = this.level ? 1 : 0; gl.bindBufferBase(gl.UNIFORM_BUFFER, 0, this.block); this.bound(() => gl.bindTexture(gl.TEXTURE_2D, this.texture));
    const flat = [], chosen = []; const sort = o => { if (o.castShadow && o.geometry) chosen.push(o, o.visible, o.geometry.groups); if (!o.visible) return; if (o.isLight) o.layers.mask |= 2; else if (o.material && o.layers.mask) { const m = Array.isArray(o.material) ? o.material[0] : o.material; if (m.flat || m.depthTest === false && o.renderOrder < 0 && o.renderOrder > -39) flat.push(o, o.layers.mask); } for (const c of o.children) sort(c); }; for (const c of scene.children) sort(c);
    const lens = this.lens ||= camera.clone(); lens.copy(camera); lens.projectionMatrix.copy(camera.projectionMatrix); const Q = lens.projectionMatrix.elements; Q[0] /= WIDER; Q[5] /= WIDER; Q[8] /= WIDER; Q[9] /= WIDER; lens.projectionMatrixInverse.copy(lens.projectionMatrix).invert(); lens.layers.mask = 2; u.uFlatLens.value.multiplyMatrices(lens.projectionMatrix, camera.matrixWorldInverse);
    const size = r.getDrawingBufferSize(new THREE.Vector2()); if (!u.uFlat.value || u.uFlat.value.image.width !== size.x || u.uFlat.value.image.height !== size.y) { u.uFlat.value?.dispose(); const t = u.uFlat.value = new THREE.FramebufferTexture(size.x, size.y); t.minFilter = t.magFilter = THREE.LinearFilter; }
    for (let i = 0; i < flat.length; i += 2) flat[i].layers.mask = 2; const tiles = scene.matrixWorldAutoUpdate;
    this.say(false); r.render(scene, lens); this.triangles = r.info.render.triangles; this.calls = r.info.render.calls; r.copyFramebufferToTexture(u.uFlat.value);
    for (let i = 0; i < chosen.length; i += 3) { chosen[i].visible = chosen[i + 1]; chosen[i].geometry.groups = chosen[i + 2]; }   // the shadow map, drawn on the way, chooses other houses than the view
    this.fan(camera, e); ground.visible = true; ground.updateMatrixWorld(); scene.matrixWorldAutoUpdate = false; this.say(true); try { r.render(scene, camera); } finally { this.say(false); ground.visible = false; scene.matrixWorldAutoUpdate = tiles; for (let i = 0; i < flat.length; i += 2) flat[i].layers.mask = flat[i + 1]; }
    r.info.render.triangles += this.triangles; r.info.render.calls += this.calls;
  }
  /** Which part of the ground the net has to cover. */
  fan(camera, e) {
    const v = new THREE.Vector3(), d = camera.getWorldDirection(v).clone(), mid = Math.atan2(d.z, d.x); let half = 0, steep = 0; for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1], [0, -1], [0, 1]]) { v.set(x, y, .5).unproject(camera).sub(e).normalize(); steep = Math.max(steep, -Math.asin(v.y)); half = Math.max(half, Math.abs(Math.atan2(Math.sin(Math.atan2(v.z, v.x) - mid), Math.cos(Math.atan2(v.z, v.x) - mid)))); }
    const over = steep > 1.25 || -d.y > .97, near = over ? e.y * .03 : Math.max(e.y * .03, e.y / Math.tan(Math.min(steep + .12, 1.5)) * .35), far = camera.far * 2; this.uniforms.uFan.value.set(mid, over ? Math.PI : Math.min(Math.PI, half + .15), near, Math.log(far / near));
  }
}
