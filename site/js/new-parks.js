// Parks that opened after the aerial photo of 2016 was taken (Domino Park, Pier 26, Pier 97, Gansevoort Peninsula, Pier 76, Hunters Point South): from the air the photo shows
// building sites and bare decks there. Their lawns, fields, beds and squares are laid over it as plain colours, as soon as the camera is too far or too high for the real
// surfaces of lawns.js, which show the same outlines from close by. Data: site/data/new-parks.json, written by tools/lawns/waterside.py (outlines from OpenStreetMap;
// the colours are chosen by eye to sit beside the photo's own lawns). Computers only.
import * as THREE from 'three';
import { floored, shared } from './railway.js';

const COLOUR = { 1: '26351f', 2: '4a5030', 3: '3c4d27', 4: '3c4d27', 5: '2f3f24', 6: '5d4f3c', 7: '7f7a6c', 8: 'a39474', 9: '31502f', 10: '8a5236', 11: '703d30', 12: '39506c', 13: '434c54', 14: '625f59', 15: '4f8b9a', 16: '9a968e' };   // by the kinds of ground in tools/lawns/gather.py

export class NewParks {
  /** `over`: the file of shapes that lie on the streets, not under them: roadways that have become plazas (tools/opendata/plazas.py; their colours are measured in the city's photos). */
  constructor(base, real, close, over) {
    this.over = over;     this.object = new THREE.Group(); this.object.visible = false;
    const m = this.material = new THREE.MeshLambertMaterial({ vertexColors: true, transparent: true }); m.customProgramCacheKey = () => over ? 'new-plazas' : 'new-parks';
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, real, { uLawn: close, uDay: shared.uDay });
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = (modelMatrix * vec4(position, 1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt; uniform float uReal, uLawn, uDay;\nfloat speck(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1., 0.), vec2(127.1, 311.7)), dot(i + vec2(0., 1.), vec2(127.1, 311.7)), dot(i + 1., vec2(127.1, 311.7)))) * 43758.5453); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }')
        .replace('#include <color_fragment>', `#include <color_fragment>
          { float far = distance(vAt, cameraPosition), near = ${over ? '0. *' : ''} uLawn * (1. - smoothstep(330., 560., far)) * (1. - smoothstep(160., 480., far)) * (1. - .8 * smoothstep(60., 260., cameraPosition.y));   // where lawns.js shows the real surface
            diffuseColor.rgb *= .72 + .28 * speck(vAt.xz / 3.) + .28 * speck(vAt.xz / 23.); diffuseColor.rgb *= mix(vec3(.13, .15, .19), vec3(1.), uDay);   /* three.js's lights don't know the map's night: without this the new parks glow in the dark */ diffuseColor.a = uReal * (1. - near); if (diffuseColor.a < .004) discard; }`);
    };
    floored(m); this.load(base).catch(() => {});   // a build without the file simply shows the photo
  }
  async load(base) {
    const r = await fetch(base + (this.over || 'new-parks.json')); if (!r.ok) return; const d = await r.json(), P = [], C = [], I = [], c = new THREE.Color();
    for (const [kind, ...rings] of d.shapes) {
      const line = r => { const o = []; for (let i = 0; i < r.length; i += 2) o.push(new THREE.Vector2(r[i] / 10, r[i + 1] / 10)); return o; }, [out, ...holes] = rings.map(line), from = P.length / 3; c.set('#' + (kind.length ? kind : COLOUR[kind] || COLOUR[16])); if (this.over) c.multiplyScalar(.72);
      if (!THREE.ShapeUtils.isClockWise(out)) out.reverse(); for (const h of holes) if (THREE.ShapeUtils.isClockWise(h)) h.reverse();
      for (const p of [out, ...holes].flat()) { P.push(p.x, 0, -p.y); C.push(c.r, c.g, c.b); } const all = [out, ...holes].flat(); for (const [a, b, c] of THREE.ShapeUtils.triangulateShape(out, holes)) { const up = (all[b].x - all[a].x) * (all[c].y - all[a].y) - (all[b].y - all[a].y) * (all[c].x - all[a].x) > 0; I.push(from + a, from + (up ? b : c), from + (up ? c : b)); }   // counter-clockwise on the map faces up
    }
    if (!I.length) return; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(P.map((_, i) => i % 3 === 1 ? 1 : 0), 3)); g.setIndex(I);
    const m = new THREE.Mesh(g, this.material); m.renderOrder = this.over ? -10.65 : -16.9; m.receiveShadow = true; m.matrixAutoUpdate = false; this.object.add(m); this.changed = true;
  }
  /** `on`: the realistic look; the plain map keeps its own colours. D: metres from the camera to what it looks at. */
  update(on, D) { this.object.visible = on && D < 30000; }
}
