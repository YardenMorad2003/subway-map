// Tracks, viaducts and trains.
import * as THREE from 'three';
import { at, laneAt, serves } from './network.js';
import { light } from './light.js';

/** Shared by every material we write ourselves, so haze and daylight stay in step. */
export const shared = { uHaze: { value: new THREE.Color() }, uHazeNear: { value: 1 }, uHazeFar: { value: 1 }, uDay: { value: 1 }, ...light };
const HAZE = `uniform vec3 uHaze; uniform float uHazeNear, uHazeFar, uDay;
  vec3 haze(vec3 c, float d) { return mix(c, uHaze, smoothstep(uHazeNear, uHazeFar, d)); }`;

export const trackScale = d => Math.max(1, d / 1900);
export const trainScale = d => Math.max(1, Math.pow(d / 520, .86));

/** A flat strip along each line. The shader widens it with distance so it never vanishes. */
export function ribbon(lines, material) {
  const P = [], N = [], L = [], C = [[], [], []], I = [];
  for (const { pts, half, colors } of lines) {
    const n = pts.length; if (n < 2) continue;
    let along = 0;
    for (let i = 0; i < n; i++) {
      const [x, y, h] = pts[i], a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)];
      let d1x = x - a[0], d1y = y - a[1], d2x = b[0] - x, d2y = b[1] - y;
      const l1 = Math.hypot(d1x, d1y), l2 = Math.hypot(d2x, d2y); along += l1;
      if (l1) { d1x /= l1; d1y /= l1; } if (l2) { d2x /= l2; d2y /= l2; }
      let tx = d1x + d2x, ty = d1y + d2y; const l = Math.hypot(tx, ty) || 1; tx /= l; ty /= l;
      const m = Math.min(1.8, 1 / Math.max(.4, l1 && l2 ? tx * d1x + ty * d1y : 1));
      for (const s of [-1, 1]) {
        P.push(x, h || 0, -y); N.push(ty * m, tx * m); L.push(s * half, half, along);
        if (colors) for (let k = 0; k < 3; k++) C[k].push(...colors[k % colors.length]);
      }
      if (i) { const q = P.length / 3; I.push(q - 4, q - 3, q - 2, q - 3, q - 1, q - 2); }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('side', new THREE.Float32BufferAttribute(N, 2));
  g.setAttribute('across', new THREE.Float32BufferAttribute(L, 3));
  C.forEach((c, k) => c.length && g.setAttribute('c' + k, new THREE.Uint8BufferAttribute(c, 3, true)));
  g.setIndex(I);
  const m = new THREE.Mesh(g, material); m.frustumCulled = false;
  return m;
}

