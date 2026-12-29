// Trees near the point you are looking at. Data: site/data/t/, made by tools/photo/trees.py and kinds.py, packed by tools/tight.py.
// Far away each tree is one flat card. Near the camera it is a real one, built by trees-near.js out of a trunk, branches and sprays of leaves; the card fades away as the real one comes in.
import * as THREE from 'three';
import { shared } from './railway.js';
import { felled, unzip } from './shapes.js';
import { Litter } from './litter.js';
import { ALOFT, CLUMPS, KINDS, LOOKS, NIGHT, NearTrees, PICTURE, SHADE, THROUGH } from './trees-near.js';

const CELL = 2000, WIDE = 4, PART = CELL / WIDE;   // the squares of the data, in metres; into how many by how many smaller ones each is cut, which are drawn, or skipped when out of view
const FULL = 600;   // metres from the camera up to which every tree is drawn
const LOW = 1200, HIGH = 1700;   // phones have room for trees only near the ground: they load when the camera comes below the first height, in metres, and go when it rises above the second
/** Two lists of trees as one. */
const joined = (a, b) => { const all = { n: a.n + b.n }; for (const k of ['x', 'y', 'kind']) { all[k] = new a[k].constructor(all.n); all[k].set(a[k].subarray(0, a.n)); all[k].set(b[k].subarray(0, b.n), a.n); } return all; };

const SIZES = [1.05, 4.05, 4.9].map(v => v / .88);   // how wide a tree is at each of the 16 steps it is stored in; tools/trees/canopy.py has the same
const width = t => SIZES[0] + SIZES[1] * t + SIZES[2] * t ** 3;

// Trees on a roof of the city's list: how high it is, and its outline in map metres. Riverside State Park lies on the sewage works beside the Hudson (tools/roofs/riverside.py plants them).
const ROOFS = { '-1_5': [21.2, [-657, 10683, -668, 10675, -757, 10493, -804, 10406, -637, 10322, -473, 10603, -445, 10629, -400, 10710, -364, 10753, -318, 10835, -391, 10868, -424, 10819, -532, 10877, -592, 10763, -623, 10676]] };
const lofty = k => { const r = ROOFS[k]; if (!r) return null; const [h, p] = r; return (x, z) => { let odd = false; for (let i = 0, j = p.length - 2; i < p.length; j = i, i += 2) if (p[i + 1] > -z !== p[j + 1] > -z && x < (p[j] - p[i]) * (-z - p[i + 1]) / (p[j + 1] - p[i + 1]) + p[i]) odd = !odd; return odd ? h : 0; }; };

