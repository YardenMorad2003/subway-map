// Building sites: a house in its last months of work has a green board fence along the street, orange netting round its top floors, a hoist up one wall and, if it is tall, a tower crane.
// Data: site/data/sites.json, made by tools/sites/build.py. Real: which houses (the city's list of footprints: dated 2026 or later, or marked for construction). Made up: that all of them are still
// sites today, and everything drawn here. One mesh for each square of 1 km, a few hundred triangles a site; lattices, netting and boards are one small picture with holes. Without the file nothing is drawn.
// With real hills every site stands at the level of its house (LETTERED in hills.js, as the words of lettering.js).
import * as THREE from 'three';

const PART = 1000, TILE = 64, [SOLID, LATTICE, NET, BOARDS] = [0, 1, 2, 3], C = h => new THREE.Color('#' + h);
const NETS = [C('8a4a24'), C('8a4a24'), C('2b2d30'), C('34506b'), C('3c5a40')], GREEN = C('2c5a3c'), ORANGE = C('8a4a24'), STEEL = C('8d9196'), GREY = C('6f7175'), CAB = C('e8e6e0'), WIRE = C('2a2b2d'), CAGE = C('d8b21c'), PAINTS = [C('d9a514'), C('d9a514'), C('c8cbd0'), C('b3261e'), C('2f6db5')];
const hash = (a, b) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };

/** The picture: a plain tile, a lattice of a mast, netting, and boards with posts. White with holes; the colour comes from the corners. */
function picture() {
  const c = document.createElement('canvas'); c.width = TILE * 4; c.height = TILE; const g = c.getContext('2d'); g.clearRect(0, 0, c.width, c.height); g.fillStyle = g.strokeStyle = '#fff';
  g.fillRect(0, 0, TILE, TILE);
  g.save(); g.translate(TILE, 0); g.lineWidth = 7; g.strokeRect(3.5, 0, TILE - 7, TILE); g.lineWidth = 5; g.beginPath(); g.moveTo(4, 0); g.lineTo(TILE - 4, TILE); g.moveTo(TILE - 4, 0); g.lineTo(4, TILE); g.moveTo(0, 2.5); g.lineTo(TILE, 2.5); g.moveTo(0, TILE - 2.5); g.lineTo(TILE, TILE - 2.5); g.stroke(); g.restore();
  g.save(); g.translate(TILE * 2, 0); g.globalAlpha = .93; g.fillRect(0, 0, TILE, TILE); g.globalAlpha = 1; g.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) g.fillRect(i * 8 + 5, j * 8 + 5, 2, 2); g.restore();
  g.save(); g.translate(TILE * 3, 0); g.fillStyle = '#e4e4e4'; g.fillRect(0, 0, TILE, TILE); g.fillStyle = '#c9c9c9'; g.fillRect(0, 0, 3, TILE); g.fillRect(31, 0, 2, TILE); g.fillStyle = '#fff'; g.fillRect(0, 0, TILE, 5); g.fillStyle = '#bdbdbd'; g.fillRect(0, TILE - 4, TILE, 4); g.restore();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; return t;
}