/** For everything flat on the ground: draw it behind all that is already there. Buildings come first, so the ground they hide costs nothing. */
export function floored(m) {
  const back = 'gl_Position.z = gl_Position.w * .999999;'; m.depthTest = true; m.depthWrite = false;
  if (m.isShaderMaterial) { const end = m.vertexShader.lastIndexOf('}'); m.vertexShader = m.vertexShader.slice(0, end) + ' ' + back + ' }'; }
  else { const was = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { was.call(m, s, r); s.vertexShader = s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n' + back); }; }
  return m;
}
export function ribbonMaterial({ track = false, color = '#fff', min = 2500, lift = 0, opacity = 1, glow = false } = {}) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide, transparent: opacity < 1, defines: track ? { TRACK: 1 } : {},
    ...(track ? { blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor } : {}),   // track can let the street under it show
    uniforms: { ...shared, uColor: { value: new THREE.Color(color) }, uMin: { value: min }, uLift: { value: lift }, uOpacity: { value: opacity }, uDim: { value: 0 }, uGlow: { value: glow ? 1 : 0 }, uThin: { value: 0 } },
    vertexShader: `attribute vec2 side; attribute vec3 across; uniform float uMin, uLift; varying vec3 vA; varying float vD, vS;
      #ifdef TRACK
        attribute vec3 c0, c1, c2; varying vec3 v0, v1, v2;
      #endif
      void main() {
        vec3 p = position; vD = distance(cameraPosition, p); vS = max(1., vD / uMin);
        p.xz += side * across.x * vS; p.y += uLift; vA = across;
        #ifdef TRACK
          v0 = c0; v1 = c1; v2 = c2;
        #endif
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.);
      }`,
    fragmentShader: `${HAZE} uniform vec3 uColor; uniform float uOpacity, uDim, uGlow, uThin; varying vec3 vA; varying float vD, vS;
      #ifdef TRACK
        varying vec3 v0, v1, v2;
      #endif
      float band(float x, float at, float w, float aa) { return 1. - smoothstep(w, w + aa, abs(x - at)); }
      void main() {
        vec3 c = uColor; float solid = uOpacity;
        #ifdef TRACK
          float x = vA.x, h = vA.y, aa = fwidth(x) + .001;
          vec3 bed = mix(vec3(.10, .11, .13), vec3(.25, .27, .29), uDay), rail = mix(vec3(.36, .38, .42), vec3(.62, .63, .64), uDay);
          float ties = step(.5, fract(vA.z / 1.4)) * (1. - smoothstep(.15, .5, fwidth(vA.z)));
          c = bed * (1. - .22 * ties);
          float r = band(abs(abs(x) - 2.), .72, .07, aa);
          if (h > 6.) r = max(r, band(abs(abs(x) - 6.), .72, .07, aa));
          c = mix(c, rail, r * (1. - smoothstep(.4, 1.2, aa)));
          c = mix(c, mix(vec3(.45), vec3(.96), uDay), band(abs(x), h - .35, .16, aa) * (1. - smoothstep(.8, 2.5, aa)));
          float u = (x / h * .5 + .5) * 3.; vec3 line = u < 1. ? v0 : u < 2. ? v1 : v2;
          line = pow(line, vec3(2.2)) * mix(.75, 1., uDay);
          c = mix(c, line, smoothstep(1.05, 2.6, vS) * .92);
          c = mix(c, uHaze * .8, uDim * .75);
          // On a street seen from close by: only its rails and its colours, as if through the road.
          float edge = band(abs(x), h - .30, .22, aa); solid = mix(1., max(max(.10, .34 * r), .85 * edge), uThin); c = mix(c, mix(c, line, max(edge, .5)), uThin);
        #endif
        gl_FragColor = vec4(uGlow > .5 ? c : haze(c, vD), solid);
        #include <colorspace_fragment>
      }`,
  });
}

const rgb = hex => { const v = parseInt(hex.slice(1), 16); return [v >> 16, v >> 8 & 255, v & 255]; };