export class Trees {
  constructor(base, small, renderer) {
    this.base = base; this.small = small; this.object = new THREE.Group(); this.cells = new Map(); this.packs = new Map(); this.most = 1; this.size = { value: 1 }; this.near = new NearTrees(this, renderer); this.waiting = 0; this.low = !small; this.grown = small ? 0 : 1; this.litter = new Litter(this); this.loaded = 0; this.object.add(this.near.object, this.litter.object);
    // Each far tree is one flat card that always faces you, with a small picture of the near model on it: millions of real trees are too much for an ordinary computer. The second half of the card is its trunk, for the shadow only.
    this.card = new THREE.BufferGeometry(); this.card.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0, -1, 0, 1, 1, 0, 1, 1, 1, 1, -1, 1, 1], 3)); this.card.setAttribute('normal', new THREE.Float32BufferAttribute(Array(8).fill([0, 1, 0]).flat(), 3)); this.card.setIndex([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]);
    const own = (s, more, eye, rest) => {
      Object.assign(s.uniforms, { uSize: this.size, uFar: this.near.far, uKind: KINDS.uniform, uDay: shared.uDay, uFall: shared.uFall, uPictures: this.near.pictures }); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec4 tree; uniform float uSize, uFall; uniform vec2 uFar; ${more} ${KINDS.shape}`).replace('#include <begin_vertex>', `
        int sort = int(tree.w) & 7; float own = fract(tree.w), lift = floor(tree.w / 8.) * .1, grown = modelMatrix[1][1], big = abs(tree.z) * .88 * uSize * grown; vec3 wide = big * uKind[sort].xyx * build(own).xyx, mid = vec3(tree.x, middle(sort, big), tree.y), toward = ${eye};
        vec3 out1 = normalize(toward / wide), right = abs(out1.y) > .999 ? vec3(1., 0., 0.) : normalize(cross(vec3(0., 1., 0.), out1)), up = cross(out1, right), transformed; ${rest}
        transformed.y = (transformed.y + lift) / grown;`); };   // how much a thinned square's trees grow comes as the height of its mesh
    const seen = 'varying vec2 vPic; varying vec3 vPick, vTint, vTint2, vRight, vUp, vOut; varying float vFade, vWood, vLamp, vLost, vOwn;';
    this.material = new THREE.MeshLambertMaterial({ color: '#fff', side: THREE.DoubleSide, alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });   // the canvas itself stays solid, as with the walls
    this.material.onBeforeCompile = s => {
      own(s, seen, 'cameraPosition - modelMatrix[3].xyz - mid - vec3(0., lift, 0.)', `
        vec2 at = vec2(position.x * ${PICTURE.side}, position.y > 0. ? ${PICTURE.side} : -max(${PICTURE.side}, mid.y / wide.y * up.y + .04)); float flip = fract(own * 7.) < .5 ? 1. : -1., high = clamp((asin(out1.y) - ${LOOKS[0]}) / ${LOOKS[1] - LOOKS[0]}, 0., 1.999);
        vFade = smoothstep(-6., 0., length(toward) - swap(uFar, own)); transformed = vFade > 0. ? mid + (right * at.x + up * at.y) * wide : mid; vPic = vec2(at.x * flip * ${PICTURE.x} + .5, (at.y - ${PICTURE.low}) * ${PICTURE.y}); vWood = up.y > .55 ? at.y / up.y : 0.;
        vPick = vec3(float(sort * 6) + step(.5, fract(own * 13.)) * 3. + floor(high), 0., smoothstep(.2, .8, fract(high))); vPick.y = vPick.x + 1.; vec2 season = autumn(sort, own, uFall); vTint = dress(sort, own, .2, season.x); vTint2 = dress(sort, own, .8, season.x); { vec3 dim = min(1., .3 + .7 * grown) * mix(vec3(1.), vec3(1., .93, 1.065), 1. - season.x); vTint *= dim; vTint2 *= dim; } vLost = season.y; vOwn = own; vLamp = lamp(tree.z, own, transformed.y); mat3 v = mat3(viewMatrix); vRight = v * right * flip; vUp = v * up; vOut = v * out1;`);
      s.fragmentShader = s.fragmentShader.replace('#include <shadowmap_pars_fragment>', SHADE).replace('#include <common>', `#include <common>\nuniform lowp sampler2DArray uPictures; uniform float uDay; ${ALOFT} ${CLUMPS} ${seen}`).replace('#include <color_fragment>', `
        vec4 t = mix(texture(uPictures, vec3(vPic, vPick.x)), texture(uPictures, vec3(vPic, vPick.y)), vPick.z); float solid = clamp((t.a - .10 - .30 * vLost) * 1.35, 0., 1.); vec2 ball = vec2((vPic.x - .5) * ${1 / PICTURE.x}, vPic.y * ${1 / PICTURE.y} + ${PICTURE.low}); { float turn = atan(ball.y, ball.x), edge = 1.04 + .15 * sin(turn * 3. + vOwn * 40.) + .09 * sin(turn * 7. + vOwn * 90.); solid *= 1. - smoothstep(-.9, -.55, ball.y) * smoothstep(edge - .1, edge, length(ball)); }   /* every crown has its own outline */
        if (solid < .06 || vFade < 1. && vFade <= fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))))) discard;