/** Collects four-cornered faces: places, the way they face, their part of the picture, a colour, and the spot inside the house whose level they take. */
class Faces {
  constructor() { this.P = []; this.N = []; this.U = []; this.K = []; this.S = []; }
  /** p: four corners against the clock; tile and how often it repeats along and up (it cannot repeat in the picture, so the face is cut into pieces). */
  quad(p, n, tile, colour, spot, shade = 1, along = 1, up = 1) {
    const a = Math.max(1, Math.min(24, Math.round(along))), u = Math.max(1, Math.min(40, Math.round(up))), mix = (s, t) => [0, 1, 2].map(i => (p[0][i] * (1 - s) + p[1][i] * s) * (1 - t) + (p[3][i] * (1 - s) + p[2][i] * s) * t), e = .5 / (TILE * 4), u0 = tile / 4 + e, u1 = (tile + 1) / 4 - e;
    for (let i = 0; i < a; i++) for (let j = 0; j < u; j++) {
      for (const [s, t, U, V] of [[i / a, j / u, u0, 0.01], [(i + 1) / a, j / u, u1, 0.01], [(i + 1) / a, (j + 1) / u, u1, .99], [i / a, (j + 1) / u, u0, .99]]) { this.P.push(...mix(s, t)); this.N.push(...n); this.U.push(U, V); this.K.push(colour.r * shade, colour.g * shade, colour.b * shade); this.S.push(spot[0], spot[1], 0); }
    }
  }
  /** A beam between two points, four faces, of that picture. */
  beam(a, b, w, tile, colour, spot, each = 0) {
    const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], l = Math.hypot(...d), up = Math.abs(d[1]) > l * .9 ? [1, 0, 0] : [0, 1, 0], x = norm(cross(d, up)), y = norm(cross(d, x)), n = each ? l / each : 1;
    for (const [s, t, shade] of [[x, y, 1], [y, x.map(v => -v), .8], [x.map(v => -v), y.map(v => -v), .7], [y.map(v => -v), x, .9]]) { const o = t.map(v => v * w / 2), h = s.map(v => v * w / 2), c = (q, k) => [0, 1, 2].map(i => q[i] + o[i] + h[i] * k); this.quad([c(a, -1), c(a, 1), c(b, 1), c(b, -1)], t, tile, colour, spot, shade, 1, n); }
  }
  mesh(material) {
    const g = new THREE.BufferGeometry(), n = this.P.length / 3, index = new (n > 65535 ? Uint32Array : Uint16Array)(n / 4 * 6); for (let q = 0, k = 0; k < n; k += 4) index.set([k, k + 1, k + 2, k, k + 2, k + 3], (q++) * 6);
    for (const [name, list, w] of [['position', this.P, 3], ['normal', this.N, 3], ['uv', this.U, 2], ['color', this.K, 3], ['spot', this.S, 3]]) g.setAttribute(name, new THREE.BufferAttribute(new Float32Array(list), w));
    g.setIndex(new THREE.BufferAttribute(index, 1)); const m = new THREE.Mesh(g, material); m.frustumCulled = false; return m;
  }
}
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], norm = a => { const l = Math.hypot(...a) || 1; return a.map(v => v / l); };