export class Tracks {
  constructor(net) {
    this.net = net; this.object = new THREE.Group();
    const low = [], high = [], walls = [], posts = new Map();
    for (const t of net.tracks) {
      const half = t.lanes === 4 ? 8.6 : 4.4, colors = [...new Set(t.routes.map(r => net.routes[r].color))].slice(0, 3).map(rgb);
      const list = colors.length === 2 ? [colors[0], colors[1], colors[1]] : colors;
      // Split where the line leaves the street, because viaducts need depth and street track does not.
      let run = [t.pts[0]], up = null;
      const flush = () => { if (run.length > 1) (up ? high : low).push({ pts: run, half, colors: list }); };
      for (let i = 1; i < t.pts.length; i++) {
        const isUp = Math.max(t.pts[i][2], t.pts[i - 1][2]) > .4;
        if (up !== null && isUp !== up) { flush(); run = [t.pts[i - 1]]; }
        up = isUp; run.push(t.pts[i]);
        if (isUp) { walls.push([t.pts[i - 1], t.pts[i], half]); this.columns(posts, t.pts[i - 1], t.pts[i], half); }
      }
      flush();
    }
    this.ground = ribbon(low, ribbonMaterial({ track: true, min: 1900 }));
    floored(this.ground.material); this.ground.renderOrder = -10;
    this.deck = ribbon(high, ribbonMaterial({ track: true, min: 1900, lift: .05 })); this.deck.renderOrder = -9.5;   // before the highlighted line
    this.object.add(this.ground, this.deck, this.sides(walls), this.piers = new THREE.Group());
    const box = new THREE.BoxGeometry(1, 1, 1).translate(0, .5, 0), mat = this.concrete;
    for (const list of posts.values()) {
      const m = new THREE.InstancedMesh(box, mat, list.length); list.forEach((x, i) => m.setMatrixAt(i, x));
      m.computeBoundingSphere(); m.castShadow = true; this.piers.add(m);
    }
  }
  sides(walls) {
    const P = [], I = [];
    for (const [a, b, half] of walls) {
      const l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (!l) continue;
      const nx = (b[1] - a[1]) / l * half, ny = -(b[0] - a[0]) / l * half;
      const q = P.length / 3;
      for (const [p, s, y] of [[a, 1, .5], [b, 1, .5], [a, 1, -1.5], [b, 1, -1.5], [a, -1, .5], [b, -1, .5], [a, -1, -1.5], [b, -1, -1.5]])
        P.push(p[0] + nx * s, Math.max(0, p[2] + y), -(p[1] + ny * s));
      I.push(q, q + 1, q + 2, q + 1, q + 3, q + 2, q + 4, q + 6, q + 5, q + 5, q + 6, q + 7, q + 2, q + 3, q + 6, q + 3, q + 7, q + 6);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I);
    this.concrete = new THREE.MeshLambertMaterial({ color: '#b9b2a6', flatShading: true, side: THREE.DoubleSide });
    const m = new THREE.Mesh(g, this.concrete); m.castShadow = true; m.frustumCulled = false; return m;
  }
  columns(cells, a, b, half) {
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.round(L / 17)), yaw = Math.atan2(b[0] - a[0], -(b[1] - a[1]));
    for (let i = 0; i < n; i++) {
      const t = (i + .5) / n, x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t, h = a[2] + (b[2] - a[2]) * t - 1.5;
      if (h < 2) continue;
      const k = Math.floor(x / 2500) + '_' + Math.floor(y / 2500); if (!cells.has(k)) cells.set(k, []);
      const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw), rx = (b[1] - a[1]) / (L || 1), ry = -(b[0] - a[0]) / (L || 1), w = half - 1.1;
      for (const s of [-1, 1]) cells.get(k).push(new THREE.Matrix4().compose(new THREE.Vector3(x + rx * w * s, 0, -(y + ry * w * s)), q, new THREE.Vector3(.9, h, .9)));
      cells.get(k).push(new THREE.Matrix4().compose(new THREE.Vector3(x, h - .9, -y), q, new THREE.Vector3(half * 2 - .6, 1, .9)));
    }
  }
  /** Draw one route bright and everything else faint; null puts it back. */
  highlight(route) {
    if (this.lit) { this.object.remove(this.lit); this.lit.geometry.dispose(); this.lit.material.dispose(); this.lit = null; }
    for (const m of [this.ground, this.deck]) m.material.uniforms.uDim.value = route ? 1 : 0;
    if (!route) return;
    const lines = this.net.tracks.filter(t => t.routes.some(r => serves(route, r))).map(t => ({ pts: t.pts, half: 3 }));
    const m = this.lit = ribbon(lines, ribbonMaterial({ color: this.net.routes[route].color, min: 900, lift: .2, glow: true }));
    m.material.depthWrite = false; m.renderOrder = -9; m.material.vertexShader = m.material.vertexShader.replace(/}\s*$/, ' gl_Position.z -= gl_Position.w * 1e-4; }');   // a little in front of the track it lies on
    this.object.add(m);
  }
}

