// Sports fields, running tracks, pools and the stalls of parking lots in the suburbs, for the view from the air (site/data/w/p_I_J.json from tools/suburbs/grounds.py); computers only.
import * as THREE from 'three';
import { read, shapes } from './suburb-ground-shapes.js';

const material = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -6 }), files = new Map();

/** The bytes of one square as tools/suburbs/grounds.py packs them, or null. */
export function file(base, i, j) {
  const name = `${Math.floor(i / 6)}_${Math.floor(j / 6)}`; if (!files.has(name)) { if (files.size > 6) files.delete(files.keys().next().value); files.set(name, fetch(`${base}w/p_${name}.json`).then(r => r.ok ? r.json() : {}).catch(() => ({}))); }
  return files.get(name).then(async all => { const text = all[`${i}_${j}`]; if (!text) return null; const raw = Uint8Array.from(atob(text), c => c.charCodeAt(0)); return new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer()); });
}

/** pace.js: a slow device that gives up a share of its things gives these up with the yards. */
export function spare(share) { material.visible = share >= 1; }

/** Meshes for a square, with `userData.ball` as streets.js wants it. */
export function grounds(bytes) {
  return shapes(read(bytes)).filter(q => q.P.length).map(q => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(q.P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(q.N, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(q.C, 3)); const m = new THREE.Mesh(g, material); m.userData.ball = [(q.x0 + q.x1) / 2, -(q.y0 + q.y1) / 2, Math.hypot(q.x1 - q.x0, q.y1 - q.y0) / 2 + 120]; m.dispose = () => g.dispose(); return m; });
}

/** By night these plain things keep a sixth of their brightness, a little blue: three.js's own lights don't know the map's night. */
export function dim(day) { const k = .15 + .85 * day; material.color.setRGB(k * (.86 + .14 * day), k * (.93 + .07 * day), k); }
