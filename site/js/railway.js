// Tracks, viaducts and trains.
import * as THREE from 'three';
import { at, laneAt, serves, under } from './network.js';
import { light } from './light.js';
import { OVER, wet } from './above.js';
import { Tiled, gap, within } from './cull.js';
import { Signs, carShape, kindOf, trainMaterial } from './train-shapes.js';
import { swell, leftSide } from './islands.js';
import { Viaduct, build, carried, footing, paint } from './viaduct.js';
import { lean, once } from './bytes.js';
import { reach } from './cuts.js';

/** Shared by every material we write ourselves, so haze and daylight stay in step. */
export const shared = { uHaze: { value: new THREE.Color() }, uHazeNear: { value: 1 }, uHazeFar: { value: 1 }, uLineHaze: { value: [1, 2, 0] }, uDay: { value: 1 }, uLate: { value: 0 }, uLevel: { value: 1 }, uRun: { value: 0 }, uFall: { value: 0 }, ...light };
const HAZE = `uniform vec3 uHaze, uLineHaze; uniform float uHazeNear, uHazeFar, uDay;   // uLineHaze: from where to where a line grows dim far away, and how much: the houses there are clear in the realistic look, and a pure colour would outshine them
  vec3 haze(vec3 c, float d) { return mix(mix(c, uHaze * .42, uLineHaze.z * smoothstep(uLineHaze.x, uLineHaze.y, d)), uHaze, smoothstep(uHazeNear, uHazeFar, d)); }`;

export const trackScale = d => Math.max(1, d / 1900);
export const trainScale = d => Math.max(1, Math.pow(d / 520, .86));

/** A flat strip along each line. The shader widens it with distance so it never vanishes. */
export function ribbon(lines, material) {
  lines = lines.filter(l => l.pts.length > 1); const all = lines.reduce((n, l) => n + l.pts.length * 2, 0), P = new Float32Array(all * 3), N = new Float32Array(all * 2), L = new Float32Array(all * 3), C = lines[0]?.colors ? [0, 1, 2].map(() => new Uint8Array(all * 3)) : [], I = new Uint32Array((all / 2 - lines.length) * 6); let q = 0, o = 0;
  for (const { pts, half, colors, deep } of lines) {
    const n = pts.length;
    let along = 0;
    for (let i = 0; i < n; i++) {
      const [x, y, h] = pts[i], a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)];
      let d1x = x - a[0], d1y = y - a[1], d2x = b[0] - x, d2y = b[1] - y;
      const l1 = Math.hypot(d1x, d1y), l2 = Math.hypot(d2x, d2y); along += l1;
      if (l1) { d1x /= l1; d1y /= l1; } if (l2) { d2x /= l2; d2y /= l2; }
      let tx = d1x + d2x, ty = d1y + d2y; const l = Math.hypot(tx, ty) || 1; tx /= l; ty /= l;
      const m = Math.min(1.8, 1 / Math.max(.4, l1 && l2 ? tx * d1x + ty * d1y : 1));
      for (const s of [-1, 1]) {
        P[q * 3] = x; P[q * 3 + 1] = h || 0; P[q * 3 + 2] = -y; N[q * 2] = ty * m; N[q * 2 + 1] = tx * m; L[q * 3] = s * half; L[q * 3 + 1] = deep ? -half : half; L[q * 3 + 2] = along;
        C.forEach((c, k) => c.set(colors[k % colors.length], q * 3)); q++;
      }
      if (i) for (const v of [4, 3, 2, 3, 1, 2]) I[o++] = q - v;
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(P, 3));
  g.setAttribute('side', new THREE.BufferAttribute(N, 2));
  g.setAttribute('across', new THREE.BufferAttribute(L, 3));
  C.forEach((c, k) => g.setAttribute('c' + k, new THREE.BufferAttribute(c, 3, true)));
  g.setIndex(new THREE.BufferAttribute(I, 1));
  const m = new THREE.Mesh(lean(g), material); m.frustumCulled = false;
  return m;
}

