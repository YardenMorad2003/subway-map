// Real hills, only with ?hills in the address and only on computers: the city on a grid of 20 m, its suburbs on one of 160 m (tools/hills/heights.py). Without it none of this is loaded.
//
// The whole map goes on living in a flat world: places, shadows, what hides what, the camera, the mirror of the water. Only at the very end, when the graphics card
// works out where on the screen a corner lies, is it lifted by the height of the ground there, less the height of the ground one looks at. So the middle of the picture stays where it was.
// Two things make that work without touching a single one of the map's shaders:
//  - What stands: LIFT is put behind the last line of every vertex shader on its way to the graphics card. From the place on the screen it works out where in the world the corner is.
//    Great bridges, which are as high above the sea as they really are, say SPAN and stay level.
//  - What lies flat (streets, lawns, water, photos, shade): these are large pieces, painted one over the other. They are drawn first, flat as ever, into a picture of their own, and that is then laid over the ground: a net of
//    triangles that are small nearby and large far away.
import * as THREE from 'three';
import { light } from './light.js';
import { LEVEL } from './water.js';

const UNIT = 31, AROUND = 224, OUT = 200;   // the last of the graphics card's places for textures, which three.js never reaches; the net
const HEIGHT = `
layout(std140) uniform Hills { vec4 hEye, hRight, hUp, hBack, hLens, hBox, hMore, hWide, hPad; }; uniform highp sampler2D hHeights, hAround, hPads;
float hillAt(vec2 w, bool span) { vec2 p = vec2(w.x, -w.y), q = (p - hBox.xy) * hBox.zw, e = min(q, 1. - q), both = vec2(1., span ? 1. : 0.); float near = e.x <= 0. || e.y <= 0. ? 0. : smoothstep(0., .04, e.x) * smoothstep(0., .04, e.y), h = 0.;   // the city's fine grid, and around it the coarse one of the suburbs
  if (near < 1.) { vec2 r = (p - hWide.xy) * hWide.zw, f = min(r, 1. - r); if (f.x > 0. && f.y > 0.) h = dot(textureLod(hAround, r, 0.).rg, both) * smoothstep(0., .04, f.x) * smoothstep(0., .04, f.y); }
  return near > 0. ? mix(h, dot(textureLod(hHeights, q, 0.).rg, both), near) : h; }
float hillAt(vec2 w) { return hillAt(w, false); }
vec2 padAt(vec2 w) { vec2 q = (w - hPad.xy) * hPad.z, e = min(q, 1. - q); if (hPad.w <= 0. || e.x <= 0. || e.y <= 0.) return vec2(0.); vec2 t = textureLod(hPads, q, 0.).rg; return vec2(t.r, t.g * smoothstep(0., .12, min(e.x, e.y))); }   // the level a house stands on, and how much it counts here
`;
/** hMore: the height that counts as nothing, whether to lift, the third number of the lens.
 *  A house stands level, as a whole, at the height of the ground at its `spot`; where the ground is lower than that, the feet of its walls reach down to it, and where it is higher, the ground covers them.
 *  What belongs to a house but knows nothing of it (things on roofs, shops, signs, stoops: ON_HOUSE) asks the picture of levels, see pads(). Further out than that picture reaches these lean with the ground, as all else does that stands on it. */
