// What stands along the streets of the suburbs and is not a street object of the city: mailboxes on a post at the curb, as they stand before houses where the letter carrier drives by (made up),
// the concrete barrier in the middle of a highway (worked out) and the green boards at its exits (what they say is real, tools/suburbs/streets.py). streets.js adds them near the camera.
import * as THREE from 'three';

const TONES = ['#16171a', '#16171a', '#d9d6cc', '#d9d6cc', '#5d6468', '#2f4a36', '#7a2a22', '#b9b2a6'], material = new THREE.MeshLambertMaterial({ vertexColors: true }); let shape = null;

/** A post of 1.05 m with a box of sheet metal, round on top, its door towards +x. */
function model() {
  const parts = [[new THREE.BoxGeometry(.09, 1.05, .09).translate(-.02, .525, 0), [.50, .42, .33]], [new THREE.BoxGeometry(.30, .03, .14).translate(0, 1.065, 0), [.50, .42, .33]], [new THREE.BoxGeometry(.48, .12, .17).translate(.06, 1.14, 0), [1, 1, 1]], [new THREE.CylinderGeometry(.085, .085, .48, 8, 1, false, -Math.PI / 2, Math.PI).rotateZ(Math.PI / 2).rotateX(Math.PI / 2).translate(.06, 1.2, 0), [1, 1, 1]]];
  const P = [], N = [], C = []; for (const [g, c] of parts) { const flat = g.toNonIndexed(); P.push(...flat.attributes.position.array); N.push(...flat.attributes.normal.array); for (let i = 0; i < flat.attributes.position.count; i++) C.push(...c); g.dispose(); }
  const out = new THREE.BufferGeometry(); out.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); out.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); out.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); return out;
}

/** @param list x, y, turn and a chance for every box, in metres from the square's corner; @returns a mesh to put at that corner, or null */
export function mailboxes(list) {
  const n = list.length / 4; if (!n) return null; const m = new THREE.InstancedMesh(shape ||= model(), material, n), at = new THREE.Matrix4(), p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(1, 1, 1), up = new THREE.Vector3(0, 1, 0), tone = new THREE.Color(); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  for (let i = 0; i < n; i++) { const x = list[i * 4], y = list[i * 4 + 1], r = list[i * 4 + 3]; m.setMatrixAt(i, at.compose(p.set(x, 0, -y), q.setFromAxisAngle(up, list[i * 4 + 2] + (r - .5) * .16), s)); m.setColorAt(i, tone.set(TONES[Math.floor(r * 97) % TONES.length])); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  m.userData.ball = [(x0 + x1) / 2, -(y0 + y1) / 2, Math.hypot(x1 - x0, y1 - y0) / 2 + 2]; m.boundingSphere = new THREE.Sphere(new THREE.Vector3(m.userData.ball[0], 0, m.userData.ball[1]), m.userData.ball[2]); m.geometry = shape; return m;
}

const done = m => { m.dispose = () => { m.geometry.dispose(); m.material.map?.dispose(); if (m.material.map) m.material.dispose(); }; return m; };

/** The barrier in the middle of a highway, 81 cm of concrete. @param list x, y, x, y of every straight piece, in metres from the square's corner; @returns a mesh or null */
export function barriers(list) {
  const n = list.length / 4; if (!n) return null; const P = [], N = [], C = [], H = .81, W = .3, T = .1; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  const face = (a, b, c, d, nx, ny, nz, tone) => { for (const p of [a, b, c, a, c, d]) { P.push(...p); N.push(nx, ny, nz); C.push(tone, tone, tone * .97); } };
  for (let i = 0; i < n; i++) {
    const ax = list[i * 4], ay = list[i * 4 + 1], bx = list[i * 4 + 2], by = list[i * 4 + 3], l = Math.hypot(bx - ax, by - ay) || 1, ux = -(by - ay) / l, uy = (bx - ax) / l, at = (x, y, o, h) => [x + ux * o, h, -(y + uy * o)], lean = .93, flat = .36;
    face(at(ax, ay, W, 0), at(bx, by, W, 0), at(bx, by, T, H), at(ax, ay, T, H), ux * lean, flat, -uy * lean, .62); face(at(bx, by, -W, 0), at(ax, ay, -W, 0), at(ax, ay, -T, H), at(bx, by, -T, H), -ux * lean, flat, uy * lean, .62); face(at(ax, ay, T, H), at(bx, by, T, H), at(bx, by, -T, H), at(ax, ay, -T, H), 0, 1, 0, .7);
    x0 = Math.min(x0, ax, bx); x1 = Math.max(x1, ax, bx); y0 = Math.min(y0, ay, by); y1 = Math.max(y1, ay, by);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3));
  const m = done(new THREE.Mesh(g, material)); m.userData.ball = [(x0 + x1) / 2, -(y0 + y1) / 2, Math.hypot(x1 - x0, y1 - y0) / 2 + 2]; return m;
}