// --- trains -------------------------------------------------------------------
function carGeometry() {
  const S = [[-1.4, .55], [-1.5, 1.1], [-1.5, 3.1], [-1.25, 3.6], [-.6, 3.85], [.6, 3.85], [1.25, 3.6], [1.5, 3.1], [1.5, 1.1], [1.4, .55]];
  const P = [], N = [];
  S.forEach((a, i) => {
    const b = S[(i + 1) % S.length], nx = -(b[1] - a[1]), ny = b[0] - a[0], l = Math.hypot(nx, ny);
    for (const [p, z] of [[a, 0], [b, 0], [b, 1], [a, 0], [b, 1], [a, 1]]) { P.push(p[0], p[1], z); N.push(nx / l, ny / l, 0); }
  });
  for (const [z, s] of [[0, -1], [1, 1]]) for (let i = 1; i < S.length - 1; i++)
    for (const k of s > 0 ? [0, i + 1, i] : [0, i, i + 1]) { P.push(S[k][0], S[k][1], z); N.push(0, 0, s); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  return g;
}

export class Trains {
  constructor(net, max = 9500) {
    this.net = net; this.max = max;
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
    m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.frustumCulled = false; m.castShadow = true;
    m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(max * 3), 3);
    this.ends = new THREE.InstancedBufferAttribute(new Float32Array(max), 1); m.geometry.setAttribute('ends', this.ends);
    this.colors = new Map(Object.entries(net.routes).map(([k, r]) => [k, new THREE.Color(r.color)]));
    this.a = {}; this.b = {};
  }

  /** Point on the train's own track, d metres along the route. */
  place(p, d, scale, out) {
    at(p.shape, d, out); const l = laneAt(p, d) * scale;
    out.x += out.ty * l; out.y -= out.tx * l; return out;
  }

  update(trains, camera, only) {
    const M = this.mesh.instanceMatrix.array, C = this.mesh.instanceColor.array, E = this.ends.array, { a, b } = this;
    const cx = camera.position.x, cy = camera.position.y, cz = camera.position.z; let n = 0;
    for (const t of trains) {
      const p = t.run.pattern; this.place(p, t.d, 1, a);
      const D = Math.hypot(a.x - cx, a.h - cy, -a.y - cz), w = trainScale(D), ls = trackScale(D);
      this.place(p, t.d, ls, a); Object.assign(t.pos, { x: a.x, y: a.h + 4 * w, z: -a.y, tx: a.tx, ty: a.ty, D });
      if (only && !serves(only, t.run.route)) continue;
      const far = D > 5500, cars = far ? 3 : p.cars, len = p.length / cars, gap = far ? 0 : .55, col = this.colors.get(t.run.route) || this.colors.get(p.route);
      for (let c = 0; c < cars && n < this.max; c++, n++) {
        this.place(p, t.d - c * len - gap / 2, ls, a); this.place(p, t.d - (c + 1) * len + gap / 2, ls, b);
        const dx = a.x - b.x, dy = a.h - b.h, dz = -(a.y - b.y), L = Math.hypot(dx, dz) || 1, o = n * 16, h = 1 + (w - 1) * .7;
        // columns: right, up, forward (tail to nose), origin at the tail
        M[o] = -dz / L * w; M[o + 1] = 0; M[o + 2] = dx / L * w; M[o + 3] = 0;
        M[o + 4] = 0; M[o + 5] = h; M[o + 6] = 0; M[o + 7] = 0;
        M[o + 8] = dx; M[o + 9] = dy; M[o + 10] = dz; M[o + 11] = 0;
        M[o + 12] = b.x; M[o + 13] = b.h + .1; M[o + 14] = -b.y; M[o + 15] = 1;
        C[n * 3] = col.r; C[n * 3 + 1] = col.g; C[n * 3 + 2] = col.b; E[n] = (c === 0 ? 1 : 0) + (c === cars - 1 ? 2 : 0);
      }
    }
    this.mesh.count = n;
    for (const x of [this.mesh.instanceMatrix, this.mesh.instanceColor, this.ends]) { x.clearUpdateRanges(); x.addUpdateRange(0, n * x.itemSize); x.needsUpdate = true; }
  }
}