export class Sites {
  constructor(base, signs, small) {
    this.small = small; this.parts = []; this.object = new THREE.Group(); this.object.visible = false;
    this.material = new THREE.MeshLambertMaterial({ map: picture(), vertexColors: true, alphaTest: .45, side: THREE.DoubleSide }); this.material.defines = { LETTERED: 1 };   // hills.js: all of a site takes the level of one spot inside its house
    this.material.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 spot;'); };
    const update = signs.update.bind(signs); signs.update = (x, y, D, on, all) => { update(x, y, D, on, all); const show = !!on && D < 6000 && this.parts.length > 0; if (this.object.visible !== show) { this.object.visible = show; signs.changed = true; } if (show) this.update(x, y, D, signs, all); };
    fetch(base + 'sites.json').then(r => r.ok ? r.json() : null).then(v => { if (v) this.read(v.list); }).catch(() => {});
  }
  read(list) {
    const parts = new Map();
    list.forEach(([x, y, high, crane, ring, street], i) => { const a = Math.floor(x / PART), b = Math.floor(y / PART), key = a + '_' + b; let p = parts.get(key); if (!p) parts.set(key, p = { x: a * PART, y: b * PART, list: [] }); p.list.push({ x: x - p.x, y: y - p.y, high, crane, ring, street, i }); });
    this.parts = [...parts.values()];
  }
  /** All sites in view at once held the map for a tenth of a second as it opened: now one square is built with each picture, the nearest first (`all`: test pictures get everything). */
  update(x, y, D, signs, all) {
    let next = null, least = 1e9;
    const reach = Math.min(Math.max(D * 1.3, 900), this.small ? 2000 : 4500);
    for (const p of this.parts) {
      const gap = Math.hypot(Math.max(p.x - x, 0, x - p.x - PART), Math.max(p.y - y, 0, y - p.y - PART)), near = gap < reach;
      if (near && !p.mesh) { if (all) this.build(p); else if (gap < least) { least = gap; next = p; } } if (p.mesh && p.mesh.visible !== near) { p.mesh.visible = near; signs.changed = true; }
    }
    if (next) { this.build(next); signs.changed = true; }
  }
  build(p) {
    const f = new Faces();
    for (const s of p.list) {
      const n = s.ring.length / 2, at = (x, y, up) => [s.x + x, up, -(s.y + y)], spot = [s.x, -s.y], H = s.high, R = []; for (let i = 0; i < n; i++) R.push([s.ring[i * 2] / 10, s.ring[i * 2 + 1] / 10]);
      let best = -1, bestLong = 0;
      for (let i = 0; i < n; i++) {
        const a = R[i], b = R[(i + 1) % n], long = Math.hypot(b[0] - a[0], b[1] - a[1]); if (long < 1) continue; const t = [(b[0] - a[0]) / long, (b[1] - a[1]) / long], o = [t[1], -t[0]], N = [o[0], 0, -o[1]], on = s.street[i] === '1';   // o: outwards
        if (on && long > bestLong) { best = i; bestLong = long; }
        // netting round the top floors, a hand out from the wall
        const band = Math.min(Math.max(H * .12, 4), 9), q = (c, d, up) => at(c[0] + o[0] * d, c[1] + o[1] * d, up); if (H <= 60) /* a tower steps in on its way up, and netting along the outline of its foot hung in the air round its top (The Brook, job 259) */ f.quad([q(a, .35, H - band), q(b, .35, H - band), q(b, .35, H + 1.6), q(a, .35, H + 1.6)], N, NET, NETS[Math.floor(hash(s.i, 2) * NETS.length)], spot, .8 + .12 * hash(s.i, i), long / 3, (band + 1.6) / 3);
        // the board fence along the street, with a gate's width left out in the longest stretch
        if (on && long > 3 && !this.small) f.quad([q(a, 2.1, 0), q(b, 2.1, 0), q(b, 2.1, 2.4), q(a, 2.1, 2.4)], N, BOARDS, GREEN, spot, 1, long / 2.4, 1);
      }
      if (best < 0) for (let i = 0; i < n; i++) { const a = R[i], b = R[(i + 1) % n], long = Math.hypot(b[0] - a[0], b[1] - a[1]); if (long > bestLong) { best = i; bestLong = long; } }
      const a = R[best], b = R[(best + 1) % n], t = [(b[0] - a[0]) / bestLong, (b[1] - a[1]) / bestLong], o = [t[1], -t[0]], along = (u, d, up) => at(a[0] + t[0] * u + o[0] * d, a[1] + t[1] * u + o[1] * d, up);
      // the hoist: a mast up the wall and its cage somewhere on the way
      if (bestLong > 6) { const u = bestLong * (.25 + .2 * hash(s.i, 3)), up = H * (.15 + .7 * hash(s.i, 4)); f.beam(along(u, 1.1, 0), along(u, 1.1, H + 4), .8, LATTICE, STEEL, spot, 1.5); for (const e of [-1, 1]) f.beam(along(u + e * 1.15, 1.0, up + 1.3), along(u + e * 1.15, 1.9, up + 1.3), 1.5, SOLID, CAGE, spot); }
      // the tower crane: mast, slewing ring, cab, jib and counter-jib with its weights, the tie rods over the tower's head, the trolley and the hook
      if (s.crane && bestLong > 8) {
        const u = bestLong * (.62 + .2 * hash(s.i, 5)), foot = (up, du = 0, dd = 0) => along(u + du, 3.2 + dd, up), top = H + 10 + 8 * hash(s.i, 6), paint = PAINTS[Math.floor(hash(s.i, 7) * PAINTS.length)], turn = hash(s.i, 8) * Math.PI * 2, jib = Math.min(Math.max(30 + H * .25, 36), 60), back = 13, m = foot(0);
        const out = (r, up) => [m[0] + Math.cos(turn) * r, up, m[2] + Math.sin(turn) * r];
        f.beam(foot(0), foot(top), 2, LATTICE, paint, spot, 2); f.beam(foot(top), foot(top + 1.2), 2.6, SOLID, GREY, spot); f.beam(out(0, top + 1.2), out(0, top + 8.5), 1.4, LATTICE, paint, spot, 1.6);
        f.beam(out(-back, top + 2), out(jib, top + 2), 1.5, LATTICE, paint, spot, 1.5); f.beam(out(-back, top + 1.6), out(-back + 4.5, top + 1.6), 2.6, SOLID, GREY, spot);
        const side = [Math.cos(turn + Math.PI / 2) * 1.5, 0, Math.sin(turn + Math.PI / 2) * 1.5], cab = out(1.6, top + .2); f.beam([cab[0] + side[0], cab[1], cab[2] + side[2]], [cab[0] + side[0], cab[1] + 2.2, cab[2] + side[2]], 1.9, SOLID, CAB, spot);
        for (const [r, w] of [[jib * .62, .12], [jib * .3, .12], [-back + 1, .14]]) f.beam(out(0, top + 8.3), out(r, top + 2.8), w, SOLID, WIRE, spot);
        const reach = jib * (.3 + .55 * hash(s.i, 9)), drop = 6 + (top - 8) * hash(s.i, 10) * .7; f.beam(out(reach - .7, top + 1.1), out(reach + .7, top + 1.1), .9, SOLID, GREY, spot); f.beam(out(reach, top + 1), out(reach, top + 1 - drop), .09, SOLID, WIRE, spot); f.beam(out(reach, top + 1 - drop), out(reach, top - .2 - drop), .7, SOLID, paint, spot);
      }
    }
    p.mesh = f.mesh(this.material); p.mesh.position.set(p.x, 0, -p.y); this.object.add(p.mesh); p.list = null;
  }
}
