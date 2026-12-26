// Land, water, parks, streets and buildings, loaded in squares around the point you are looking at.
import * as THREE from 'three';
import { ribbon, ribbonMaterial, shared } from './railway.js';
const CELL = 2000, AFAR = 30000;   // metres: the side of a square; how far away the large buildings outside it still show

export class City {
  constructor(base, small) {
    this.base = new URL(base, location.href).href; this.small = small; this.object = new THREE.Group();
    this.cells = new Map(); this.jobs = new Map(); this.next = 0; this.streetNames = []; this.towns = []; this.counties = [];
    this.worker = new Worker(new URL('./city-worker.js', import.meta.url), { type: 'module' });
    this.worker.onmessage = ({ data }) => { const j = this.jobs.get(data.id); this.jobs.delete(data.id); data.error ? j.no(new Error(data.error)) : j.ok(data.out); };
    const flat = (color, order) => new THREE.MeshBasicMaterial({ color, depthTest: false, depthWrite: false, fog: true, side: THREE.DoubleSide });
    this.water = new THREE.Mesh(new THREE.CircleGeometry(150000, 48).rotateX(-Math.PI / 2), flat('#6f8494')); this.water.renderOrder = -30;
    this.landMat = flat('#a39c92'); this.parkMat = flat('#8f9a7e');
    this.streetMat = ribbonMaterial({ color: '#c3bdb3', min: 3200 }); this.roadMat = ribbonMaterial({ color: '#c3bdb3', min: 5200 }); this.countyMat = ribbonMaterial({ color: '#6d6459', min: 2600, opacity: .5 });
    for (const m of [this.streetMat, this.roadMat, this.countyMat]) m.depthTest = m.depthWrite = false;
    this.tint = { uTint: { value: null }, uTintBox: { value: new THREE.Vector4(0, 0, 1, 0) }, uTintOn: { value: 0 } };
    this.wallMat = new THREE.MeshLambertMaterial({ color: '#c4bcb0', flatShading: true, vertexColors: true, side: THREE.DoubleSide, shadowSide: THREE.BackSide });
    // See-through walls cover only some of each pixel's samples, so they need no sorting. The canvas itself stays solid: its alpha is left alone.
    Object.assign(this.wallMat, { alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    this.glass = { uSolid: { value: 1 }, uGlassTo: { value: 0 } };
    this.wallMat.onBeforeCompile = s => {
      s.uniforms.uDay = shared.uDay; Object.assign(s.uniforms, this.tint, this.glass);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWall;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWall = vec3(modelMatrix * vec4(position, 1.)); vWall.y = position.y;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        uniform float uDay, uTintOn, uSolid, uGlassTo; uniform sampler2D uTint; uniform vec4 uTintBox; varying vec3 vWall; float glow;
        float hash(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
          if (uTintOn > 0.) { vec4 t = texture2D(uTint, vec2(vWall.x - uTintBox.x, -vWall.z - uTintBox.y) / uTintBox.z); diffuseColor.rgb = mix(diffuseColor.rgb, pow(t.rgb, vec3(2.2)) * (.7 + .3 * vColor.r), .8 * t.a * uTintOn); }
          glow = 0.; vec3 fn = normalize(cross(dFdx(vWall), dFdy(vWall)));
          if (abs(fn.y) < .5) {
            vec2 t = normalize(vec2(-fn.z, fn.x)); vec2 g = vec2(dot(vWall.xz, t) / 3.4, vWall.y / 3.7), f = fract(g), aa = fwidth(g);
            float sharp = 1. - smoothstep(.35, .9, max(aa.x, aa.y)), pane = step(.22, f.x) * step(f.x, .78) * step(.28, f.y) * step(f.y, .8) * step(3., vWall.y);
            diffuseColor.rgb *= 1. - .26 * pane * sharp * uDay;
            float on = step(.70, hash(vec3(floor(g) + .5, floor(dot(vWall.xz, fn.xz) / 6.) + .5)));
            // Far off, single windows blur together, so light larger patches instead.
            vec2 G = g / vec2(5., 4.), F = fract(G), AA = aa / vec2(5., 4.); float soft = 1. - smoothstep(.5, 1.4, max(AA.x, AA.y));
            float patchOn = step(.66, hash(vec3(floor(G) + 7.5, floor(dot(vWall.xz, fn.xz) / 6.) + .5))) * step(.12, F.x) * step(.18, F.y) * .55;
            glow = mix(mix(.05, patchOn, soft), on * pane, sharp) * (1. - uDay);
          }`)
        .replace('#include <opaque_fragment>', 'diffuseColor.a = mix(uSolid, 1., smoothstep(uGlassTo, uGlassTo * 1.25 + 1., length(vViewPosition)));\noutgoingLight += vec3(1., .74, .40) * glow * .9;\n#include <opaque_fragment>');
    };
    this.shadow = new THREE.Mesh(new THREE.PlaneGeometry(7000, 7000).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ opacity: .3, depthWrite: false }));
    this.shadow.receiveShadow = true; this.shadow.position.y = .02;
    this.tall = new THREE.Group(); this.near = new THREE.Group(); this.streets = new THREE.Group(); this.icons = new THREE.Group(); this.mid = new THREE.Group(); this.large = new Map(); this.landmarks = [];
    this.bridgeMat = new THREE.MeshLambertMaterial({ color: '#a8a59f', flatShading: true, side: THREE.DoubleSide });
    this.object.add(this.water, this.streets, this.tall, this.mid, this.near, this.icons, this.shadow);
  }
  ask(kind, file, extra) { return new Promise((ok, no) => { const id = this.next++; this.jobs.set(id, { ok, no }); this.worker.postMessage({ id, kind, url: this.base + file, ...extra }); }); }

  async start() {
    const mesh = ({ position, index }, mat, order) => {
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(position, 3)); g.setIndex(new THREE.BufferAttribute(index, 1));
      const m = new THREE.Mesh(g, mat); m.renderOrder = order; m.frustumCulled = false; return m;
    };
    const b = await this.ask('base', 'base.json');
    this.object.add(mesh(b.land, this.landMat, -20), mesh(b.parks, this.parkMat, -19));
    this.index = await fetch(this.base + 'index.json').then(r => r.json());
    this.have = { b: new Set(this.index.b), m: new Set(this.index.m), f: new Set(this.index.f) };
    this.roads = fetch(this.base + 'streets.json').then(r => r.json());
    for (const [kind, file] of [['models', 'landmarks.json'], ['buildings', 'tall_nj.json']]) this.ask(kind, file).then(g => { this.icons.add(this.solid(g)); this.changed = true; }).catch(() => {});
    this.ask('models', 'bridges.json').then(g => { const m = this.solid(g); m.material = this.bridgeMat; this.object.add(m); }).catch(() => {});
    fetch(this.base + 'landmark-names.json').then(r => r.json()).then(v => this.landmarks = v).catch(() => {});
    this.around(mesh);
    this.ask('buildings', 'tall.json').then(g => this.tall.add(this.solid(g))).catch(() => {});
  }
  /** The rest of the metro area: land, parks, main roads, county lines, towns and tall buildings. It comes after the city, which needs none of it. */
  async around(mesh) {
    const json = f => fetch(this.base + f).then(r => { if (!r.ok) throw new Error(f); return r.json(); }), unpack = v => { const pts = []; let x = 0, y = 0; for (let q = 0; q < v.length; q += 2) pts.push([(x += v[q]) / 10, (y += v[q + 1]) / 10, 0]); return pts; };
    const flat = (lines, mat, order) => { const m = ribbon(lines, mat); m.renderOrder = order; m.frustumCulled = false; this.object.add(m); };
    await Promise.allSettled([
      this.ask('base', 'wide.json').then(b => this.object.add(mesh(b.land, this.landMat, -20.2), mesh(b.parks, this.parkMat, -19.2))),
      json('roads.json').then(v => flat(v.map(([kind, , ...line]) => ({ pts: unpack(line), half: kind ? 7 : 11 })), this.roadMat, -15.5)),
      json('counties.json').then(v => { flat(v.lines.map(r => ({ pts: unpack(r), half: 5 })), this.countyMat, -13); this.counties = v.names; }),
      json('towns.json').then(v => this.towns = v.map(([name, x, y, people]) => ({ name, x: x / 10, y: y / 10, people })).sort((a, b) => b.people - a.people)),
      this.ask('buildings', 'tall_metro.json').then(g => this.icons.add(this.solid(g))),
    ]);
    this.changed = true;
  }
  solid({ position, shade, index }) {
    const g = new THREE.BufferGeometry(), c = new Uint8Array(shade.length * 3); shade.forEach((v, i) => c.fill(v, i * 3, i * 3 + 3));
    g.setAttribute('position', new THREE.BufferAttribute(position, 3)); g.setAttribute('color', new THREE.BufferAttribute(c, 3, true)); g.setIndex(new THREE.BufferAttribute(index, 1));
    const m = new THREE.Mesh(g, this.wallMat); m.castShadow = m.receiveShadow = true; return m;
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
    if (!this.have) return; this.updateNear(x, y, reach); this.updateLarge(x, y, D);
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
      c.wait--; if (!g.index.length) return; const m = this.solid(g); m.position.set(i * CELL, 0, -j * CELL); m.updateMatrixWorld(); keep(this.near, m);
    }).catch(() => this.cells.delete(k));
    if (this.have.b.has(k)) stand('buildings', `b/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`);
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
  drop(k, c) { c.dead = true; for (const [g, m] of c.parts) { g.remove(m); m.geometry.dispose(); } this.cells.delete(k); }
  /** How solid buildings look, 0 to 1, up to `reach` metres from the camera. Further off they stay solid. */
  see(solid, reach) { this.glass.uSolid.value = solid; this.glass.uGlassTo.value = reach; }
  set squash(v) { this.scale = this.near.scale.y = this.tall.scale.y = this.mid.scale.y = this.icons.scale.y = Math.max(v, .001); }
}