/** Steel guard rails: a beam on posts every 3.8 m, the road to the left of each piece. @param list x, y, x, y of every straight piece; @returns a mesh or null */
export function rails(list) {
  const n = list.length / 4; if (!n) return null; const P = [], N = [], C = []; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  const face = (a, b, c, d, nx, nz, tone) => { for (const [p, s] of [[a, 1], [b, 1], [c, 1], [a, 1], [c, 1], [d, 1], [a, -1], [c, -1], [b, -1], [a, -1], [d, -1], [c, -1]]) { P.push(...p); N.push(nx * s, .25, nz * s); C.push(tone, tone, tone * 1.02); } };   // seen from both sides
  for (let i = 0; i < n; i++) {
    const ax = list[i * 4], ay = list[i * 4 + 1], bx = list[i * 4 + 2], by = list[i * 4 + 3], l = Math.hypot(bx - ax, by - ay) || 1, dx = (bx - ax) / l, dy = (by - ay) / l, ux = -dy, uy = dx, at = (s, h, o = 0) => [ax + dx * s + ux * o, h, -(ay + dy * s + uy * o)];
    face(at(0, .46, .06), at(l, .46, .06), at(l, .78, .06), at(0, .78, .06), ux, -uy, .66); for (let s = .4, m = Math.max(1, Math.round(l / 3.8)), k = 0; k <= m; k++, s = .4 + (l - .8) * k / m) face(at(s - .07, 0), at(s + .07, 0), at(s + .07, .74), at(s - .07, .74), ux, -uy, .5);
    x0 = Math.min(x0, ax, bx); x1 = Math.max(x1, ax, bx); y0 = Math.min(y0, ay, by); y1 = Math.max(y1, ay, by);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3));
  const m = done(new THREE.Mesh(g, material)); m.userData.ball = [(x0 + x1) / 2, -(y0 + y1) / 2, Math.hypot(x1 - x0, y1 - y0) / 2 + 2]; return m;
}

const SLOT = [256, 160], WIDE = 4.4, HIGH = 2.75, FOOT = 2.1;
/** Paint one board: white on green, the number of the exit in a tab on top, the number of the road, then where it leads. */
function board(c, x, y, text) {
  const [w, h] = SLOT, lines = text.split('|'), exit = /^EXIT /.test(lines[0]) ? lines.shift() : '', top = exit ? 30 : 0; c.save(); c.translate(x, y); c.fillStyle = '#b9bcba'; c.fillRect(0, 0, w, h);
  const plate = (px, py, pw, ph) => { c.fillStyle = '#0b6a41'; c.beginPath(); c.roundRect(px, py, pw, ph, 9); c.fill(); c.strokeStyle = '#f4f5f1'; c.lineWidth = 3; c.beginPath(); c.roundRect(px + 4, py + 4, pw - 8, ph - 8, 6); c.stroke(); };
  plate(0, top, w, h - top); c.fillStyle = '#f4f5f1'; c.textAlign = 'center'; c.textBaseline = 'middle';
  if (exit) { plate(w - 118, 0, 118, 36); c.fillStyle = '#f4f5f1'; c.font = 'bold 19px Arial, Helvetica, sans-serif'; c.fillText(exit, w - 59, 19, 104); }
  const room = h - top - 16, each = Math.min(40, room / Math.max(1, lines.length)); lines.forEach((l, i) => { c.font = `bold ${Math.round(each * .68)}px Arial, Helvetica, sans-serif`; c.fillText(l, w / 2, top + 8 + (room - each * lines.length) / 2 + each * (i + .5), w - 26); }); c.restore();
}

