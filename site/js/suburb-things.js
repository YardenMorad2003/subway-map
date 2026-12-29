// Mailboxes on a post at the curb, as they stand before houses where the letter carrier drives by: one mesh for a square. Where they stand is made up (tools/suburbs/streets.py); streets.js adds them near the camera.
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
