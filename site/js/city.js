// Land, water, parks, streets and buildings, loaded in squares around the point you are looking at.
import * as THREE from 'three';
import { floored, ribbon, ribbonMaterial, shared } from './railway.js';
import { Earth, PHOTO } from './earth.js';
import { FACADE, surfaces } from './facade.js';
import { ROOF } from './roof.js';
import { Roofs, TIDY } from './roof-things.js';
import { STEP, WIDE } from './shapes.js';
import { Signs } from './signs.js';
import { OWN, STYLED, table } from './icons.js';
import { Trees } from './trees.js';
import { Things } from './things.js';
import { Streets } from './streets.js';
import { groundShade } from './light.js';
import { Life } from './life.js';
import { Fronts } from './fronts.js';
import { Shops } from './shops.js';
import { CornerSigns } from './corner-signs.js';
import { Lawns, NEAR, TELL } from './lawns.js';
const CELL = 2000, AFAR = 30000;   // metres: the side of a square; how far away the large buildings outside it still show

/** Lay the aerial photo over a flat surface. */
function photographed(m, real, kind, lawns) {
  const near = NEAR(kind); m.customProgramCacheKey = () => 'land' + kind;
  m.onBeforeCompile = s => {
    s.uniforms.uTone = shared.uTone; s.uniforms.uDay = shared.uDay; Object.assign(s.uniforms, real, { uGround: lawns.lanes.ground, uLawn: lawns.close }); s.fragmentShader = '#define FILMED\n' + s.fragmentShader;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vSpot;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvSpot = (modelMatrix * vec4(position, 1.)).xz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec2 vSpot; uniform vec3 uTone; precision highp sampler2DArray; ${PHOTO} ${near.code}`)
      .replace('#include <color_fragment>', `if (uReal > 0.) { vec3 found = photo(vSpot, dFdx(vSpot), dFdy(vSpot)); ${near.use} diffuseColor.rgb = mix(diffuseColor.rgb, found * uTone, uReal); }`);
  };
}
/** Water that ripples and mirrors the sky. */
function wet(m, real, wind) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { uDay: shared.uDay, uHaze: shared.uHaze, uSkyTop: shared.uSkyTop, uReal: real.uReal, uWind: wind }); s.fragmentShader = '#define FILMED\n' + s.fragmentShader;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vSpot;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvSpot = (modelMatrix * vec4(position, 1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      uniform float uDay, uReal, uWind; uniform vec3 uHaze, uSkyTop; varying vec3 vSpot;
      float bump(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1, 0), vec2(127.1, 311.7)), dot(i + vec2(0, 1), vec2(127.1, 311.7)), dot(i + 1., vec2(127.1, 311.7)))) * 43758.5453); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }
      float swell(vec2 p) { return bump(p / 9. + uWind * .22) + .55 * bump(p / 3.7 - uWind * vec2(.31, .17)) + 1.6 * bump(p / 41. + uWind * .06); }`)
      .replace('#include <color_fragment>', `if (uReal > 0.) {
        vec3 v = normalize(vSpot - cameraPosition); float far = distance(vSpot, cameraPosition), calm = 1. / (1. + far / 1400.), wide = bump(vSpot.xz / 620.) * .6 + bump(vSpot.xz / 170. + 9.) * .4;
        vec2 slope = vec2(swell(vSpot.xz + vec2(1.2, 0.)) - swell(vSpot.xz), swell(vSpot.xz + vec2(0., 1.2)) - swell(vSpot.xz)) * calm; vec3 n = normalize(vec3(-slope.x * .5, 1., -slope.y * .5)), r = reflect(v, n);
        vec3 deep = mix(vec3(.034, .083, .098), vec3(.055, .118, .125), wide), above = mix(uHaze, uSkyTop, 1. - exp(-max(r.y, 0.) * 2.6)); float edge = .03 + .72 * pow(1. - max(dot(-v, n), 0.), 4.);
        vec3 c = mix(deep, above, edge) + vec3(1., .88, .66) * pow(max(dot(r, uSunWay), 0.), 90.) * .55 * calm;
        diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(.006, .012, .024) + above * .2 * edge, c, uDay), uReal);
      }`);
  };
}