/** For everything flat on the ground: draw it behind all that is already there. Buildings come first, so the ground they hide costs nothing. */
export function floored(m) {
  const back = 'gl_Position.z = gl_Position.w * .999999 - .05;';   // the last part keeps rounding from cutting off the near end of very large triangles; it must stay under twice camera.near
  m.depthTest = true; m.depthWrite = false; m.flat = true;   // flat: for hills.js
  if (m.isShaderMaterial) { const end = m.vertexShader.lastIndexOf('}'); m.vertexShader = m.vertexShader.slice(0, end) + ' ' + back + ' }'; }
  else { const was = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { was.call(m, s, r); s.vertexShader = s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n' + back); }; }
  return m;
}
export function ribbonMaterial({ track = false, color = '#fff', min = 2500, lift = 0, opacity = 1, glow = false, up = null, lines = false } = {}) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide, transparent: opacity < 1, defines: { ...(track ? { TRACK: 1 } : {}), ...(up ? { UP: 1 } : {}), ...(lines ? { LINES: 1 } : {}) },
    ...(track ? { blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } : {}),   // track can let the street under it show
    uniforms: { ...shared, uColor: { value: new THREE.Color(color) }, uMin: { value: min }, uLift: { value: lift }, uOpacity: { value: opacity }, uDim: { value: 0 }, uGlow: { value: glow ? 1 : 0 }, uThin: { value: 0 }, uWide: { value: .22 }, uFull: { value: 0 }, ...(up ? { uGone: up } : {}), ...(track && !up ? { ...wet, uCutFar: reach } : {}) },
    vertexShader: `attribute vec2 side; attribute vec3 across; uniform float uMin, uLift; varying vec3 vA; varying float vD, vS, vDeep;
      #if defined(UP) || defined(TRACK)
        varying vec3 vW;
      #endif
      #ifdef TRACK
        attribute vec3 c0, c1, c2; varying vec3 v0, v1, v2;
      #endif
      void main() {
        vec3 p = position; vD = distance(cameraPosition, p); vS = max(1., vD / uMin);
        p.xz += side * across.x * vS; p.y += uLift; vA = vec3(across.x, abs(across.y), across.z); vDeep = step(across.y, 0.);   // a negative width marks a tunnel
        #if defined(UP) || defined(TRACK)
          vW = p;
        #endif
        #ifdef TRACK
          v0 = c0; v1 = c1; v2 = c2;
        #endif
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.);
      }`,
    fragmentShader: `${HAZE} uniform vec3 uColor; uniform float uOpacity, uDim, uGlow, uThin, uWide, uFull; varying vec3 vA; varying float vD, vS, vDeep;
      #ifdef TRACK
        varying vec3 v0, v1, v2;
      #endif
      #if defined(UP) || defined(TRACK)
        varying vec3 vW;
      #endif
      #ifdef UP
        uniform float uGone;
      #elif defined(TRACK)
        ${OVER} uniform float uCutFar;
      #endif
      float band(float x, float at, float w, float aa) { return 1. - smoothstep(w, w + aa, abs(x - at)); }
      void main() {
        #ifdef UP
          if (distance(vW, cameraPosition) < uGone) discard;   // viaduct.js draws the line there
        #endif
        vec3 c = uColor; float solid = uOpacity;
        #if defined(TRACK) && !defined(UP)
          if (vDeep < .5 && vW.y < -.3 && distance(vW, cameraPosition) < uCutFar) discard;   // in an open cut: cuts.js draws the tracks there
        #endif
        #ifdef TRACK
          float x = vA.x, h = vA.y, aa = fwidth(x) + .001;
          vec3 bed = mix(vec3(.10, .11, .13), vec3(.25, .27, .29), uDay), rail = mix(vec3(.36, .38, .42), vec3(.62, .63, .64), uDay);
          #ifdef UP
            bed = mix(vec3(.075, .075, .08), vec3(.165, .15, .135), uDay); rail *= .5;
          #endif
          float ties = step(.5, fract(vA.z / 1.4)) * (1. - smoothstep(.15, .5, fwidth(vA.z)));
          c = bed * (1. - .22 * ties);
          float r = band(abs(abs(x) - 2.), .72, .07, aa);
          if (h > 6.) r = max(r, band(abs(abs(x) - 6.), .72, .07, aa));
          c = mix(c, rail, r * (1. - smoothstep(.4, 1.2, aa)));
          vec3 rim = mix(vec3(.45), vec3(.96), uDay);
          #ifdef UP
            rim *= .38;
          #endif
          c = mix(c, rim, band(abs(x), h - .35, .16, aa) * (1. - smoothstep(.8, 2.5, aa)));
          float u = (x / h * .5 + .5) * 3.; vec3 line = u < 1. ? v0 : u < 2. ? v1 : v2;
          line = pow(line, vec3(2.2)) * mix(.75, 1., uDay);
          c = mix(c, line, max(smoothstep(1.05, 2.6, vS), uFull) * .92);
          c = mix(c, uHaze * .8, uDim * .75);
          // On a street seen from close by: only its rails and its colours, as if through the road.
          float edge = band(abs(x), h - .30, max(.22, uWide), aa); solid = mix(1., max(max(.10, .34 * r), .85 * edge), uThin); c = mix(c, mix(c, line, max(edge, .5)), uThin);
          #ifndef UP   // a tunnel under a river: nothing of its bed shows on the water, seen from close by
            solid *= mix(1., smoothstep(.2, .6, land(vW)), uThin);
          #endif
          #ifdef LINES
            c = mix(line, vec3(dot(line, vec3(.3, .6, .1))), .18 * uDay); solid = mix(.8, .5, uDay) * uThin * band(abs(x), h - .30, uWide, aa) * mix(.16, mix(mix(1., .47, uDay), 1., smoothstep(600., 2000., cameraPosition.y)), smoothstep(5., 45., cameraPosition.y));   // a tint on the road by day, clearer from high up and at night, only a hint for those who stand in the street, where it would pass for road paint
          #endif
        #endif
        gl_FragColor = vec4(uGlow > .5 ? c : haze(c, vD), solid);
        #include <colorspace_fragment>
      }`,
  });
}

const rgb = hex => { const v = parseInt(hex.slice(1), 16); return [v >> 16, v >> 8 & 255, v & 255]; };