<<<<<<< HEAD
        t.rgb /= max(t.a, .02); float up = aloft(), deep = mix(1., .58 + .42 * smoothstep(-1., .7, vPic.y * ${1 / PICTURE.y} + ${PICTURE.low}), up); t.r = mix(t.r, .20 + .42 * t.r, .8 * up); diffuseColor = vec4(mix(vec3(.27, .235, .20) * (1. - .72 * up), mix(vTint, vTint2, fract(t.r * 9.)), max(smoothstep(-1.05, -.95, vWood), smoothstep(.05, .06, abs(vPic.x - .5)))) * t.r * 2. * deep, solid); float leafy = max(smoothstep(-1.05, -.95, vWood), smoothstep(.05, .06, abs(vPic.x - .5))) * mix(.6, 1., up), clump = clumps(ball, vOwn); vec2 slope = vec2(clump - clumps(ball - vec2(.22, 0.), vOwn), clump - clumps(ball - vec2(0., .22), vOwn)); diffuseColor.rgb *= mix(1., (.68 + .44 * smoothstep(-.55, .5, clump)) * (1. + .34 * clamp(-slope.y, -1., 1.)) * (1. + .20 * ball.y), leafy);   /* depth in a crown from afar: dark gaps between its clumps, each clump lighter on top */ ${small ? 'diffuseColor.rgb *= 1. - .2 * up;' : ''} ${NIGHT}`)
=======
        t.rgb /= max(t.a, .02); float up = aloft(), deep = mix(1., .58 + .42 * smoothstep(-1., .7, vPic.y * ${1 / PICTURE.y} + ${PICTURE.low}), up); t.r = mix(t.r, .20 + .42 * t.r, .8 * up); diffuseColor = vec4(mix(vec3(.27, .235, .20) * (1. - .72 * up), mix(vTint, vTint2, fract(t.r * 9.)), max(smoothstep(-1.05, -.95, vWood), smoothstep(.05, .06, abs(vPic.x - .5)))) * t.r * 2. * deep, solid); float leafy = max(smoothstep(-1.05, -.95, vWood), smoothstep(.05, .06, abs(vPic.x - .5))) * mix(.6, 1., up), clump = clumps(ball, vOwn); vec2 slope = vec2(clump - clumps(ball - vec2(.22, 0.), vOwn), clump - clumps(ball - vec2(0., .22), vOwn)); diffuseColor.rgb *= mix(1., (.66 + .40 * smoothstep(-.55, .5, clump)) * (1. + .30 * clamp(-slope.y, -1., 1.)) * (1. + .10 * ball.y), leafy) * (1. + .2 * up);   /* from the air crowns keep the lightness they had before they got clumps. Depth in a crown from afar: dark gaps between its clumps, each clump lighter on top */ ${small ? 'diffuseColor.rgb *= 1. - .2 * up;' : ''} ${NIGHT}`)