/** The same shape cut into tiles of `size` metres that share its corners, so that tiles out of view are skipped. */
function tiles(g, size) {
  const p = g.attributes.position.array, all = g.index.array, lists = new Map(), out = [];
  for (let i = 0; i < all.length; i += 3) {
    const a = all[i] * 3, b = all[i + 1] * 3, c = all[i + 2] * 3, k = Math.floor((p[a] + p[b] + p[c]) / 3 / size) * 1000 + Math.floor((p[a + 2] + p[b + 2] + p[c + 2]) / 3 / size); let l = lists.get(k); if (!l) lists.set(k, l = []); l.push(all[i], all[i + 1], all[i + 2]);
  }
  for (const l of lists.values()) {
    const t = new THREE.BufferGeometry(), box = new THREE.Box3(), v = new THREE.Vector3(); for (const [name, a] of Object.entries(g.attributes)) t.setAttribute(name, a); t.setIndex(new THREE.BufferAttribute(new Uint32Array(l), 1));
    for (const i of l) box.expandByPoint(v.fromArray(p, i * 3)); t.boundingSphere = box.getBoundingSphere(new THREE.Sphere()); out.push(t);
  }
  return out;
}

export class City {
  constructor(base, small, renderer) {
    this.base = new URL(base, location.href).href; this.small = small; this.object = new THREE.Group();
    this.cells = new Map(); this.jobs = new Map(); this.next = 0; this.streetNames = []; this.towers = new Map(); this.towns = []; this.counties = [];
    this.trees = new Trees(this.base, small, renderer); this.earth = new Earth(this.base, small, renderer, this.trees.near.wind); this.signs = new Signs(this.base, small); this.things = new Things(this.base, small);
    this.lanes = new Streets(this.base, small, (kind, file, extra) => this.ask(kind, file, extra), this.earth.uniforms, this.trees.near.wind); this.lanes.onalong = (k, list) => this.things.more(k, list); this.life = new Life(this.lanes, this.things, small);
    this.fronts = new Fronts(this.base, small, (kind, file, extra) => this.ask(kind, file, extra));
    this.shops = new Shops(this.base, small, this.signs, this.fronts);
    this.corners = new CornerSigns(this.base, small, renderer);
    this.worker = new Worker(new URL('./city-worker.js', import.meta.url), { type: 'module' });
    this.worker.onmessage = ({ data }) => { const j = this.jobs.get(data.id); this.jobs.delete(data.id); data.error ? j.no(new Error(data.error)) : j.ok(data.out); };
    const flat = color => new THREE.MeshBasicMaterial({ color, fog: true, side: THREE.DoubleSide }), real = this.earth.uniforms;
    this.water = new THREE.Mesh(new THREE.CircleGeometry(150000, 48).rotateX(-Math.PI / 2), flat('#6f8494')); this.water.renderOrder = -30; wet(this.water.material, real, this.wind = this.trees.near.wind); floored(this.water.material);
    this.landMat = flat('#a39c92'); this.parkMat = flat('#8f9a7e'); this.pierMat = flat('#a39c92');
    this.shadow = new THREE.Mesh(new THREE.PlaneGeometry(7000, 7000).rotateX(-Math.PI / 2), floored(groundShade()));
    this.lawns = new Lawns(this.base, small, (kind, file, extra) => this.ask(kind, file, extra), real, this.trees.near, this.lanes, this.shadow.material, renderer); for (const [m, kind] of [[this.landMat, TELL.YARD], [this.parkMat, TELL.GREEN], [this.pierMat, TELL.DECK]]) { photographed(m, real, kind, this.lawns); floored(m); }
    this.streetMat = ribbonMaterial({ color: '#c3bdb3', min: 3200 }); this.roadMat = ribbonMaterial({ color: '#c3bdb3', min: 5200 }); this.countyMat = ribbonMaterial({ color: '#6d6459', min: 2600, opacity: .5 });
    for (const m of [this.streetMat, this.roadMat, this.countyMat]) floored(m);
    this.tint = { uTint: { value: null }, uTintBox: { value: new THREE.Vector4(0, 0, 1, 0) }, uTintOn: { value: 0 } };
    this.wallMat = new THREE.MeshLambertMaterial({ color: '#c4bcb0', flatShading: true, side: THREE.DoubleSide, shadowSide: THREE.BackSide });
    // See-through walls cover only some of each pixel's samples, so they need no sorting (see() switches that on). The canvas itself stays solid: its alpha is left alone.
    Object.assign(this.wallMat, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    this.glass = { uSolid: { value: 1 }, uGlassTo: { value: 0 }, uHole: { value: 0 } }; this.styles = { uStyle: { value: null } }; const near = surfaces(this.base, this.wind);
    this.roofs = new Roofs(small, this, near);
    this.wallMat.onBeforeCompile = s => {
      s.uniforms.uDay = shared.uDay; s.uniforms.uHaze = shared.uHaze; s.uniforms.uSkyTop = shared.uSkyTop; Object.assign(s.uniforms, this.tint, this.glass, this.styles, real, near, this.roofs.uniforms, { uIron: this.fronts.iron });
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 wall, look; attribute vec2 spot; varying vec3 vBy; varying vec3 vWall, vPaint; varying float vTop, vKindAt, vSeedAt, vTone, vFrontAt, vWay, vAxis; uniform vec4 uTidy;').replace('#include <begin_vertex>', `#include <begin_vertex>
        vWall = vec3(modelMatrix * vec4(position, 1.)); vWall.y = position.y; vBy = position - vec3(spot.x, 0., spot.y); vKindAt = floor(wall.a * 255. / 16. + .5); vWay = wall.a * 255. - vKindAt * 16.; vPaint = vKindAt == ${OWN}. ? wall.rgb : pow(wall.rgb, vec3(2.2)); bool drawn = vKindAt == ${OWN}. || vKindAt == 9. && vWay < .5; vTone = drawn ? look.r : (.804 + .0196 * floor(look.b * 8.96)) * (.72 + .28 * look.g); vAxis = drawn ? .675 : look.r; ${TIDY} vTop = look.g; vSeedAt = look.b; vFrontAt = look.a;`);   // both are the same all over a building; "flat" would say so, but is slow on Windows
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        uniform float uTintOn, uSolid, uGlassTo, uHole; uniform vec3 uHaze, uSkyTop; uniform sampler2D uTint; uniform vec4 uTintBox; varying vec3 vWall, vPaint, vBy; varying float vTop, vKindAt, vSeedAt, vTone, vFrontAt, vWay, vAxis; float vKind, vSeed, vFront, glow, shine;
        float hash(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
        ${PHOTO} ${FACADE} ${STYLED} ${ROOF}`)
        .replace('#include <color_fragment>', `
          vKind = floor(vKindAt + .5); vSeed = floor(vSeedAt * 255. + .5) / 255.; vFront = floor(vFrontAt * 255. + .5) / 64.;
          diffuseColor.rgb *= pow(vTone, 1.);
          glow = 0.; shine = 0.; vec3 ddx = dFdx(vBy), ddy = dFdy(vBy),   // measured from the building itself: far from the map's middle there are too few digits left
            fn = normalize(cross(ddx, ddy)); bool upright = abs(fn.y) < .5; vec2 run = measure(fn, ddx, ddy);
          vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6); vec2 at = vec2(dot(vBy.xz, t) + 500., vWall.y), wide = fwidth(at); float face = floor(dot(vBy.xz, fn.xz) / 7. + .3) + vSeed * 57. + .5;
          vec3 real = vec3(0.);
          if (uReal > 0. || vKind == ${OWN}. && uDay < 1.) {   // also for the lights of the plain look
            if (vKind == ${OWN}.) { vec2 own = vec2(dot(vBy.xz, t), vWall.y); real = styled(int(vSeed * 255. + .5) + 256 * int(vFront * 64. + .5), floor(vPaint.r * 255. + .5) / 64. + floor(vPaint.g * 255. + .5) / 16384., own, fwidth(own), face, fn); }
            else if (upright) real = facade(at, wide, face, fn, run);
            else if (vWall.y < 1.) real = photo(vWall.xz, ddx.xz, ddy.xz) * .8; else real = roof(ddx, ddy, fn, abs(fn.y) < .8 && vKind != 5.);
            real *= mix(vec3(.16, .19, .27), vec3(1.), uDay);
          }
          if (upright && uReal < 1. && (vKind < 8.5 || vKind == ${OWN}. && texelFetch(uStyle, ivec2(0, int(vSeed * 255. + .5) + 256 * int(vFront * 64. + .5)), 0).z < 2.5)) {
            vec2 g = at / vec2(3.4, 3.7), f = fract(g), aa = wide / vec2(3.4, 3.7);
            float sharp = 1. - smoothstep(.35, .9, max(aa.x, aa.y)), pane = step(.22, f.x) * step(f.x, .78) * step(.28, f.y) * step(f.y, .8) * step(3., vWall.y);
            diffuseColor.rgb *= 1. - .26 * pane * sharp * uDay;
          }
          diffuseColor.rgb = mix(diffuseColor.rgb, real, uReal); shine *= uReal;
          if (upright && vKind < 8.5) lights(at, wide, face);
          if (uTintOn > 0.) { vec4 t = texture2D(uTint, vec2(vWall.x - uTintBox.x, -vWall.z - uTintBox.y) / uTintBox.z); diffuseColor.rgb = mix(diffuseColor.rgb, pow(t.rgb, vec3(2.2)) * (.7 + .3 * vTone), .8 * t.a * uTintOn); }`)
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize(normal + mat3(viewMatrix) * bend * uReal);').replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse *= 1. - veil * uReal;')
        .replace('#include <opaque_fragment>', `diffuseColor.a = mix(uSolid, 1., max(smoothstep(uGlassTo, uGlassTo * 1.25 + 1., length(vViewPosition)), uHole > 0. ? smoothstep(uHole, uHole * 1.5, length(vViewPosition.xy) / max(vViewPosition.z, .1)) : 0.));
          if (shine > 0.) { vec3 v = normalize(vWall - cameraPosition), n = normalize((dot(fn, v) > 0. ? -fn : fn) + warp), r = reflect(v, n); float edge = pow(1. - max(dot(-v, n), 0.), 3.); outgoingLight = mix(outgoingLight, mirrored(r), shine * (.34 + .5 * edge)); outgoingLight += sunOn(r) * shine; }
          outgoingLight += (vKind == ${OWN}. ? vec3(1., .80, .54) : lampTone) * glow * .9;\n#include <opaque_fragment>`);
    };
    this.shadow.receiveShadow = true; this.shadow.renderOrder = -10.5; this.shadow.position.y = .02;
    this.tall = new THREE.Group(); this.near = new THREE.Group(); this.streets = new THREE.Group(); this.icons = new THREE.Group(); this.mid = new THREE.Group(); this.large = new Map(); this.landmarks = [];
    this.bridgeMat = new THREE.MeshLambertMaterial({ color: '#a8a59f', flatShading: true, side: THREE.DoubleSide });
    this.object.add(this.earth.object, this.water, this.lanes.object, this.lawns.object, this.trees.object, this.things.object, this.life.object, this.corners.object, this.fronts.object, this.shops.object, this.signs.object, this.roofs.object, this.streets, this.tall, this.mid, this.near, this.icons, this.shadow);
  }
  /** On the Claude page small files are joined into larger ones, and the index says which. */
  ask(kind, file, extra) { const real = f => this.index?.joined?.[f] || f; file = real(file); if (kind === 'fronts') extra = { ...extra, roads: extra.roads && this.base + real(extra.roads), real: this.base + extra.real }; return new Promise((ok, no) => { const id = this.next++; this.jobs.set(id, { ok, no }); this.worker.postMessage({ id, kind, url: this.base + file, looks: kind === 'base' ? null : this.base + 'looks.json', by: extra?.cell || file.replace('.json', ''), ...extra }); }); }

  async start() {
    const mesh = ({ position, index }, mat, order, size = 8000) => {
      const g = new THREE.BufferGeometry(), all = new THREE.Group(); g.setAttribute('position', new THREE.BufferAttribute(position, 3)); g.setIndex(new THREE.BufferAttribute(index, 1));
      for (const t of tiles(g, size)) { const m = new THREE.Mesh(t, mat); m.renderOrder = order; all.add(m); } return all;
    }, stand = (g, size = 4000) => { const m = this.solid(g); for (const t of tiles(m.geometry, size)) { const part = m.clone(); part.geometry = t; this.icons.add(part); } this.changed = true; };
    const b = await this.ask('base', 'base.json');
    const land = mesh(b.land, this.landMat, -20), parks = mesh(b.parks, this.parkMat, -19); this.object.add(land, parks); this.lawns.under(land, TELL.YARD); this.lawns.under(parks, TELL.GREEN);
    this.lawns.start().then(v => { const g = mesh(v, this.pierMat, -19.5); this.object.add(g); this.lawns.under(g, TELL.DECK); }).catch(() => {});
    this.share = 1; this.index = await fetch(this.base + 'index.json').then(r => r.json());
    this.have = { d: new Set(this.index.d), m: new Set(this.index.m), f: new Set(this.index.f) }; this.lanes.have = new Set(this.index.g); this.lawns.have = new Set(this.index.l);
    this.roads = fetch(this.base + 'streets.json').then(r => r.json()); this.roads.then(v => this.trees.near.roads = v).catch(() => {});
    for (const [kind, file] of [['models', 'landmarks.json'], ['icons', 'icons.json'], ['buildings', 'tall_nj.json']]) this.ask(kind, file).then(g => { if (g.styles) this.styles.uStyle.value = table(g.styles); stand(g); if (g.high) for (let i = 0; i < g.high.length; i += 3) this.towers.set(g.high[i] * 1e5 + g.high[i + 1], g.high[i + 2]); }).catch(() => {});
    this.ask('models', 'bridges.json').then(g => { const m = this.solid(g); m.material = this.bridgeMat; this.object.add(m); }).catch(() => {});
    fetch(this.base + 'landmark-names.json').then(r => r.json()).then(v => this.landmarks = v).catch(() => {});
    this.signs.start().catch(() => {}); this.around(mesh, stand);
    this.ask('buildings', 'tall.json').then(g => this.tall.add(this.solid(g))).catch(() => {});
  }
  /** The rest of the metro area: land, parks, main roads, county lines, towns and tall buildings. It comes after the city, which needs none of it. */
  async around(mesh, stand) {
    const json = f => fetch(this.base + f).then(r => { if (!r.ok) throw new Error(f); return r.json(); }), unpack = v => { const pts = []; let x = 0, y = 0; for (let q = 0; q < v.length; q += 2) pts.push([(x += v[q]) / 10, (y += v[q + 1]) / 10, 0]); return pts; };
    const flat = (lines, mat, order) => { const m = ribbon(lines, mat); m.renderOrder = order; m.frustumCulled = false; this.object.add(m); };
    await Promise.allSettled([
      this.ask('base', 'wide.json').then(b => this.object.add(mesh(b.land, this.landMat, -20.2, 40000), mesh(b.parks, this.parkMat, -19.2, 40000))),
      json('roads.json').then(v => flat(v.map(([kind, , ...line]) => ({ pts: unpack(line), half: kind ? 7 : 11 })), this.roadMat, -15.5)),
      json('counties.json').then(v => { flat(v.lines.map(r => ({ pts: unpack(r), half: 5 })), this.countyMat, -13); this.counties = v.names; }),
      json('towns.json').then(v => this.towns = v.map(([name, x, y, people]) => ({ name, x: x / 10, y: y / 10, people })).sort((a, b) => b.people - a.people)),
      this.ask('buildings', 'tall_metro.json').then(g => stand(g, 20000)),
    ]);
    this.changed = true;
  }
  solid({ position, wall, look, spot, index }) {
    const g = new THREE.BufferGeometry(), four = v => new THREE.BufferAttribute(v, 4, true);
    g.setAttribute('position', new THREE.BufferAttribute(position, 3)); g.setAttribute('wall', four(wall)); g.setAttribute('look', four(look)); g.setAttribute('spot', new THREE.BufferAttribute(spot, 2)); g.setIndex(new THREE.BufferAttribute(index, 1));
    const m = new THREE.Mesh(g, this.wallMat); m.castShadow = m.receiveShadow = true; m.renderOrder = -39; return m;   // before the ground, see floored()
  }

  /** The shape of a part from afar comes first in its list of triangles, tall buildings before low ones, then the full shape. Shadows make do with the first, except right where you look. */
  levels(m, tall, far, all) {
    const show = near => m.geometry.setDrawRange(near ? far : 0, near ? all - far : far); m.userData = { show, near: false, shade: 'tall' }; show(false);
    m.onBeforeShadow = () => m.userData.shade === 'tall' ? m.geometry.setDrawRange(0, tall) : show(m.userData.shade === 'full'); m.onAfterShadow = () => show(m.userData.near);
  }

  /** Load what is near (x, y) and drop what is far. `reach` is how far the view needs detail. */
  /** Large buildings alone, around the squares that show every building. */
  updateLarge(x, y, D) {
    const on = D < AFAR; this.mid.visible = on; this.tall.visible = !on; if (!on) return;
    const R = Math.min(D * 1.6 + 5000, this.small ? 14000 : 26000), n = Math.ceil(R / CELL), cx = Math.floor(x / CELL), cy = Math.floor(y / CELL), want = [];
    for (let i = cx - n; i <= cx + n; i++) for (let j = cy - n; j <= cy + n; j++) {
      const d = Math.hypot((i + .5) * CELL - x, (j + .5) * CELL - y), file = `${Math.floor(i / 12)}_${Math.floor(j / 12)}`; if (d < R && this.have.f.has(file)) want.push([d, i + '_' + j, i, j, file]);
    }
    want.sort((a, b) => a[0] - b[0]); const now = performance.now(); let fresh = 0;
    for (const [, k, i, j, file] of want) {
      let c = this.large.get(k); if (c) { c.used = now; continue; } if (++fresh > 40) break;
      this.large.set(k, c = { used: now, mesh: null });
      this.ask('packed', `f/${file}.json`, { cell: k, ox: i * CELL, oy: j * CELL }).then(g => {
        if (c.dead || !g.index.length) return; const m = c.mesh = this.solid(g); m.castShadow = false; m.position.set(i * CELL, 0, -j * CELL); this.mid.add(m); this.changed = true;
      }).catch(() => this.large.delete(k));
    }
    for (const [k, c] of this.large) if (c.used < now) { if (this.large.size > want.length * 1.4) { c.dead = true; this.large.delete(k); if (c.mesh) { this.mid.remove(c.mesh); c.mesh.geometry.dispose(); } } }
    for (const [k, c] of this.large) if (c.mesh) { const all = this.near.visible && this.cells.get(k); c.mesh.visible = !(all && all.wait === 0); }
  }
  update(x, y, reach, D) {
    if (!this.have) return; this.at = null; this.updateNear(x, y, reach); this.updateLarge(x, y, D); this.things.update(x, y, D, this.earth.amount > .5 && !this.earth.quiet, Date.now() / 1000); this.roofs.update(D);
    this.fronts.update(x, y, D, this.earth.amount > .5 && !this.earth.quiet && !(this.scale < .98) && (this.glass.uSolid.value > .98 || this.blocked), this.have.d, this.lanes.have, this.blocked ? D * .9 : 0);
    this.shops.update(D, this.fronts.object.visible && this.signs.object.visible, this.fronts.most); if (this.shops.changed) { this.shops.changed = false; this.changed = true; }
    for (const m of this.near.children) if (m.userData.show) { const { center, radius } = m.geometry.boundingSphere, gap = Math.hypot(center.x + m.position.x - x, center.z + m.position.z + y) - radius; m.userData.near = D < 2000 && gap < 350 + D * .35; m.userData.shade = D < 900 && gap < 150 ? 'full' : D < 1800 ? 'far' : 'tall'; m.userData.show(m.userData.near); }
  }
  updateNear(x, y, reach) {
    const far = reach > 5e4; this.near.visible = this.streets.visible = !far; if (far) return;   // whole-city view
    const want = [], R = Math.min(reach, this.small ? 3200 : 5200), n = Math.ceil(R / CELL), cx = Math.floor(x / CELL), cy = Math.floor(y / CELL);
    for (let i = cx - n; i <= cx + n; i++) for (let j = cy - n; j <= cy + n; j++) {
      const dx = Math.max(i * CELL - x, 0, x - (i + 1) * CELL), dy = Math.max(j * CELL - y, 0, y - (j + 1) * CELL), d = Math.hypot(dx, dy);
      if (d < R) want.push([d, i, j]);
    }
    want.sort((a, b) => a[0] - b[0]);
    for (const [, i, j] of want.slice(0, this.small ? 14 : 36)) {
      const k = i + '_' + j; let c = this.cells.get(k);
      if (!c) this.cells.set(k, c = this.load(k, i, j)); c.used = performance.now();
    }
    const limit = this.small ? 18 : 45;
    if (this.cells.size > limit) for (const [k, c] of [...this.cells].sort((a, b) => a[1].used - b[1].used).slice(0, this.cells.size - limit)) this.drop(k, c);
  }
  load(k, i, j) {
    const c = { used: 0, parts: [], names: [], wait: 0 };   // wait: building files still on their way
    const keep = (group, m) => { if (c.dead) m.geometry.dispose(); else { group.add(m); c.parts.push([group, m]); this.changed = true; } };
    const stand = (kind, file) => ++c.wait && this.ask(kind, file, { cell: k, ox: i * CELL, oy: j * CELL }).then(g => {
      c.wait--; if (kind === 'city') c.high = g[0]?.high; for (const part of kind === 'city' ? g : [g]) { if (!part.index.length) continue; const m = this.solid(part); m.position.set(i * CELL, 0, -j * CELL); m.updateMatrixWorld(); m.geometry.computeBoundingSphere(); if (part.far !== undefined) this.levels(m, part.tall, part.far, part.index.length); keep(this.near, m); }
    }).catch(() => this.cells.delete(k));
    if (this.have.d.has(k)) stand('city', `d/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`);
    const block = `${Math.floor(i / 6)}_${Math.floor(j / 6)}`; if (this.have.m.has(block)) stand('packed', `m/${block}.json`);   // all other buildings
    this.roads.then(all => {
      const list = all[k]; if (!list) return;
      const lines = list.map(([kind, name, ...v]) => {
        const pts = []; let x = 0, y = 0; for (let q = 0; q < v.length; q += 2) { x += v[q]; y += v[q + 1]; pts.push([x / 10, y / 10, 0]); }
        if (name && pts.length > 1) { const m = pts.length >> 1, a = pts[m - 1], b = pts[m]; if (Math.hypot(b[0] - a[0], b[1] - a[1]) > 45) c.names.push({ name, major: kind < 2, x: (a[0] + b[0]) / 2, y: (a[1] + b[1]) / 2, tx: b[0] - a[0], ty: b[1] - a[1] }); }
        return { pts, half: [9, 7, 4.5][kind] ?? 4.5 };
      });
      const m = ribbon(lines, this.streetMat); m.renderOrder = -15; keep(this.streets, m);
    }).catch(() => {});
    return c;
  }
  /** For slow devices: draw this share of the trees, things, fronts and passers-by, 0 to 1. */
  spare(share) { this.share = share; this.trees.most = this.things.most = this.fronts.most = share; this.life.whole ??= this.life.budget; this.life.budget = this.life.whole * share; }
  /** Height of the city building or landmark tower at a place, 0 where there is none, to the nearest 5 m. */
  over(x, y) {
    const i = Math.floor(x / CELL), j = Math.floor(y / CELL); if (!this.at?.high || this.at.i !== i || this.at.j !== j) this.at = { i, j, high: this.cells.get(i + '_' + j)?.high };
    const { high } = this.at; return Math.max(high ? high[Math.floor((y - j * CELL) / STEP) * WIDE + Math.floor((x - i * CELL) / STEP)] * 2 : 0, this.towers.get(Math.floor(x / STEP) * 1e5 + Math.floor(y / STEP)) || 0);
  }
  /** Does a city building or landmark tower stand between the camera and a place on the ground, or `foot` metres above it? */
  hidden(from, x, y, foot = 0) {
    let dx = from.x - x, dy = -from.z - y; const far = Math.hypot(dx, dy), rise = (from.y - foot) / Math.max(far, 1); dx /= far; dy /= far;
    for (let d = STEP * 2; d < far; d += STEP) {
      const h = foot + d * rise; if (h > 420) return false; if (this.over(x + dx * d, y + dy * d) > h + 3) return true;
    }
    return false;
  }
  drop(k, c) { c.dead = true; for (const [g, m] of c.parts) { g.remove(m); m.geometry.dispose(); } this.cells.delete(k); }
  /** How solid buildings look, 0 to 1, up to `reach` metres from the camera. Further off they stay solid, and with a `hole` also what lies further than that from the middle of the view (the tangent of the angle). */
  see(solid, reach, hole = 0) {
    this.wallMat.alphaToCoverage = solid < 1; this.roofs.see(solid);   // while it is on, the graphics card also draws the walls behind other walls: a third more time on a laptop
    this.glass.uSolid.value = solid; this.glass.uGlassTo.value = reach; this.glass.uHole.value = hole;
  }
  set squash(v) { this.scale = this.near.scale.y = this.tall.scale.y = this.mid.scale.y = this.icons.scale.y = this.roofs.object.scale.y = Math.max(v, .001); }
}