export class Tracks {
  /** `later`: leave the building to whoever goes through `work`, which stops between its parts, so that the page can draw. */
  constructor(net, small = false, later = false) { this.net = net; this.object = new THREE.Group(); this.work = this.build(net, small); if (!later) for (const _ of this.work); }
  *build(net, small) {
    this.viaduct = new Viaduct(net, shared, small); this.object.add(this.viaduct.object); yield;
    const low = [], high = [], walls = [], posts = new Map(); this.view = new THREE.Frustum();
    for (const t of net.tracks) { const { pts } = t;
      const half = t.lanes === 4 ? 8.6 : 4.4, colors = [...new Set(t.routes.map(r => net.routes[r].color))].slice(0, 3).map(rgb);
      const list = colors.length === 2 ? [colors[0], colors[1], colors[1]] : colors;
      // Split where the line leaves the street, because viaducts need depth and street track does not.
      let run = [pts[0]], up = null;   // up: 1 on a structure, -1 in a tunnel, 0 on the ground or in an open cut
      const flush = () => { if (run.length > 1) (up > 0 ? high : low).push({ pts: run, half, colors: list, deep: up < 0 }); };
      for (let i = 1; i < pts.length; i++) {
        const isUp = Math.max(pts[i][2], pts[i - 1][2]) > .4 ? 1 : pts[i][4] && pts[i - 1][4] ? -1 : 0;
        if (up !== null && isUp !== up) { flush(); run = [pts[i - 1]]; }
        up = isUp; run.push(pts[i]);
        if (isUp > 0) { const a = pts[i - 1], b = pts[i], how = build(t.routes, a[0], a[1], Math.max(a[2], b[2])), tone = new THREE.Color(how === 'steel' && !(a[3] && b[3]) ? paint(t.routes) : '#aea89c'); const bank = a[3] && b[3]; walls.push([a, b, half, tone, bank]); if (!bank && !((a[3] || b[3]) && Math.hypot(b[0] - a[0], b[1] - a[1]) < 40)) this.columns(posts, a, b, half, how === 'steel', tone); }
      }
      flush();
    } yield;
    this.ground = ribbon(low, ribbonMaterial({ track: true, min: 1900 }));
    floored(this.ground.material); this.ground.renderOrder = -10;
    this.lines = new THREE.Mesh(this.ground.geometry, floored(ribbonMaterial({ track: true, min: 1900, lines: true }))); this.lines.renderOrder = -10; this.lines.frustumCulled = false; this.lines.visible = false;   // in the streets: see sink()
    yield; this.deck = ribbon(high, ribbonMaterial({ track: true, min: 1900, lift: .05, up: this.viaduct.gone })); this.deck.renderOrder = -9.5;   // before the highlighted line
    yield; this.object.add(this.ground, this.lines, this.deck, this.sides(walls), this.piers = new THREE.Group()); yield; this.tiled = []; for (const v of [[this.ground, 1500, true], [this.deck, 1500, true], [this.side, 700]]) { this.tiled.push(Object.assign(new Tiled(...v), { bridge: 900 })); yield; } this.lines.material = [this.lines.material];
    const box = new THREE.BoxGeometry(1, 1, 1).translate(0, .5, 0), mat = this.concrete; box.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(72).fill(1), 3)); const at = new THREE.Matrix4(), p = new THREE.Vector3(), turn = new THREE.Quaternion(), size = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), tone = new THREE.Color(), e = at.elements;
    for (const list of posts.values()) {
      const n = list.length / 10, m = new THREE.InstancedMesh(box, mat, n), round = [Infinity, Infinity, -Infinity, -Infinity, 0]; for (let i = 0; i < n; i++) {
        const q = i * 10; m.setMatrixAt(i, at.compose(p.fromArray(list, q), turn.setFromAxisAngle(up, list[q + 3]), size.fromArray(list, q + 4))); m.setColorAt(i, tone.fromArray(list, q + 7));
         round[0] = Math.min(round[0], e[12] - 10); round[1] = Math.min(round[1], -e[14] - 10); round[2] = Math.max(round[2], e[12] + 10); round[3] = Math.max(round[3], -e[14] + 10); round[4] = Math.max(round[4], e[13] + e[5]);
      }
      once(m.instanceMatrix); once(m.instanceColor); m.boundingSphere = new THREE.Sphere(new THREE.Vector3((round[0] + round[2]) / 2, 0, -(round[1] + round[3]) / 2), 2000); m.userData.box = round; m.frustumCulled = false; m.castShadow = true; this.piers.add(m);
    }
  }
  /** Where streets are drawn, tracks at or under the ground lie below them, and only their colours show on top, as thin lines. `thin`: 0 to 1, D: how far away the camera is. */
  sink(real, streets, D) {   // `real`: how far the realistic look is switched on
    const thin = real * (1 - THREE.MathUtils.smoothstep(D, 1500, 2600));
    this.ground.material[0].uniforms.uThin.value = this.lines.material[0].uniforms.uThin.value = thin; this.lines.material[0].uniforms.uWide.value = .05 + .17 * THREE.MathUtils.smoothstep(D, 60, 400) + .55 * THREE.MathUtils.smoothstep(D, 700, 2200); this.ground.material[0].uniforms.uWide.value = this.lines.material[0].uniforms.uWide.value; this.ground.material[0].uniforms.uFull.value = real * THREE.MathUtils.smoothstep(D, 1300, 1700);
    this.lines.visible = streets && thin > 0 && (D > 150 || !!this.lit || this.viaduct.small); this.ground.renderOrder = streets && thin > 0 ? -13.5 : -10; this.ground.visible = !(streets && thin > .5 && D <= 150 && !this.lit && !this.viaduct.small);   // from the street the thin lines of the subway below read as stray paint: they show from 150 m on, or when a line is chosen
  }
  sides(walls) {
    walls = walls.filter(([a, b]) => Math.hypot(b[0] - a[0], b[1] - a[1])); const N = walls.length, P = new Float32Array(N * 24), C = new Float32Array(N * 24), I = new Uint32Array(N * 18), FACES = [0, 1, 2, 1, 3, 2, 4, 6, 5, 5, 6, 7, 2, 3, 6, 3, 7, 6]; let o = 0;
    walls.forEach(([a, b, half, tone, bank], k) => {
      const l = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = (b[1] - a[1]) / l * half, ny = -(b[0] - a[0]) / l * half;
      for (const s of [1, -1]) for (const y of [.5, -1.5]) for (const p of [a, b]) { C[o] = tone.r; P[o++] = p[0] + nx * s; C[o] = tone.g; P[o++] = bank && y < 0 ? 0 : Math.max(0, p[2] + y); C[o] = tone.b; P[o++] = -(p[1] + ny * s); }
      FACES.forEach((f, i) => { I[k * 18 + i] = k * 8 + f; });
    });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('color', new THREE.BufferAttribute(C, 3)); g.setIndex(new THREE.BufferAttribute(I, 1));
    this.concrete = new THREE.MeshLambertMaterial({ color: '#b9b2a6', flatShading: true, side: THREE.DoubleSide, vertexColors: true });
    this.concrete.onBeforeCompile = s => { s.uniforms.uGone = this.viaduct.gone; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <project_vertex>', `#include <project_vertex>\nvec4 w = vec4(transformed, 1.);\n#ifdef USE_INSTANCING\n w = instanceMatrix * w;\n#endif\nvW = (modelMatrix * w).xyz;`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; uniform float uGone;').replace('#include <color_fragment>', '#include <color_fragment>\nif (distance(vW, cameraPosition) < uGone) discard; diffuseColor.rgb *= 1.7;'); };   // the colour is that of the piers in main.js, by day about .55
    const m = this.side = new THREE.Mesh(lean(g), this.concrete); m.castShadow = true; m.frustumCulled = false; return m;
  }
  /** The files the detailed lines need: where the stairs are, and the streets, which columns stand clear of. */
  async start(base, roads) { const v = this.viaduct, get = f => fetch(base + f).then(r => { if (!r.ok) throw new Error(f); return r.json(); }); [v.doors, v.roads] = await Promise.all([get('stairs.json').catch(() => ({})), Promise.resolve(roads || get('streets.json')).catch(() => null)]); v.ready = true; }
  /** Draw the lines near the camera as they are built. */
  update(camera, on, budget) { const v = this.viaduct, more = v.update(camera, on && !!v.ready, budget); const near = this.piers.visible && v.gone.value < 200; this.side.castShadow = near || !v.small && this.piers.visible && camera.position.y > 300; for (const m of this.piers.children) m.castShadow = near; return more; }   // the detailed pieces throw none beyond 600 m
  /** Two columns and the beam on them every 15 m, by squares of 1400 m: place, turn, size and colour in ten numbers each. */
  columns(cells, a, b, half, steel, tone) {
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.round(L / 15)), yaw = Math.atan2(b[0] - a[0], -(b[1] - a[1]));
    for (let i = 0; i < n; i++) {
      const t = (i + .5) / n, x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t, h = a[2] + (b[2] - a[2]) * t - 1.5;
      if (h < 2 || carried(x, y)) continue;
      const k = Math.floor(x / 1400) + '_' + Math.floor(y / 1400); if (!cells.has(k)) cells.set(k, []);
      const list = cells.get(k), rx = (b[1] - a[1]) / (L || 1), ry = -(b[0] - a[0]) / (L || 1), w = footing(half), wide = steel ? .55 : 1.1;
      for (const s of [-1, 1]) list.push(x + rx * w * s, 0, -(y + ry * w * s), yaw, wide, h, wide, tone.r, tone.g, tone.b);
      list.push(x, h - .9, -y, yaw, half * 2 - .6, 1, .9, tone.r, tone.g, tone.b);
    }
  }
  /** Before each picture: leave out what is out of sight or too thin to be seen. `cover` knows what the houses hide. */
  cull(camera, D, cover) {
    const { planes } = this.view.setFromProjectionMatrix((this.mix ||= new THREE.Matrix4()).multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)), x = camera.position.x, y = -camera.position.z, up = camera.position.y, far = 3000 + D, hole = this.viaduct.gone.value, [ground, deck, side] = this.tiled;
    const sees = (b, far, more = 0) => { const d = gap(b, x, y), wide = more && more + d * .006; return d < far && within(planes, b[0] - wide, b[1] - wide, b[2] + wide, b[3] + wide, b[4]) && !(D < 1500 && cover?.box(b[0] - wide, b[1] - wide, b[2] + wide, b[3] + wide, b[4])); };   // lines grow wider with the distance
    const inside = b => hole > 0 && Math.hypot(Math.max(Math.abs(b[0] - x), Math.abs(b[2] - x)), Math.max(Math.abs(b[1] - y), Math.abs(b[3] - y)), up) < hole;   // there viaduct.js draws the line
    ground.pick(b => sees(b, 1e9, 14)); deck.pick(b => sees(b, 1e9, 14), inside); side.pick(b => sees(b, D < 9000 ? far * 1.6 : 1e9), inside); if (this.piers.visible) for (const m of this.piers.children) m.visible = !inside(m.userData.box) && sees(m.userData.box, far);
  }
  /** Before each shadow map: all that can throw a shadow into it. */
  shade({ planes }) { const sees = b => within(planes, b[0], b[1], b[2], b[3], b[4]); if (this.side.castShadow) this.tiled[2].pick(sees); for (const m of this.piers.children) m.visible = sees(m.userData.box); }
  /** Draw one route bright and everything else faint; null puts it back. */
  highlight(route) {
    if (this.lit) { this.object.remove(this.lit); for (const m of this.lit.children) { m.geometry.dispose(); m.material.dispose(); } this.lit = null; }
    for (const m of [this.ground, this.lines, this.deck]) m.material[0].uniforms.uDim.value = route ? 1 : 0;
    if (!route) return;
    // What lies in a tunnel is painted on the ground at its true depth, as if seen through the road; the rest runs on top of its tracks.
    const open = [], deep = [], { color } = this.net.routes[route]; for (const t of this.net.tracks) { if (!t.routes.some(r => serves(route, r))) continue; const { pts } = t; let run = [pts[0]], was = null; const flush = () => { if (run.length > 1) (was ? deep : open).push({ pts: run, half: 3 }); }; for (let i = 1; i < pts.length; i++) { const is = !!(pts[i][4] && pts[i - 1][4]); if (was !== null && is !== was) { flush(); run = [pts[i - 1]]; } was = is; run.push(pts[i]); } flush(); }
    const m = this.lit = new THREE.Group(); if (deep.length) { const d = ribbon(deep, floored(ribbonMaterial({ color, min: 900, glow: true }))); d.renderOrder = -9; m.add(d); }
    if (open.length) { const o = ribbon(open, ribbonMaterial({ color, min: 900, lift: .2, glow: true })); o.material.depthWrite = false; o.renderOrder = -9; o.material.vertexShader = o.material.vertexShader.replace(/}\s*$/, ' gl_Position.z -= gl_Position.w * 1e-4; }'); m.add(o); }   // a little in front of the track it lies on
    this.object.add(m);
  }
}