>>>>>>> 641759ebfe7ee09beb07318e4c092362ddea2d80
        .replace('#include <normal_fragment_begin>', `vec2 lie = t.gb * 2. - 1.; if (up > 0.) lie = mix(lie, ball * .8 / max(1., length(ball)), .6 * up); lie = clamp(lie - slope * .45 * leafy, -.95, .95);   /* each clump has a lit and a shaded side */ vec3 normal = normalize(vRight * lie.x + vUp * lie.y + vOut * sqrt(max(1. - dot(lie, lie), .01))), nonPerturbedNormal = normal;`)
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>\n${THROUGH(small ? 't.r' : 't.r * 2.')}`); };   // phones draw no shade on the trees, so less light comes through
    // In the shadow map the card faces the sun, and stands behind the crown so that a tree never shades itself. Where the map is fine enough, light falls through between the leaves; from the air that would only be specks on the crowns below.
    this.aloft = { value: 0 }; this.cast = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); this.cast.onBeforeCompile = s => {
      s.uniforms.uAloft = this.aloft; own(s, 'varying vec2 vAt; varying vec2 vLeaf;', 'vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2])', `vec3 sun = normalize(toward);
        if (position.z > .5) { transformed = vec3(tree.x, position.y * mid.y, tree.y) + right * position.x * max(big * .06, .2); vAt = vLeaf = vec2(0.); }
        else { vAt = position.xy * 1.08; vec3 flat3 = right * vAt.x + up * vAt.y; if (sort == 6) flat3.xz *= 1. - .45 * flat3.y; vLeaf = vec2(own, big); transformed = mid + flat3 * wide - sun * length(sun * wide) * 1.2; transformed += sun * max(.1 - transformed.y, 0.) / max(sun.y, .2); }`);   // the foot of the card would sink into the ground
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vAt, vLeaf; uniform float uAloft;').replace('#include <alphatest_fragment>', `if (vLeaf.y > 0.) {
        vec2 p = vAt * vLeaf.y * 1.5 + vLeaf.x * 61.; float grain = length(fwidth(vAt)) * vLeaf.y, fine = (1. - smoothstep(.35, .8, grain)) * (1. - uAloft), far = length(vAt), h = sin(p.x * 3.1 + 1.7 * sin(p.y * 1.9)) * sin(p.y * 3.7 + 1.3 * sin(p.x * 2.3)) + .6 * sin(p.x * 7.3 + p.y * 2.1) * sin(p.y * 6.7 - p.x * 3.3);
        if (far * (1. + mix(.1 * fine, .14, uAloft) * sin(atan(vAt.y, vAt.x) * 7. + vLeaf.x * 40.) + uAloft * (.10 * sin(atan(vAt.y, vAt.x) * 17. + vLeaf.x * 90.) + .06 * sin(p.x * 5. + 2. * sin(p.y * 3.)))) > 1. || h * fine > .42 - .3 * far * far) discard; }`); };
  }
  /** Show the trees around (x, y), all of them close by and a thinner sample of larger ones further out. */
  update(x, y, D, on, camera, dt = 9) {
    const eye = camera?.position, up = eye ? eye.y : D; if (this.small) { if (up < LOW) this.low = true; else if (up > HIGH && this.low) this.release(); on &&= this.low; }
    this.sparse = D > 350; this.aloft.value = THREE.MathUtils.smoothstep(up, 8, 55);
    this.object.visible = on && D < 5400 && this.near.ready; if (on && D < 5400 && !this.near.ready) { this.near.start(); this.changed = true; } if (!this.object.visible || !this.files) return; const reach = this.small ? Math.min(Math.max(D * 1.4, 700), 1500) : Math.min(Math.max(D * 1.4, 700 + 1100 * THREE.MathUtils.smoothstep(up, 60, 250)), 2600), now = performance.now(), n = Math.ceil(reach / CELL), cx = Math.floor(x / CELL), cy = Math.floor(y / CELL);
    const share = this.share = Math.min(this.most, (this.small ? 700 : 1300) / Math.max(D, 1)); this.size.value = (1 - .85 * THREE.MathUtils.smoothstep(D, 4400, 5400)) / Math.sqrt(Math.max(share, .3)) * (this.small ? 1 : 1 + .1 * this.aloft.value);   // seen from the air the crowns of a wood touch; from there on the photo's own green stands in for them
    if (this.small) { if (this.loaded) this.grown = Math.min(this.grown + dt * 1.5, 1); this.size.value *= Math.max(this.grown * (1 - THREE.MathUtils.smoothstep(up, HIGH * .8, HIGH)), .05); }
    for (let i = cx - n; i <= cx + n; i++) for (let j = cy - n; j <= cy + n; j++) {
      const d = Math.hypot(Math.max(i * CELL - x, 0, x - (i + 1) * CELL), Math.max(j * CELL - y, 0, y - (j + 1) * CELL)), k = i + '_' + j, file = `${Math.floor(i / 6)}_${Math.floor(j / 6)}`; if (d > reach || !this.files.has(file) && !this.plant) continue;
      let c = this.cells.get(k); if (!c) this.cells.set(k, c = this.load(k, i, j, file)); c.used = now;
      for (const p of c.parts) {   // distant ones are thinned out further, and what is left grows a little, not so much that it hides the houses; in woods more stay, and grow until the roof of leaves is closed again. From high up those along streets grow less than uSize says, and are darker for it, so that rows of houses show between them (by eye)
        const off = eye ? Math.hypot(p.x + PART / 2 - eye.x, p.y + PART / 2 + eye.z, eye.y) - PART / 2 : 0, part = Math.min(share, Math.max((this.small ? FULL / 2 : FULL) / Math.max(off, 1), this.small ? .3 : .40 + .24 * p.wood - .10 * p.open)), grown = (Math.max(share, .3) / Math.max(part, .3)) ** (.25 + .25 * p.wood) * Math.max(share, .3) ** (this.small ? 0 : .42 * p.open); p.mesh.visible = true; p.mesh.geometry.instanceCount = Math.ceil(p.n * part); if (Math.abs(p.mesh.scale.y - grown) > .004) p.mesh.scale.y = grown; p.mesh.castShadow = D < (this.small ? 500 : 1600); p.trunks = D < 400 && Math.abs(p.x + PART / 2 - x) < PART / 2 + 110 && Math.abs(p.y + PART / 2 - y) < PART / 2 + 110 ? 12 : 6;
      }
    }
    for (const [k, c] of this.cells) if (c.used < now) { for (const p of c.parts) p.mesh.visible = false; if (this.cells.size > (this.small ? 6 : 25)) this.drop(k, c); }
    if (camera) { this.near.update(camera, dt); this.litter.update(camera); }
  }
  drop(k, c) { this.cells.delete(k); c.dead = true; for (const p of c.parts) { const g = p.mesh.geometry; this.object.remove(p.mesh); g.deleteAttribute('position'); g.deleteAttribute('normal'); g.setIndex(null); g.dispose(); } this.near.stale = true; }
  /** Let go of everything, on a phone that is far above the ground again. */
  release() { this.low = false; this.grown = this.loaded = 0; for (const [k, c] of this.cells) this.drop(k, c); this.packs.clear(); this.near.release(); this.litter.release(); }
  /** `plant(k, i, j)`, if there is one, gives the trees outside the city, which are in no list: see suburb-trees.js. */
  load(k, i, j, file) {
    const c = { used: 0, parts: [], k, i, j }; let p = this.files.has(file) ? this.packs.get(file) : Promise.resolve({}); if (!p) { p = fetch(`${this.base}t/${file}.json`).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }); p.catch(() => this.packs.delete(file)); this.packs.set(file, p); if (this.packs.size > (this.small ? 1 : 4)) this.packs.delete(this.packs.keys().next().value); }
    this.waiting++; p.then(all => Promise.all([all[k] && unzip(all[k]).then(felled), this.plant?.(k, i, j), this.raised?.cell === k ? this.raised.ground() : lofty(k)])).then(([listed, planted, high]) => {
      const b = listed?.n && planted?.n ? joined(listed, planted) : listed?.n ? listed : planted;
      if (c.dead || !b?.n) return; const { n, x, y, kind } = b, i0 = i * CELL, j0 = -j * CELL, side = 4096 / WIDE, count = new Int32Array(WIDE * WIDE), where = new Uint8Array(n);
      let hop = Math.max(1, Math.round(n * .618034)); for (const part = (a, b) => b ? part(b, a % b) : a; part(hop, n) > 1;) hop++;   // jumping about the list this way, any first trees of a part are an even sample of it
      for (let q = 0; q < n; q++) count[where[q] = Math.floor(x[q] / side) + WIDE * Math.floor(y[q] / side)]++;
      const parts = Array.from(count, (n, at) => n && { n: 0, x: i * CELL + at % WIDE * PART, y: j * CELL + Math.floor(at / WIDE) * PART, side: PART, cell: c, wood: 0, open: 1, t: new Float32Array(n * 4) });
      for (let i = 0, q = 0; i < n; i++, q = (q + hop) % n) {
        const p = parts[where[q]], a = p.n++, e = a * 4, own = (q * .618034) % 1, v = kind[q]; p.t[e] = x[q] / 4096 * CELL; p.t[e + 1] = -y[q] / 4096 * CELL; p.t[e + 2] = width(((v & 15) + (q * .7548777) % 1 - .5) / 15) * (v & 128 ? -1 : 1); p.t[e + 3] = ((v & 240) === 224 ? 3 : v >> 4 & 7) + own * .998;   /* a conifer in a pit in the sidewalk is drawn as a slim street tree: a dark fir before a shop window looked wrong */ if (high) p.t[e + 3] += 8 * Math.round(high(i0 + p.t[e], j0 + p.t[e + 1]) * 10);   // on a hill of Little Island, or on a roof: tenths of a metre, in eights
      }
      for (const p of parts) {
        if (!p) continue; for (let e = 2; e < p.t.length; e += 4) p.wood += p.t[e] ** 2; p.wood *= Math.PI * .77 / PART ** 2; p.open = 1 - THREE.MathUtils.smoothstep(p.wood, .35, .6); p.wood = this.small ? 0 : THREE.MathUtils.smoothstep(p.wood, .15, .4);   // how much of the ground is under leaves
        const g = new THREE.InstancedBufferGeometry(); for (const a of ['position', 'normal']) g.setAttribute(a, this.card.attributes[a]); g.setIndex(this.card.index); g.setAttribute('tree', new THREE.InstancedBufferAttribute(p.t, 4)); g.instanceCount = 0; g.setDrawRange(0, 6); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(p.x - i * CELL + PART / 2, 8, j * CELL - p.y - PART / 2), PART * .73);
        const m = p.mesh = new THREE.Mesh(g, this.material); m.customDepthMaterial = this.cast; m.receiveShadow = !this.small; m.position.set(i * CELL, 0, -j * CELL); m.visible = false; let all = 0; m.onBeforeShadow = () => { all = g.instanceCount; if (this.sparse) g.instanceCount = Math.ceil(all * (1 - .6 * p.wood)); g.setDrawRange(0, p.trunks || 6); }; m.onAfterShadow = () => { g.instanceCount = all; g.setDrawRange(0, 6); }; this.object.add(m); c.parts.push(p);   // from far away half the trees of a wood are enough for its shade
      }
      this.changed = this.near.stale = true; this.loaded++;
    }).catch(() => { if (!c.dead) this.cells.delete(k); }).finally(() => { if (!--this.waiting && this.small) this.packs.clear(); });
    return c;
  }
}