/** The green boards of a square on two posts each. @param list [x, y, the way it looks, text] in metres from the square's corner; @returns a group of two meshes, or null */
export function boards(list) {
  const n = list.length; if (!n || typeof document === 'undefined') return null; const cols = Math.min(n, 4), rows = Math.ceil(n / 4), canvas = document.createElement('canvas'); canvas.width = cols * SLOT[0]; canvas.height = rows * SLOT[1]; const c = canvas.getContext('2d');
  const P = [], N = [], UV = [], Q = [], QN = [], QC = []; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  list.forEach(([x, y, turn, text], i) => {
    const col = i % 4, row = Math.floor(i / 4); board(c, col * SLOT[0], row * SLOT[1], text); const fx = Math.cos(turn), fy = Math.sin(turn), sx = -fy, sy = fx, at = (s, h, f = 0) => [x + sx * s + fx * f, h, -(y + sy * s + fy * f)], u0 = col / cols, u1 = (col + 1) / cols, v1 = 1 - row / rows, v0 = 1 - (row + 1) / rows;
    const a = at(-WIDE / 2, FOOT, .08), b = at(WIDE / 2, FOOT, .08), d = at(WIDE / 2, FOOT + HIGH, .08), e = at(-WIDE / 2, FOOT + HIGH, .08); for (const [p, u, v] of [[a, u0, v0], [b, u1, v0], [d, u1, v1], [a, u0, v0], [d, u1, v1], [e, u0, v1]]) { P.push(...p); N.push(fx, 0, -fy); UV.push(u, v); }
    const quad = (p, q, r, s, nx, nz, tone) => { for (const v of [p, q, r, p, r, s]) { Q.push(...v); QN.push(nx, 0, nz); QC.push(tone, tone, tone); } };
    quad(at(WIDE / 2, FOOT), at(-WIDE / 2, FOOT), at(-WIDE / 2, FOOT + HIGH), at(WIDE / 2, FOOT + HIGH), -fx, fy, .5);   // the back
    for (const s of [-WIDE * .3, WIDE * .3]) for (const [o, f, nx, nz] of [[-.09, .09, fx, -fy], [.09, -.09, -fx, fy]]) quad(at(s + o, 0, -.02 + f - .09), at(s - o, 0, -.02 + f - .09), at(s - o, FOOT + HIGH - .2, -.02 + f - .09), at(s + o, FOOT + HIGH - .2, -.02 + f - .09), nx, nz, .45);
    for (const s of [-WIDE * .3, WIDE * .3]) for (const side of [-1, 1]) quad(at(s + .09 * side, 0, side > 0 ? -.2 : -.02), at(s + .09 * side, 0, side > 0 ? -.02 : -.2), at(s + .09 * side, FOOT + HIGH - .2, side > 0 ? -.02 : -.2), at(s + .09 * side, FOOT + HIGH - .2, side > 0 ? -.2 : -.02), sx * side, -sy * side, .4);
    x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
  });
  const map = new THREE.CanvasTexture(canvas); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 4; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(UV, 2));
  const h = new THREE.BufferGeometry(); h.setAttribute('position', new THREE.Float32BufferAttribute(Q, 3)); h.setAttribute('normal', new THREE.Float32BufferAttribute(QN, 3)); h.setAttribute('color', new THREE.Float32BufferAttribute(QC, 3));
  const ball = [(x0 + x1) / 2, -(y0 + y1) / 2, Math.hypot(x1 - x0, y1 - y0) / 2 + 5], out = [done(new THREE.Mesh(g, new THREE.MeshLambertMaterial({ map }))), done(new THREE.Mesh(h, material))]; for (const m of out) m.userData.ball = ball; return out;
}