// --- trains -------------------------------------------------------------------
function carGeometry(simple = false) {
  const S = simple ? [[-1.5, .55], [-1.5, 3.1], [-.95, 3.85], [.95, 3.85], [1.5, 3.1], [1.5, .55]] : [[-1.4, .55], [-1.5, 1.1], [-1.5, 3.1], [-1.25, 3.6], [-.6, 3.85], [.6, 3.85], [1.25, 3.6], [1.5, 3.1], [1.5, 1.1], [1.4, .55]];
  const P = [], N = [];
  S.forEach((a, i) => {
    if (simple && i === 5) return; const b = S[(i + 1) % S.length], nx = -(b[1] - a[1]), ny = b[0] - a[0], l = Math.hypot(nx, ny);
    for (const [p, z] of [[a, 0], [b, 0], [b, 1], [a, 0], [b, 1], [a, 1]]) { P.push(p[0], p[1], z); N.push(nx / l, ny / l, 0); }
  });
  for (const [z, s] of [[0, -1], [1, 1]]) for (let i = 1; i < S.length - 1; i++)
    for (const k of s > 0 ? [0, i + 1, i] : [0, i, i + 1]) { P.push(S[k][0], S[k][1], z); N.push(0, 0, s); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  return g;
}

export class Trains {
  constructor(net, small = false, max = 9500) {
    this.net = net; this.max = max; this.small = small; this.real = false; this.object = new THREE.Group();   // `real`: whether cars near the camera get their real shape
    this.reach = small ? 300 : 450; this.fine = small ? 70 : 115; this.kinds = []; this.shade = 0;
    const mat = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide });
    mat.onBeforeCompile = s => {
      s.uniforms.uDay = shared.uDay;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float ends; varying vec3 vP, vN0; varying float vEnds;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvP = position; vN0 = normal; vEnds = ends;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uDay; varying vec3 vP, vN0; varying float vEnds; float lamp;')
        .replace('#include <color_fragment>', `#include <color_fragment>
          lamp = 0.; vec3 glass = vec3(.045, .055, .07); float fine = 1. - smoothstep(.12, .5, fwidth(vP.y));
          if (abs(vN0.z) > .5) {
            bool cab = vN0.z > 0. ? mod(vEnds, 2.) > .5 : vEnds > 1.5;
            diffuseColor.rgb = vec3(.03, .033, .04);
            if (cab) {
              if (vP.y > 3.2) diffuseColor.rgb = vColor.rgb;
              float l = 1. - smoothstep(.13, .2, distance(vec2(abs(vP.x), vP.y), vec2(1.02, 1.35)));
              vec3 lampColor = vN0.z > 0. ? vec3(1., .96, .82) : vec3(1., .08, .05);
              diffuseColor.rgb = mix(diffuseColor.rgb, lampColor, l); lamp = l;
            }
          } else {
            if (vP.y < 1.05) diffuseColor.rgb = vec3(.09, .095, .1);
            else if (vP.y < 3.1) {
              vec3 low = mix(diffuseColor.rgb, vec3(.78), .16);
              float z = fract(vP.z * 4. + .5), pane = smoothstep(.05, .07, z) * (1. - smoothstep(.93, .95, z));
              float w = step(1.95, vP.y) * step(vP.y, 2.85) * pane;
              diffuseColor.rgb = mix(low, glass, mix(.38 * step(1.7, vP.y), w, fine)); lamp = w * .85 * (1. - uDay);
            } else if (abs(vN0.x) > .5) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.8), .3);
          }`)
        .replace('#include <opaque_fragment>', `outgoingLight = mix(outgoingLight, abs(vN0.z) > .5 ? diffuseColor.rgb * 1.3 : vec3(1., .86, .58), lamp);
          outgoingLight += vColor.rgb * .28 * (1. - uDay) * step(3.1, vP.y);
          #include <opaque_fragment>`);
    };
    const m = this.mesh = new THREE.InstancedMesh(carGeometry(), mat, max);
    m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.frustumCulled = false; m.castShadow = true; this.object.add(m);
    let shown = 0; m.onBeforeShadow = () => { shown = m.count; m.count = this.shade; }; m.onAfterShadow = () => m.count = shown;   // a car with its real shape has the shadow of the plain one, kept at the end of the list
    // Cars further away have fewer corners and no shadow.
    this.afar = new THREE.InstancedMesh(carGeometry(true), mat, max); this.afar.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.afar.frustumCulled = false; this.object.add(this.afar); this.view = new THREE.Frustum();
    for (const v of [m, this.afar]) { v.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(max * 3), 3); v.ends = new THREE.InstancedBufferAttribute(new Float32Array(max), 1); v.geometry.setAttribute('ends', v.ends); } this.forms = [m.geometry, carGeometry(true).setAttribute('ends', m.ends)];
    this.colors = new Map(Object.entries(net.routes).map(([k, r]) => [k, new THREE.Color(r.color)]));
    this.a = {}; this.b = {}; this.solid = false; this.ghosts(small ? 3500 : 6000);
  }

  /** Cars in a tunnel: painted on the ground like the streets, at their true depth, as if the road above them were of dark glass. So houses hide them, roads do not, and they cast no shadow. `solid`, from main.js: whether the ground has a depth of its own (hills.js) and can hide what goes down into it. */
  ghosts(most) {
    const g = new THREE.InstancedBufferGeometry(), plain = carGeometry(true); for (const k of ['position', 'normal']) g.setAttribute(k, plain.attributes[k]); const list = (name, n) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(most * n), n); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); return a; };
    const m = this.ghost = new THREE.Mesh(g, floored(new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: shared, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
      vertexShader: `attribute vec4 from, to, tone; varying vec3 vP, vN, vTone, vW; varying float vSeen, vD;   // from: its tail and how wide it is drawn, to: the way to its nose and how high, tone: colour and how clearly it shows
      void main() { vec3 ahead = normalize(vec3(to.x, 0., to.z)), right = vec3(-ahead.z, 0., ahead.x), p = from.xyz + right * position.x * from.w + vec3(0., position.y * to.w, 0.) + to.xyz * position.z; vP = position; vN = right * normal.x / from.w + vec3(0., normal.y / to.w, 0.) + ahead * normal.z; vTone = tone.rgb; vSeen = tone.a; vW = p; vD = distance(p, cameraPosition); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`,
      fragmentShader: `${HAZE} varying vec3 vP, vN, vTone, vW; varying float vSeen, vD;
      void main() { if (dot(vN, cameraPosition - vW) <= 0.) discard; float top = smoothstep(.2, .7, normalize(vN).y), fine = 1. - smoothstep(.1, .6, fwidth(vP.x)), rim = smoothstep(1.38, 1.1, abs(vP.x));
        vec3 c = vTone * mix(.55, .95, top) * mix(1.25, 1., uDay); c = mix(c, c * .6, top * fine * (1. - smoothstep(.25, .4, abs(vP.x)))); float pane = step(.3, fract(vP.z * 8.)) * step(1.95, vP.y) * step(vP.y, 2.85) * (1. - top) * fine; c = mix(c, mix(vec3(1., .86, .58), vec3(.9), uDay), pane * .5);
        c = mix(c, vec3(.02, .022, .026), (1. - rim) * top * .8);   // dark along its edges, as down in a shaft
        gl_FragColor = vec4(haze(c, vD), vSeen * mix(.85, 1., top)); #include <colorspace_fragment>
      }` }))); m.material.fragmentShader = m.material.fragmentShader.replace(' #include <colorspace', '\n#include <colorspace'); m.frustumCulled = false; m.renderOrder = -8.5; m.visible = false; g.instanceCount = 0; m.from = list('from', 4); m.to = list('to', 4); m.tone = list('tone', 4); m.most = most; this.object.add(m);
  }

  /** Point on the train's own track, d metres along the route. */
  place(p, d, scale, out) {
    at(p.shape, d, out); const lane = laneAt(p, d), l = (lane + swell(p, d, lane)) * scale;   // swell: tracks part round a platform in the middle (islands.js)
    out.x += out.ty * l; out.y -= out.tx * l; return out;
  }

  /** The lists of one kind of car: detailed and simpler. Made when the first one comes near. */
  kind(k) {
    if (this.kinds[k]) return this.kinds[k]; this.signs ||= new Signs(this.net.routes); const material = trainMaterial(k, this.signs, shared, this.reach);
    return this.kinds[k] = [[true, 90], [false, 400]].map(([fine, most]) => {
      const g = carShape(k, fine), m = new THREE.InstancedMesh(g, material, most); m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(most * 3), 3); m.instanceColor.setUsage(THREE.DynamicDrawUsage);
      const own = m.own = new THREE.InstancedBufferAttribute(new Float32Array(most * 4), 4); own.setUsage(THREE.DynamicDrawUsage); g.setAttribute('own', own); m.frustumCulled = false; m.receiveShadow = !this.small; m.count = 0; m.most = most; this.object.add(m); return m;
    });
  }
  /** The shine of head and tail lights in the dark. */
  gleams() {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.spots = new THREE.InstancedBufferAttribute(new Float32Array(1600 * 4), 4); this.spots.setUsage(THREE.DynamicDrawUsage); g.setAttribute('spot', this.spots); g.instanceCount = 0;
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uDay: shared.uDay }, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
      vertexShader: `attribute vec4 spot; uniform float uDay; varying vec2 vAt; varying vec3 vLight; void main() { vAt = position.xy; float far = distance(spot.xyz, cameraPosition), size = abs(spot.w), big = max(1.3 * size, far * .0065); vec3 to = normalize(cameraPosition - spot.xyz), side = normalize(cross(vec3(0., 1., 0.), to));
        vLight = (spot.w > 0. ? vec3(1., .93, .76) : vec3(1., .07, .04) * .8) * (1. - uDay) * (1. - smoothstep(1800., 3000., far)) * .75; gl_Position = projectionMatrix * viewMatrix * vec4(spot.xyz + to * .6 + (side * position.x + cross(to, side) * position.y) * big, 1.); }`,
      fragmentShader: `varying vec2 vAt; varying vec3 vLight; void main() { float d = min(length(vAt), 1.); gl_FragColor = vec4(vLight * (1. - d) * (1. - d) * (.3 + .7 * (1. - d)), 1.); }` }));
    m.frustumCulled = false; m.renderOrder = 4; this.object.add(m); return m;
  }

  /** `cover` knows what the houses hide; it and the camera are those of the picture before, so there is some room to spare. */
  update(trains, camera, only, goal = 1000, cover = null, chosen = null, force = false) {
    this.mesh.geometry = this.forms[+(this.real && goal > 400)];   // from there on its bevels, 25 cm wide, are under a pixel, in the view as in the shadow
    this.mesh.castShadow = goal < 1500;   // from higher up the shadows stay as they are while the view does (see next() in light.js), and trains would leave theirs behind
    const M = this.mesh.instanceMatrix.array, C = this.mesh.instanceColor.array, E = this.mesh.ends.array, FM = this.afar.instanceMatrix.array, FC = this.afar.instanceColor.array, FE = this.afar.ends.array, { a, b } = this, room = 900, near = this.near ||= new Float32Array(room * 20), e = camera.matrixWorld.elements, dark = this.real && shared.uDay.value < .6;
    const cx = camera.position.x, cy = camera.position.y, cz = camera.position.z, rise = THREE.MathUtils.smoothstep(cy, 45, 130), { planes } = this.view.setFromProjectionMatrix((this.mix ||= new THREE.Matrix4()).multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)), shady = goal <= 1500 ? goal + Math.max(260, goal * .95) * 1.1 + 60 : 0; let n = 0, f = 0, close = 0, lamps = 0, low = 0; const { from: GF, to: GT, tone: GC } = this.ghost; for (const k of this.kinds) if (k) k[0].count = k[1].count = 0; if (this.signs) this.signs.clock++; if (dark) this.gleam ||= this.gleams();
    const lamp = (x, y, z, dx, dz, w, white) => { if ((cx - x) * dx + (cz - z) * dz < 0 || lamps >= 1598) return; const l = Math.hypot(dx, dz) || 1, S = this.spots.array; for (const s of [-1, 1]) { const o = lamps++ * 4; S[o] = x - dz / l * 1.1 * w * s; S[o + 1] = y + 1.4 * w; S[o + 2] = z + dx / l * 1.1 * w * s; S[o + 3] = white ? w : -w * .7; } };
    const sees = (x, y, X, Y, top) => within(planes, x, y, X, Y, top) && !cover?.box(x, y, X, Y, top);
    const w = this.stood ||= new THREE.Vector3(), jump = w.distanceTo(camera.position) > 100; w.copy(camera.position);   // after a jump all wake up
    for (const t of trains) {
      if (t.rest > 0) { if (jump || force) t.rest = 0; else { t.rest--; if (!sees(...t.box)) continue; } }
      const p = t.run.pattern; this.place(p, t.d, 1, a);
      const D = Math.hypot(a.x - cx, a.h - cy, -a.y - cz), w = trainScale(this.real ? Math.min(D, Math.max(5000, goal * 2)) : D), ls = trackScale(D);   // trains grow with the distance to stay in sight, but now that the horizon is clear they would float there like barges
      this.place(p, t.d, ls, a); const buried = under(p, t.d); Object.assign(t.pos, { x: a.x, y: a.h + 4 * (buried ? 1 + (w - 1) * .25 : w), z: -a.y, tx: a.tx, ty: a.ty, D, deep: rise < .5 && t !== chosen && buried });
      if (only && !serves(only, t.run.route)) continue;
      const wide = p.length * Math.max(1, ls * .5) + 40 + D * .08, top = a.h + 6 * w, down = Math.max(0, -a.h) * 3, seen = within(planes, a.x - wide - down, a.y - wide - down, a.x + wide + down, a.y + wide + down, top) && !(a.h > -2 && cover?.box(a.x - p.length - 9, a.y - p.length - 9, a.x + p.length + 9, a.y + p.length + 9, top));   // what lies in a tunnel shows through the road beside its place, so nothing is said to hide it
      if (!seen && D > shady + p.length) { if (!force && t !== chosen) { const r = p.length + 60; t.rest = 4 + p.i % 4; t.box = [a.x - r, a.y - r, a.x + r, a.y + r, top]; } continue; }   // it rests for a few pictures, unless the view turns to it
      const far = D > 5500, simple = D > shady + p.length, cars = far ? 3 : p.cars, len = p.length / cars, gap = far ? 0 : .55, col = this.colors.get(t.run.route) || this.colors.get(p.route), look = this.real && D < this.reach + p.length;
      if (look) { const ms = performance.now(), i = t.info || t, stop = i.state === 'station' && !(i.left > 1.5); t.open = Math.max(0, Math.min(1, (t.open || 0) + (stop ? 1 : -1) * Math.min(.3, (ms - (t.opened || ms)) / 1500))); t.opened = ms; const isle = stop && this.net.stations[p.stops[i.next]]?.island; t.left = isle && leftSide(isle, laneAt(p, t.d)) ? 1 : stop ? 0 : t.left || 0; } else { t.open = 0; t.opened = 0; }   // doors slide open at a platform
      const at = t.info || t, parked = at.state === 'station' && (at.next === 0 || at.next === p.stops.length - 1);   // waiting at its first or last stop
      for (let c = 0; c < cars && n < this.max && f < this.max; c++) {
        this.place(p, t.d - c * len - gap / 2, ls, a); this.place(p, t.d - (c + 1) * len + gap / 2, ls, b);
        const dx = a.x - b.x, dy = a.h - b.h, dz = -(a.y - b.y), L = Math.hypot(dx, dz) || 1, deep = under(p, t.d - (c + .5) * len), mid = (a.h + b.h) / 2, h = 1 + (w - 1) * .7, kr = col.r, kg = col.g, kb = col.b, ends = (c === 0 ? 1 : 0) + (c === cars - 1 ? 2 : 0);
        if (deep && mid < (this.solid ? -.3 : -2)) {   // in its tunnel. Someone in the street sees nothing of it, unless it is the chosen one
          const clear = t === chosen ? .95 : rise * (parked && this.real ? .4 : .66) * (1 - Math.min(.3, -mid / 120)); if (clear > .02 && seen && low < this.ghost.most) { const o = low++ * 4, G = GF.array, H = GT.array, K = GC.array; G[o] = b.x; G[o + 1] = b.h; G[o + 2] = -b.y; G[o + 3] = w; H[o] = dx; H[o + 1] = dy; H[o + 2] = dz; H[o + 3] = 1 + (w - 1) * .25; K[o] = kr; K[o + 1] = kg; K[o + 2] = kb; K[o + 3] = clear; }
          if (!this.solid || w > 1.6 || mid < -5) continue;   // on its way down it is also drawn as it is, and the ground hides what is below
        }
        if (dark && D < 3000) { if (ends & 1) lamp(a.x, a.h, -a.y, dx, dz, w, true); if (ends & 2) lamp(b.x, b.h, -b.y, -dx, -dz, w, false); }
        // A car close by goes into the lists of its kind, and waits to be added to the plain ones for its shadow.
        let T = M, o = n * 16; const mx = (a.x + b.x) / 2 - cx, my = b.h - cy, mz = -(a.y + b.y) / 2 - cz, d = look ? Math.hypot(mx, my, mz) : 1e9, own = d < this.reach && close < 400, late = own || !seen; if (late) { if (close >= room) continue; T = near; o = close++ * 20; } else if (simple) { T = FM; o = f * 16; }
        // columns: right, up, forward (tail to nose), origin at the tail
        T[o] = -dz / L * w; T[o + 1] = 0; T[o + 2] = dx / L * w; T[o + 3] = 0;
        T[o + 4] = 0; T[o + 5] = h; T[o + 6] = 0; T[o + 7] = 0;
        T[o + 8] = dx; T[o + 9] = dy; T[o + 10] = dz; T[o + 11] = 0;
        T[o + 12] = b.x; T[o + 13] = b.h + .1; T[o + 14] = -b.y; T[o + 15] = 1;
        if (T === FM) { FC[f * 3] = kr; FC[f * 3 + 1] = kg; FC[f * 3 + 2] = kb; FE[f++] = ends; continue; }
        if (!late) { C[n * 3] = kr; C[n * 3 + 1] = kg; C[n * 3 + 2] = kb; E[n++] = ends; continue; }
        T[o + 16] = kr; T[o + 17] = kg; T[o + 18] = kb; T[o + 19] = ends; if (!own || !seen || -(mx * e[8] + my * e[9] + mz * e[10]) < -16) continue;   // behind the camera: only its shadow
        const q = this.kind(kindOf(t.run.route, p.carLength, c)), m = d < this.fine && q[0].count < q[0].most ? q[0] : q[1], i = m.count; if (i >= m.most) continue; m.count++;
        for (let k = 0; k < 16; k++) m.instanceMatrix.array[i * 16 + k] = T[o + k]; m.instanceColor.array[i * 3] = kr; m.instanceColor.array[i * 3 + 1] = kg; m.instanceColor.array[i * 3 + 2] = kb;
        const O = m.own.array; O[i * 4] = ends; O[i * 4 + 1] = this.signs.bullet(t.run.route); O[i * 4 + 2] = d < 220 ? this.signs.name(p.head) : 0; O[i * 4 + 3] = ((p.i * 7 + (t.run.dep?.[0] || 0) / 30 + c * 13) % 200 | 0) + 256 * Math.round((t.open || 0) * 15) + 4096 * (t.left || 0);
      }
    }
    this.mesh.count = n; let all = n; for (let k = 0; k < close && all < this.max; k++, all++) { const o = k * 20; for (let q = 0; q < 16; q++) M[all * 16 + q] = near[o + q]; for (let q = 0; q < 3; q++) C[all * 3 + q] = near[o + 16 + q]; E[all] = near[o + 19]; } this.shade = all;
    const send = (x, n) => { x.clearUpdateRanges(); x.addUpdateRange(0, n * x.itemSize); x.needsUpdate = true; };
    for (const [m, n] of [[this.mesh, all], [this.afar, f]]) { m.visible = n > 0; if (n) for (const x of [m.instanceMatrix, m.instanceColor, m.ends]) send(x, n); } this.afar.count = f;
    for (const k of this.kinds) if (k) for (const m of k) { m.visible = m.count > 0; if (m.count) for (const x of [m.instanceMatrix, m.instanceColor, m.own]) send(x, m.count); }
    { const { ghost: m } = this; m.visible = low > 0; m.geometry.instanceCount = low; if (low) for (const x of [GF, GT, GC]) send(x, low); }
    if (this.gleam) { this.gleam.visible = lamps > 0; this.gleam.geometry.instanceCount = lamps; if (lamps) send(this.spots, lamps); }
  }
}