const KINDS = {
  ground: 'float h_ = hillAt(w_.xz, false);', span: 'float h_ = hillAt(w_.xz, true);',
  wall: 'float h_ = hillAt((modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz, false); if (position.y <= .01) h_ = min(h_, hillAt(w_.xz, false));',
  house: 'float h_ = hillAt(w_.xz, false); vec2 p_ = padAt(w_.xz); if (p_.y > 0.) h_ = mix(h_, w_.y <= .06 ? min(p_.x, h_) : p_.x, p_.y);',
  place: 'float h_ = hillAt(w_.xz, false); if (more.y >= 512.) { float o_ = hillAt((modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz, false); h_ = position.y <= .01 ? min(h_, o_) : o_; }',   // places.js: a part marked level (a terrace, a house in a park) stands as a whole on the ground at its middle, its feet reach down
};
const LIFT = kind => `
  if (hMore.y > 0. && gl_Position.xyz != vec3(2.)) { vec4 g_ = gl_Position; vec3 v_ = vec3((g_.x - hLens.z * g_.w) / hLens.x, (g_.y - hLens.w * g_.w) / hLens.y, -g_.w), w_ = hEye.xyz + hRight.xyz * v_.x + hUp.xyz * v_.y + hBack.xyz * v_.z; ${KINDS[kind]}
    vec3 d_ = (h_ - hMore.x) * vec3(hRight.y, hUp.y, hBack.y); gl_Position += vec4(hLens.x * d_.x - hLens.z * d_.z, hLens.y * d_.y - hLens.w * d_.z, hMore.z * d_.z, -d_.z); }
`;
const WALL = /attribute vec4 wall, look;\s*attribute vec2 spot;/, SIDE = 2048;   // how the programs for walls are known; corners of the picture of levels

