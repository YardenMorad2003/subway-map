// What stands around the camera, for glass and car paint: the real houses, trees, roofs and streets instead of invented ones. Computers only.
//
// Six small pictures from the camera's place, one for each side of a box, drawn one a frame with the houses in plain walls and window grids. Each place in them also holds how far away the thing is that one sees there. So a pane
// that stands somewhere else finds what it mirrors: around() in light.js follows the mirrored ray through the picture until it comes out behind something. What the camera cannot see from where it is, the glass doesn't know either.
// A set of six stays as long as the camera is near the place it was taken from, and then the next one, drawn into the other half of the same picture, melts into it. Where houses, trees and streets stand is real, and so is the light on them; their windows are only a grid.
// Not in it: people, cars, lamps, signs, water, bridges, and the hills (everything stands on flat ground, as the rest of the map does until the last moment, see hills.js).
import * as THREE from 'three';
import { AIR, OPEN, light } from './light.js';
import { shared } from './railway.js';
import { PHOTO } from './earth.js';
import { SKY } from './sky.js';
import { OVER, wet } from './above.js';
import { CLUMPS as CLUMPED, KINDS } from './trees-near.js';
import { OWN, cell } from './icons.js';
import { aside, blank } from './ready.js';

const SIDE = 512, FAR = 6e4;   // pixels of each side; the distance written down for the sky
/** Which way each side looks, and what is up there, as graphics cards number the sides of such a box. */
export const SIDES = [[1, 0, 0, 0, 1, 0], [-1, 0, 0, 0, 1, 0], [0, 1, 0, 0, 0, -1], [0, -1, 0, 0, 0, 1], [0, 0, 1, 0, 1, 0], [0, 0, -1, 0, 1, 0]];

/** Light on things in the picture: the sun where no house stands in its way, from open-sky.js's picture of heights, the sky as far as one sees it from there, and what sunny walls across the street give back. */
const LIT = `vec3 weathered(vec3 c, vec3 p, float up) { return mix(c * wetOn(up), vec3(.72, .74, .78), snowOn(p, up)); }   /* rain darkens, snow whitens: weather.js */
  uniform sampler2D uHigh; uniform vec3 uBox, uSunLight, uSkyLight;
  float sunny(vec3 p) {
    if (uSunWay.y < .015 || uBox.z <= 0.) return uSunWay.y < .015 ? 0. : 1.; float flat_ = max(length(uSunWay.xz), .05), rise = uSunWay.y / flat_, r = 2., lit = 1.; vec2 way = uSunWay.xz / flat_;
    for (int k = 0; k < 18; k++) { vec2 q = (p.xz + way * r - uBox.xy) / uBox.z; if (abs(q.x - .5) > .5 || abs(q.y - .5) > .5) break; float h = textureLod(uHigh, vec2(q.x, 1. - q.y), 0.).r; h *= h * 450.; lit = min(lit, 1. - smoothstep(0., 1.5 + r * .04, h - p.y - rise * r)); if (lit <= 0.) break; r = r * 1.24 + 1.2; }
    return lit; }
  vec3 lit(vec3 c, vec3 p, vec3 n) { float warm = 0., yard = 0., free = uOpenBox.w > 0. ? mix(.36, 1., skyShare(p + n * 1.5, n, warm, yard)) : 1., s = max(dot(n, uSunWay), 0.);
    return c * (uSunLight * s * (s > 0. ? sunny(p + n) : 0.) + uSkyLight * free * (.62 + .38 * n.y) + uSunLight * vec3(.40, .30, .21) * warm * .55 * min(.35 + .032 * max(p.y, 0.), 1.)); }`;
const flatland = '#define FLATLAND\n';   // hills.js leaves these alone

export class Mirror {
  constructor(renderer) {
    this.renderer = renderer; const gl = renderer.getContext(); this.none = !(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float')); this.side = 12; this.on = this.shown = 0; this.melt = 1; this.due = 0; this.at = new THREE.Vector3(1e9, 0, 0); this.next = new THREE.Vector3(); this.key = ''; this.triangles = this.calls = 0;
    this.eye = new THREE.PerspectiveCamera(-90, 1, .5, 2e4); this.eye.matrixAutoUpdate = false; this.view = new THREE.Frustum(); this.mix = new THREE.Matrix4(); this.stage = new THREE.Scene(); this.stage.matrixWorldAutoUpdate = false;
    renderer.domElement.addEventListener('webglcontextrestored', () => { this.key = ''; light.uRoundAt.value.fill(0); this.on = this.shown = 0; this.side = 12; this.target = null; });
  }
  start(city, openSky) {
    this.target = new THREE.WebGLArrayRenderTarget(SIDE, SIDE, 12, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter }); this.renderer.initRenderTarget(this.target); this.renderer.properties.get(light.uRound.value).__webglTexture = this.renderer.properties.get(this.target.texture).__webglTexture; if (this.houses) return;
    const { uSunTint, uSkyTint, uNoise, uWind } = city.earth.sky.material.uniforms, u = this.uniforms = { ...shared, ...light, ...wet, ...city.earth.uniforms, uHigh: { value: openSky.high.texture }, uBox: { value: new THREE.Vector3() }, uSunLight: { value: new THREE.Color() }, uSkyLight: { value: new THREE.Color() }, uStyle: city.styles.uStyle, uSunTint, uSkyTint, uNoise, uWind, uSize: city.trees.size, uKind: KINDS.uniform };
    this.houses = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: u, vertexShader: `${flatland} attribute vec4 wall, look; uniform highp sampler2D uStyle; varying vec3 vRay, vPaint, vPane; varying vec4 vGrid; varying vec3 vCell;
      void main() { vec4 w = modelMatrix * vec4(position, 1.); vRay = w.xyz - cameraPosition; float kind = floor(wall.a * 255. / 16. + .5);
        if (kind == ${OWN}.) { int id = int(look.b * 255. + .5) + 256 * int(floor(look.a * 255. + .5)); vPaint = texelFetch(uStyle, ${cell(2, 'id')}, 0).rgb; vPane = texelFetch(uStyle, ${cell(4, 'id')}, 0).rgb; vGrid = texelFetch(uStyle, ${cell(1, 'id')}, 0); vCell = vec3(max(texelFetch(uStyle, ${cell(0, 'id')}, 0).xy, vec2(.3)), texelFetch(uStyle, ${cell(5, 'id')}, 0).z); }
        else { vPaint = pow(wall.rgb, vec3(2.2)) * (.72 + .28 * look.g) * .92; vPane = vec3(.030, .034, .040); vGrid = kind > 8.5 ? vec4(0.) : kind == 3. ? vec4(.04, .96, .20, .97) : vec4(.28, .70, .26, .76); vCell = vec3(kind == 3. ? 1.6 : 2.7, 3.5, 0.); }
        gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `${AIR} ${OPEN} ${PHOTO} ${LIT} uniform vec3 uHaze; varying vec3 vRay, vPaint, vPane; varying vec4 vGrid; varying vec3 vCell;
      float dice(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
      float part(float x, float a, float b, float w) { vec2 e = x + vec2(-.5, .5) * w, f = floor(e) * (b - a) + clamp(fract(e) - a, 0., b - a); return mix(clamp((f.y - f.x) / w, 0., 1.), b - a, smoothstep(.7, 1.6, w)); }
      void main() {
        vec3 ray = vRay, vAt = vRay + cameraPosition, dx = dFdx(ray), dy = dFdy(ray), n = normalize(cross(dx, dy)), c = vPaint, glow = vec3(0.); if (dot(n, ray) > 0.) n = -n;
        if (n.y > .7) c = mix(vPaint, photo(vAt.xz, dx.xz, dy.xz), uReal);
        else if (vGrid.y > 0.) { float turn = floor(atan(n.z, n.x) * 28.65 + .5) / 28.65; vec2 g = vec2(dot(vAt.xz, vec2(-sin(turn), cos(turn))), vAt.y - vCell.z) / vCell.xy, w = max(abs(dFdx(g)) + abs(dFdy(g)), .001); float pane = part(g.x, vGrid.x, vGrid.y, w.x) * part(g.y, vGrid.z, vGrid.w, w.y) * step(0., g.y); vec2 id = floor(g);
          vec3 glass = vPane * .5 + mix(vec3(.018), uHaze * .15, smoothstep(15., 130., vAt.y)) * uDay; float own = mix(dice(id + floor(turn * 28.65 + .5) * 31.), .5, smoothstep(.4, 1., max(w.x, w.y))); glass *= .6 + .8 * own; c = mix(c, vec3(0.), pane); glow = pane * mix(vec3(1., .74, .42) * (own == .5 ? .13 : step(.70, own) * .5), glass, uDay); }
        gl_FragColor = vec4(aired(lit(weathered(c, vAt, n.y) * mix(vec3(.16, .19, .27), vec3(1.), uDay), vAt, n) + glow, ray), length(ray)); }` });
    const quad = new THREE.BufferGeometry(); quad.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    this.back = new THREE.Mesh(quad, new THREE.ShaderMaterial({ side: THREE.DoubleSide, depthTest: false, depthWrite: false, uniforms: u, vertexShader: `${flatland} varying vec3 vWay; void main() { vWay = transpose(mat3(viewMatrix)) * vec3(position.x / projectionMatrix[0][0], position.y / projectionMatrix[1][1], -1.); gl_Position = vec4(position.xy, 0., 1.); }`,
      fragmentShader: `${AIR} ${OPEN} ${PHOTO.replace('uniform float uReal, uMute, uDay;', 'uniform float uMute;').replace('uniform sampler2D uP0', `${SKY.replace(', uSunWay, uSkyTop', ', uSkyTop').replace(/uniform vec4 uAirSun[^;]*; /, '')}\n uniform sampler2D uP0`)} ${LIT} ${OVER} varying vec3 vWay;
      void main() { vec3 d = normalize(vWay); float t = d.y < -.0005 ? cameraPosition.y / -d.y : ${FAR}.; vec3 p = cameraPosition + d * t; vec2 w = p.xz, dx = dFdx(w), dy = dFdy(w); if (t > 9000.) { gl_FragColor = vec4(d.y < 0. ? uHaze * .9 : skyAt(d), ${FAR}.); return; }
        vec3 c = photo(w, dx, dy); c = mix(c * wetOn(1.), vec3(.72, .74, .78), .5 * snowOn(p, 1.));   /* half: the roads are ploughed */
        float river = 1. - smoothstep(.35, .65, land(p)); if (river > 0.) { vec3 deep = vec3(.044, .064, .060) * mix(vec3(.10, .13, .19), vec3(1.), uDay), up = skyAt(normalize(vec3(d.x, max(-d.y, .02), d.z))); up = mix(up, vec3(dot(up, vec3(.30, .55, .15))) * .84, .5 * uDay);   /* a river: its own dark green, and the sky the flatter one looks; water.js does it with waves */
          c = mix(aired(lit(c * mix(vec3(.16, .19, .27), vec3(1.), uDay), p, vec3(0., 1., 0.)), d * t), aired(mix(deep, up, .02 + .65 * pow(1. + d.y, 4.)), d * t), river); gl_FragColor = vec4(c, t); return; } gl_FragColor = vec4(aired(lit(c * mix(vec3(.16, .19, .27), vec3(1.), uDay), p, vec3(0., 1., 0.)), d * t), t); }` })); this.back.frustumCulled = false; this.back.renderOrder = -1;
    // Trees: a round, ragged card each, turned to the camera.
    this.card = new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3);
    // Trees keep the distance of what is behind them: a ray that passes behind a flat card finds it in one place and misses it in the next, which gave wavy lines. So they look as if painted on the houses behind.
    this.leaves = new THREE.ShaderMaterial({ side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: u, vertexShader: `${flatland} attribute vec4 tree; uniform float uSize, uFall; varying vec2 vAcross; varying vec3 vAt, vPaint, vSide; varying float vOwn; ${KINDS.shape}
      void main() { int sort = int(tree.w) & 7; float own = fract(tree.w), big = abs(tree.z) * .88 * uSize; vec3 mid = vec3(tree.x, middle(sort, big), tree.y) + modelMatrix[3].xyz, out_ = normalize(cameraPosition - mid), side = normalize(vec3(out_.z, 0., -out_.x) + vec3(1e-4, 0., 0.)), up = cross(out_, side);
        vAcross = position.xy; vOwn = own; vSide = out_; vPaint = dress(sort, own, .5, autumn(sort, own, uFall).x); vAt = mid + (side * position.x * uKind[sort].x + up * position.y * uKind[sort].y) * big + out_ * big * .3; gl_Position = distance(mid, cameraPosition) < 9. + big ? vec4(0., 0., 2., 1.) : projectionMatrix * viewMatrix * vec4(vAt, 1.); }`,
      fragmentShader: `${AIR} ${OPEN} ${LIT} uniform float uDay; varying vec2 vAcross; varying vec3 vAt, vPaint, vSide; varying float vOwn; ${CLUMPED}
      void main() { float d = dot(vAcross, vAcross), lump = clumps(vAcross, vOwn); if (d > .80 + .20 * lump) discard; vec3 n = normalize(vSide * sqrt(max(1. - d, .05)) + vec3(0., vAcross.y, 0.)), ray = vAt - cameraPosition; gl_FragColor = vec4(aired(lit(weathered(vPaint * (.75 + .30 * lump), vAt, .7) * mix(vec3(.16, .19, .27), vec3(1.), uDay), vAt, n), ray), length(ray)); }` });
    const mesh = m => { const b = blank(); b.material = m; return b; }; this.early = aside(this.renderer, this.eye, this.stage, [[mesh(this.houses), this.houses], [this.back, this.back.material], [mesh(this.leaves), this.leaves]]);
  }
  /** Before each picture and before the city chooses what it shows. `strong`: how far the realistic look is switched on; `off`: a slow computer has given this up; `busy`: this picture draws a shadow map or the water's mirror as well. */
  update(city, openSky, camera, D, strong, sun, sky, ms, dt, force, off, busy) {
    const at = light.uRoundAt.value; this.triangles = this.calls = 0; if (this.none || off || !(strong > .5) || !openSky.box || D > 9000) { this.on = Math.max(0, this.on - dt * 2); this.weigh(); if (this.none || !this.on) { this.key = ''; this.side = 12; } return; }
    if (!this.target) this.start(city, openSky); if (!force && !this.early()) return;
    const p = camera.position, step = 5 + Math.max(0, p.y - 4) * .05, gone = this.at.distanceTo(p), u = this.uniforms; if (gone > step * 20) this.on = 0; this.on = this.key ? Math.min(1, this.on + (force ? 1 : dt * 2.5)) : 0; this.melt = force ? 1 : Math.min(1, this.melt + dt * 3.5); this.weigh();
    const w = v => Math.round(v * 30), key = [...light.uSunWay.value].map(w).join() + '_' + w(shared.uDay.value) + '_' + Math.round(Math.log2(sun.r + sun.g + sun.b + .1) * 4) + '_' + wet.uShoreBox.value.w + [...light.uWeather.value].map(v => Math.round(v * 8)).join() + '_' + openSky.box.join() + '_' + city.near.children.length + '_' + city.icons.children.length + '_' + city.trees.cells.size + '_' + city.icons.children.reduce((n, m) => n + (m.userData.on ? 1 : 0), 0) + '_' + city.skyline.children.reduce((n, m) => n + (m.geometry.index.array ? 0 : 1), 0);
    if (this.side > 11) { if (gone < step && key === this.key || !force && (gone < step && ms < this.due || this.melt < 1)) return; this.side = 0; this.want = key; this.next.copy(p); u.uSunLight.value.copy(sun).multiplyScalar(1 / Math.PI); u.uSkyLight.value.copy(sky).multiplyScalar(1 / Math.PI); const b = openSky.box; u.uBox.value.set(b[0], b[1], b[3]); }
    else if (busy && !force && !(this.waits = !this.waits)) return;
    do { this.draw(city, this.side >> 1, this.side & 1); this.side++; } while (force && this.side < 12);
    if (this.side > 11) { this.shown = 1 - this.shown; this.melt = force || !this.on ? 1 : 0; this.at.copy(this.next); this.key = this.want; this.due = ms + 2500; at.set([this.at.x, this.at.y, this.at.z], this.shown * 4); if (force) this.on = 1; this.weigh(); }
  }
  /** How much of each set shows: a new one melts into the old one, or the glass would twitch while one flies. */
  weigh() { const at = light.uRoundAt.value, k = this.melt * this.melt * (3 - 2 * this.melt); at[this.shown * 4 + 3] = this.on * k; at[7 - this.shown * 4] = this.on * (1 - k); }
  /** The camera of side k. Its place has to be in its matrix before it is turned: lookAt() goes by the matrix, not by `position`. */
  turn(k, from) { const e = this.eye, [x, y, z, a, b, c] = SIDES[k]; e.up.set(a, b, c); e.position.copy(from); e.updateMatrix(); e.updateMatrixWorld(true); e.near = from.y < 30 ? .5 : 2; e.updateProjectionMatrix(); e.lookAt(from.x + x, from.y + y, from.z + z); e.updateMatrix(); e.updateMatrixWorld(true); }
  /** Side k, in two pictures: first ground, sky and plain houses, then the drawn buildings, the towers far away and the trees. */
  draw(city, k, half) {
    const r = this.renderer, e = this.eye, s = this.stage, target = this.target, from = this.next, info = r.info.autoReset, was = r.getRenderTarget(), clear = r.getClearAlpha(), colour = r.getClearColor(new THREE.Color()), auto = r.autoClear, shade = r.shadowMap.autoUpdate;
    this.turn(k, from); city.object.updateMatrixWorld();
    city.about(this.view.setFromProjectionMatrix(this.mix.multiplyMatrices(e.projectionMatrix, e.matrixWorldInverse)), from, SIDE, half);
    r.setClearColor(0, 0); r.autoClear = r.shadowMap.autoUpdate = false; r.info.autoReset = false; const before = [r.info.render.triangles, r.info.render.calls]; target.texture.generateMipmaps = k === 5 && !!half;
    try {
      r.setRenderTarget(target, k + 6 * (1 - this.shown)); if (!half) { r.clear(); s.overrideMaterial = null; s.children = [this.back]; r.render(s, e); } s.overrideMaterial = this.houses; s.children = (half ? [city.icons, city.skyline] : [city.near, city.mid]).filter(o => o.visible); r.render(s, e); s.overrideMaterial = null; s.children = half ? this.crowns(city, from) : []; if (s.children.length) r.render(s, e);
    } finally { s.children = []; s.overrideMaterial = null; r.setRenderTarget(was); r.setClearColor(colour, clear); r.autoClear = auto; r.shadowMap.autoUpdate = shade; this.triangles += r.info.render.triangles - before[0]; this.calls += r.info.render.calls - before[1]; r.info.autoReset = info; }
  }
  /** The trees in sight of this side, near ones all, further ones thinned as the view does. One right over the camera is left out in the drawing: it would cover half the picture, and glass across the street sees past it. */
  crowns(city, from) {
    const out = []; if (!city.trees.object.visible) return out; const reach = 260 + from.y * 2.5, ball = this.ball ||= new THREE.Sphere(); let room = 40000;
    for (const c of city.trees.cells.values()) for (const p of c.parts) { const mid = p.mesh.position; ball.center.set(p.x + 250, 8, -p.y - 250); ball.radius = 370; if (!p.mesh.visible || room < 0 || Math.hypot(ball.center.x - from.x, ball.center.z - from.z) > reach + 300 || !this.view.intersectsSphere(ball)) continue;
      if (!p.round) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', this.card); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('tree', p.mesh.geometry.attributes.tree); p.round = new THREE.Mesh(g, this.leaves); p.round.frustumCulled = false; p.round.matrixAutoUpdate = false; }
      p.round.geometry.instanceCount = p.mesh.geometry.instanceCount; room -= p.round.geometry.instanceCount; p.round.matrixWorld.makeTranslation(mid.x, 0, mid.z); out.push(p.round); }
    return out;
  }
}