export class Hills {
  constructor(renderer, scene) {
    this.renderer = renderer; this.scene = scene; const gl = this.gl = renderer.getContext(); this.data = new Float32Array(36); this.on = false; this.zero = 0; this.triangles = 0;
    const source = gl.shaderSource.bind(gl), use = gl.useProgram.bind(gl), known = new WeakSet();
    gl.shaderSource = (s, text) => source(s, this.lifted(text));
    gl.useProgram = p => { use(p); if (p && !known.has(p)) { known.add(p); ['hHeights', 'hAround', 'hPads'].forEach((name, k) => { const at = gl.getUniformLocation(p, name); if (at) gl.uniform1i(at, UNIT - k); }); } };
    this.block = gl.createBuffer(); gl.bindBuffer(gl.UNIFORM_BUFFER, this.block); gl.bufferData(gl.UNIFORM_BUFFER, 144, gl.DYNAMIC_DRAW); gl.bindBufferBase(gl.UNIFORM_BUFFER, 0, this.block);
    const { shadowMap } = renderer, shade = shadowMap.render.bind(shadowMap); shadowMap.render = (lights, scene, camera) => { const { mask } = camera.layers, was = this.on; camera.layers.mask = -1; this.say(false); shade(lights, scene, camera); camera.layers.mask = mask; this.say(was); };   // shadows belong to the flat world
    this.net();
  }
  lifted(text) {
    if (!text.includes('gl_Position') || text.includes('hillAt(') || text.includes('#define FLATLAND') || text.includes('gl_Position.w * .999;')) return text;   // the sky stays where it is
    const main = text.search(/void\s+main\s*\(/), end = text.lastIndexOf('}'); return text.slice(0, main) + HEIGHT + text.slice(main, end) + LIFT(text.includes('#define SPAN') ? 'span' : WALL.test(text) ? 'wall' : text.includes('#define ON_HOUSE') ? 'house' : text.includes('#define PLACED') ? 'place' : 'ground') + text.slice(end);
  }
  /** Reads the heights, in small steps, so that the map does not stand still meanwhile; until they are there the map is drawn flat. */
  async load(url) {
    const all = new Uint8Array(await fetch(url).then(r => { if (!r.ok) throw new Error(url); return r.arrayBuffer(); })), cut = all.indexOf(10), areas = JSON.parse(new TextDecoder().decode(all.subarray(0, cut)));
    const d = new Uint8Array(await new Response(new Blob([all.subarray(cut + 1)]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()), { gl } = this, grids = []; let from = 0, busy = performance.now();
    const breath = async () => { if (performance.now() - busy > 12) { await new Promise(r => setTimeout(r)); busy = performance.now(); } };
    for (const [x, y, step, w, h, per] of areas) {
      const n = w * h, a = new Int16Array(n), rg = new Uint16Array(n * 2), half = new Uint16Array(65536); for (let v = -8192; v < 24576; v++) half[v & 65535] = THREE.DataUtils.toHalfFloat(v / per);
      for (let plane = 0; plane < 2; plane++, from += 2 * n) for (let j = 0, i = 0; j < h; j++) {   // the ground, and what to add to it for bridges
        let v = j ? (plane ? rg[(i - w) * 2 + 1] : a[i - w]) : 0; if (plane) for (let k = 0; k < w; k++, i++) { v = k ? rg[i * 2 - 1] : v; rg[i * 2 + 1] = v + ((d[from + i] | d[from + n + i] << 8) << 16 >> 16); } else for (let k = 0; k < w; k++, i++) { v = a[i] = (k ? a[i - 1] : v) + ((d[from + i] | d[from + n + i] << 8) << 16 >> 16); rg[i * 2] = half[v & 65535]; }
        if (j % 64 === 63) await breath();
      }
      for (let i = 1; i < n * 2; i += 2) { rg[i] = half[rg[i] & 65535]; if (i % 400000 === 1) await breath(); }
      const t = gl.createTexture(), k = grids.length; this.bound(k, () => { gl.bindTexture(gl.TEXTURE_2D, t); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
        const kept = [gl.UNPACK_FLIP_Y_WEBGL, gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, gl.UNPACK_ALIGNMENT].map(k => [k, gl.getParameter(k)]); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 2); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG16F, w, h, 0, gl.RG, gl.HALF_FLOAT, rg); for (const [k, v] of kept) gl.pixelStorei(k, v); });
      this.data.set([x - step / 2, y - step / 2, 1 / (w * step), 1 / (h * step)], k ? 28 : 20); grids.push({ x: x - step / 2, y: y - step / 2, step, w, h, per, heights: a, texture: t }); await breath();
    } this.grids = grids; if (this.city) this.city.cover.ground = (x, y) => this.lift(x, y); return this;
  }
  bound(k, what) { const { gl } = this, was = gl.getParameter(gl.ACTIVE_TEXTURE); gl.activeTexture(gl.TEXTURE0 + UNIT - k); what(); gl.activeTexture(was); }
  /** The height of the ground at a place of the map, the same as hillAt() above. */
  at(x, y) {
    let z = 0; if (!this.grids) return 0;
    for (let k = this.grids.length - 1; k >= 0; k--) {
      const { w, h, step, heights, per, x: x0, y: y0 } = this.grids[k], u = (x - x0) / step - .5, v = (y - y0) / step - .5; if (u < -.5 || v < -.5 || u > w - .5 || v > h - .5) continue;
      const c = (i, n) => i < 0 ? 0 : i > n - 1 ? n - 1 : i, i = Math.floor(u), j = Math.floor(v), s = u - i, t = v - j, g = (i, j) => heights[c(j, h) * w + c(i, w)], edge = q => THREE.MathUtils.smoothstep(Math.min(q, 1 - q), 0, .04), near = edge((u + .5) / w) * edge((v + .5) / h);
      z += (((g(i, j) * (1 - s) + g(i + 1, j) * s) * (1 - t) + (g(i, j + 1) * (1 - s) + g(i + 1, j + 1) * s) * t) / per - (k ? 0 : z)) * near;
    } return z;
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
    const u = this.uniforms = { uFlat: { value: null }, uFan: { value: new THREE.Vector4() }, uFlatLens: { value: new THREE.Matrix4() }, uSunWay: light.uSunWay, uAirSun: light.uAirSun, uAir: light.uAir, uAirFrom: light.uAirFrom };
    const m = this.ground = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: u, vertexShader: `${HEIGHT} uniform vec4 uFan; uniform mat4 uFlatLens; varying vec4 vFlat; varying vec3 vAt;
      void main() { float turn = uFan.x + position.x * uFan.y, far = uFan.z * exp(position.y * uFan.w); vec2 w = hEye.xz + vec2(cos(turn), sin(turn)) * far; float h = hillAt(w), low = ${LEVEL.toFixed(2)} * smoothstep(1., 0., h);
        vec3 p = vec3(w.x, low, w.y); vFlat = uFlatLens * vec4(p, 1.); vAt = vec3(w.x, h, w.y); p.y += h - hMore.x; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.);
        vec4 back = projectionMatrix * viewMatrix * vec4(p + (p - hEye.xyz) * min(.5 / max(distance(p, hEye.xyz), 1.) + .004, .2), 1.); gl_Position.z = back.z / back.w * gl_Position.w; }`,   // a little behind, so that what lies on the ground is not cut by it
      fragmentShader: `${HEIGHT} uniform sampler2D uFlat; uniform vec3 uSunWay; uniform vec4 uAirSun, uAir; uniform vec3 uAirFrom; varying vec4 vFlat; varying vec3 vAt;
      float dice(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
      float lump(vec3 p) { vec3 i = floor(p), f = p - i; f *= f * (3. - 2. * f); vec2 o = vec2(0., 1.); return mix(mix(mix(dice(i), dice(i + o.yxx), f.x), mix(dice(i + o.xyx), dice(i + o.yyx), f.x), f.y), mix(mix(dice(i + o.xxy), dice(i + o.yxy), f.x), mix(dice(i + o.xyy), dice(i + o.yyy), f.x), f.y), f.z); }
      void main() { vec2 q = vFlat.xy / vFlat.w * .5 + .5; vec3 c = texture2D(uFlat, clamp(q, .001, .999)).rgb; { float open = min(c.r, c.b) - c.g; if (open > .5) discard; open = clamp(open, 0., .5); c = (c - open * vec3(1., 0., 1.)) / (1. - open); }   // an open cut, marked by cuts.js: the ground leaves it out
        float s = 24., clear = exp(-max(distance(vAt, hEye.xyz) - uAirFrom.x, 0.) * uAir.w);   // the haze lies in the picture already, so far off neither grain nor shade may stand out
        vec2 size = 1. / vec2(textureSize(uFlat, 0)); float few = smoothstep(.5, .12, abs(determinant(mat2(dFdx(q) / size, dFdy(q) / size)))) * smoothstep(1., 4., vAt.y);   // where one pixel of the flat picture covers many of the screen, as on a cliff seen from the river, it would be drawn out into streaks
        if (few > 0.) { float px = max(length(dFdx(vAt)), length(dFdy(vAt))), g = 0., all = 0.; for (float w = 14.; w > .6; w *= .47) { float k = clamp(w / px - 1.6, 0., 1.) * (.4 + w / 14.); g += (lump(vAt / w) - .5) * k; all += k; } c = mix(c, textureLod(uFlat, clamp(q, .001, .999), 0.).rgb * (1. + 1.1 * clear * g / max(all, .8)), few); } vec3 n = normalize(vec3(hillAt(vAt.xz - vec2(s, 0.)) - hillAt(vAt.xz + vec2(s, 0.)), 2. * s, hillAt(vAt.xz - vec2(0., s)) - hillAt(vAt.xz + vec2(0., s))));
        float sun = max(uSunWay.y, .15), lit = clamp(dot(n, uSunWay) / sun, .35, 1.5); c *= pow(mix(1., lit, .6 * uAirSun.w * clear), .45);   // slopes turned to the sun are brighter
        gl_FragColor = vec4(c, 1.); }` }));
    m.frustumCulled = false; m.renderOrder = -20; m.visible = false; this.scene.add(m);
  }
  /** The picture of levels: seen from straight above, each house of the map around (x, y) painted with the height it stands at, and a little beyond its walls, for what hangs on them.
   *  It is painted anew when the view has moved on, or houses have come or gone. */
  pads(x, y, D, camera) {
    const { city, renderer: r, gl, data } = this, have = r.extensions.has('EXT_color_buffer_float') || r.extensions.has('EXT_color_buffer_half_float'); if (!city || !have) return;
    if (!this.pad) {
      const target = () => new THREE.WebGLRenderTarget(SIDE, SIDE, { format: THREE.RGFormat, type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, generateMipmaps: false });
      const paint = new THREE.ShaderMaterial({ side: THREE.DoubleSide, depthTest: false, depthWrite: false, uniforms: { uPad: { value: new THREE.Vector4() } }, vertexShader: `${HEIGHT} attribute vec2 spot; uniform vec4 uPad; varying float vLevel;
        void main() { vLevel = hillAt((modelMatrix * vec4(spot.x, 0., spot.y, 1.)).xz); gl_Position = vec4(((modelMatrix * vec4(position, 1.)).xz - uPad.xy) * uPad.z * 2. - 1., 0., 1.); }`, fragmentShader: 'varying float vLevel; void main() { gl_FragColor = vec4(vLevel, 1., 0., 1.); }' });
      const wider = new THREE.ShaderMaterial({ defines: { FLATLAND: 1 }, depthTest: false, depthWrite: false, uniforms: { uFrom: { value: null }, uReach: { value: 1 } }, vertexShader: 'void main() { gl_Position = vec4(position.xy, 0., 1.); }',
        fragmentShader: `uniform highp sampler2D uFrom; uniform int uReach; void main() { ivec2 p = ivec2(gl_FragCoord.xy), m = textureSize(uFrom, 0) - 1; vec2 c = texelFetch(uFrom, p, 0).rg;
          for (int k = 1; k <= 2 && c.g < .5; k++) for (int i = 0; i < 8 && c.g < .5; i++) { float a = float(i) * .7854; c = texelFetch(uFrom, clamp(p + ivec2(round(vec2(cos(a), sin(a)) * float(uReach * k) * .5)), ivec2(0), m), 0).rg; } gl_FragColor = vec4(c, 0., 1.); }` });
      const all = new THREE.Scene(), one = new THREE.Scene(); all.matrixWorldAutoUpdate = one.matrixWorldAutoUpdate = false; const whole = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), wider); whole.frustumCulled = false; one.add(whole);
      this.pad = { first: target(), last: target(), paint, wider, all, one, eye: new THREE.Camera(), spare: [], x: 1e9, y: 1e9, side: 0, sign: '', due: 0 };
    }
    const p = this.pad, side = D < 260 ? 1024 : D < 620 ? 2048 : 4096, groups = [city.near, city.mid, city.icons], now = performance.now();
    let sign = ''; for (const g of groups) { let on = 0; for (const m of g.children) if (m.userData.on !== false) on++; sign += g.children.length + '.' + on + ' '; }
    { const e = camera.matrixWorld.elements, l = Math.hypot(e[8], e[10]) || 1, ahead = side * .22 * Math.min(1, l * 3); x -= e[8] / l * ahead; y += e[10] / l * ahead; }   // more of it lies ahead than behind
    const moved = side !== p.side || Math.max(Math.abs(x - p.x), Math.abs(y - p.y)) > side * .2; if (!moved && (sign === p.sign || now < p.due)) return; p.due = now + 400; p.sign = sign; const step = side / 32; p.x = Math.round(x / step) * step; p.y = Math.round(y / step) * step; p.side = side;
    const x0 = p.x - side / 2, z0 = -p.y - side / 2; p.paint.uniforms.uPad.value.set(x0, z0, 1 / side, 1); let n = 0; p.all.children.length = 0;
    for (const g of groups) for (const m of g.children) {
      const b = m.userData.box, a = m.geometry?.attributes; if (m.userData.on === false || !a?.spot || !b || b[0] > p.x + side / 2 || b[2] < p.x - side / 2 || b[1] > p.y + side / 2 || b[3] < p.y - side / 2) continue;
      const c = p.spare[n] ||= Object.assign(new THREE.Mesh(m.geometry, p.paint), { frustumCulled: false, matrixAutoUpdate: false }); n++; c.geometry = m.geometry; m.updateWorldMatrix(true, false); c.matrixWorld.copy(m.matrixWorld); c.matrixWorld.elements[5] = 1; p.all.children.push(c);
    }
    const target = r.getRenderTarget(), color = r.getClearColor(new THREE.Color()), alpha = r.getClearAlpha(), auto = r.autoClear, shade = r.shadowMap.autoUpdate, fresh = r.shadowMap.needsUpdate; r.shadowMap.autoUpdate = false; r.shadowMap.needsUpdate = false; r.autoClear = true; r.setClearColor(0, 0); this.say(false); this.grids.forEach((g, k) => this.bound(k, () => gl.bindTexture(gl.TEXTURE_2D, g.texture)));
    const info = r.info.autoReset; r.info.autoReset = false; r.setRenderTarget(p.first); r.render(p.all, p.eye); p.wider.uniforms.uFrom.value = p.first.texture; p.wider.uniforms.uReach.value = Math.max(2, Math.round(1.3 * SIDE / side)); r.setRenderTarget(p.last); r.render(p.one, p.eye);
    r.setRenderTarget(target); r.setClearColor(color, alpha); r.autoClear = auto; r.shadowMap.autoUpdate = shade; r.shadowMap.needsUpdate = fresh; r.info.autoReset = info; p.all.children.length = 0; for (let i = n; i < p.spare.length; i++) p.spare[i].geometry = null;
    p.texture = r.properties.get(p.last.texture).__webglTexture; data.set([x0, z0, 1 / side, 1], 32);
  }
  /** Says of everything that belongs to a house that it does. */
  mark() {
    const { city } = this, known = this.marked ||= new WeakSet(); if (!city) return;
    for (const part of [city.roofs, city.roofLife, city.shops, city.signs, city.fronts, city.famous]) part?.object?.traverse(o => { if (!o.material) return; for (const m of Array.isArray(o.material) ? o.material : [o.material]) if (m && !known.has(m)) { known.add(m); m.defines = { ...m.defines, ON_HOUSE: 1 }; m.needsUpdate = true; } });
  }
  /** Before anything is chosen for the picture. (x, y): the place looked at, D metres away. Gives a camera that sees a little more, for choosing: hills may bring things into view that would be just outside. */
  look(camera, x, y, D) {
    this.mark(); if (!this.grids) { this.flat = true; return camera; } this.pads(x, y, D, camera);
    const e = camera.position, r = Math.min(400, D * .06); let z = 0; for (const [i, j] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) z += this.at(x + i * r, y + j * r) / 5; const own = this.at(e.x, -e.z), up = Math.max(z, own - Math.max(e.y - Math.min(e.y, 1.6 + D * .05), 0)); this.zero = up;
    // Whether anything moves on the screen at all: where all in sight is as flat as before, the map is drawn as before. And what a hill brings into the picture from below its lower edge, or a valley from above its upper one.
    camera.updateMatrixWorld(); const d = camera.getWorldDirection(this.way ||= new THREE.Vector3()), mid = Math.atan2(d.z, d.x), P = camera.projectionMatrix.elements, half = d.y < -.8 ? Math.PI : Math.atan(1 / P[0]) * 1.4, M = camera.matrixWorldInverse.elements; let below = 0, above = 0, aside = 0, moved = 0;
    for (let i = -7; i <= 7; i++) for (let k = 0; k < 26; k++) {
      const l = Math.max(8, e.y * .1) * 1.32 ** k, x = Math.cos(mid + i / 7 * half) * l, z = Math.sin(mid + i / 7 * half) * l, up = this.lift(e.x + x, -e.z - z), on = y => { const w = -(M[2] * x + M[6] * y + M[10] * z); return w > 0 ? [(P[0] * (M[0] * x + M[4] * y + M[8] * z)) / w - P[8], (P[5] * (M[1] * x + M[5] * y + M[9] * z)) / w - P[9]] : null; }, was = on(-e.y), is = on(up - e.y);
      if (!is || Math.abs(is[0]) > 1 || Math.abs(is[1]) > 1) continue; if (!was) { below = 1; moved = 1; continue; } moved = Math.max(moved, Math.abs(is[1] - was[1])); below = Math.max(below, -1 - was[1]); above = Math.max(above, was[1] - 1); aside = Math.max(aside, Math.abs(was[0]) - 1);
    }
    this.flat = moved < .003; if (this.flat) return camera; const more = v => v > 0 ? Math.min(1, v + .05) : .02, down = more(below), top = more(above); this.crop = [1 + more(aside), 1 + (down + top) / 2, (top - down) / 2]; return this.widen(this.wide ||= camera.clone(), camera);
  }
  widen(c, camera) { c.copy(camera); const [x, y, by] = this.crop, L = c.projectionMatrix.copy(camera.projectionMatrix).elements; L[0] /= x; L[8] /= x; L[5] /= y; L[9] = (L[9] + by) / y; c.projectionMatrixInverse.copy(c.projectionMatrix).invert(); c.updateMatrixWorld(); return c; }
  /** The picture: first what lies flat, then all else with the ground. */
  draw(camera) {
    const { renderer: r, scene, gl, data, uniforms: u, ground } = this; if (this.flat) return r.render(scene, camera);
    const E = camera.matrixWorld.elements, L = camera.projectionMatrix.elements, e = camera.position; data.set([E[12], E[13], E[14], 0, E[0], E[1], E[2], 0, E[4], E[5], E[6], 0, E[8], E[9], E[10], 0, L[0], L[5], -L[8], -L[9]]); data[24] = this.zero; data[26] = L[10]; gl.bindBufferBase(gl.UNIFORM_BUFFER, 0, this.block); this.grids.forEach((g, k) => this.bound(k, () => gl.bindTexture(gl.TEXTURE_2D, g.texture))); if (this.pad?.texture) this.bound(2, () => gl.bindTexture(gl.TEXTURE_2D, this.pad.texture));
    const flat = [], chosen = []; const sort = o => { chosen.push(o, o.visible, o.geometry?.groups); if (!o.visible) return; if (o.isLight) o.layers.mask |= 2; else if (o.material && o.layers.mask) { const m = Array.isArray(o.material) ? o.material.find(v => v) : o.material; if (m && (m.flat || m.depthTest === false && o.renderOrder < 0 && o.renderOrder > -39)) flat.push(o, o.layers.mask); } for (const c of o.children) sort(c); }; for (const c of scene.children) sort(c);
    const lens = this.widen(this.lens ||= camera.clone(), camera); lens.layers.mask = 2; u.uFlatLens.value.multiplyMatrices(lens.projectionMatrix, camera.matrixWorldInverse);
    const size = r.getDrawingBufferSize(new THREE.Vector2()); if (!u.uFlat.value || u.uFlat.value.image.width !== size.x || u.uFlat.value.image.height !== size.y) { u.uFlat.value?.dispose(); const t = u.uFlat.value = new THREE.FramebufferTexture(size.x, size.y); t.minFilter = t.magFilter = THREE.LinearFilter; }
    for (let i = 0; i < flat.length; i += 2) flat[i].layers.mask = 2; const tiles = scene.matrixWorldAutoUpdate;
    this.say(false); r.render(scene, lens); this.triangles = r.info.render.triangles; this.calls = r.info.render.calls; r.copyFramebufferToTexture(u.uFlat.value);
    for (let i = 0; i < chosen.length; i += 3) { chosen[i].visible = chosen[i + 1]; if (chosen[i + 2]) chosen[i].geometry.groups = chosen[i + 2]; }   // the shadow map, drawn on the way, chooses other houses than the view
    this.fan(camera, e); ground.visible = true; ground.updateMatrixWorld(); scene.matrixWorldAutoUpdate = false; this.say(true); try { r.render(scene, camera); } finally { this.say(false); ground.visible = false; scene.matrixWorldAutoUpdate = tiles; for (let i = 0; i < flat.length; i += 2) flat[i].layers.mask = flat[i + 1]; }
    r.info.render.triangles += this.triangles; r.info.render.calls += this.calls;
  }
  /** Which part of the ground the net has to cover. */
  fan(camera, e) {
    const v = new THREE.Vector3(), d = camera.getWorldDirection(v).clone(), mid = Math.atan2(d.z, d.x); let half = 0, steep = 0; for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1], [0, -1], [0, 1]]) { v.set(x, y, .5).unproject(camera).sub(e).normalize(); steep = Math.max(steep, -Math.asin(v.y)); half = Math.max(half, Math.abs(Math.atan2(Math.sin(Math.atan2(v.z, v.x) - mid), Math.cos(Math.atan2(v.z, v.x) - mid)))); }
    const over = steep > 1.25 || -d.y > .97, near = over ? e.y * .03 : Math.max(e.y * .03, e.y / Math.tan(Math.min(steep + .12, 1.5)) * .35), far = camera.far * 2; this.uniforms.uFan.value.set(mid, over ? Math.PI : Math.min(Math.PI, half + .15), near, Math.log(far / near));
  }
}
