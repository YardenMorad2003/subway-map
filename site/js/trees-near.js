// The trees close to the camera: trunk, limbs, branches and hundreds of small sprays of leaves, one model for each kind of tree, grown in code by tree-shapes.js.
// The pictures of leaves and bark are in site/data/leaves.webp (phones: leaves-small.webp), made by tools/trees/leaves.py; its header says what they hold.
//
// A model is measured in crowns: the crown reaches from -1 to 1 in every direction, and the trunk stands on the ground at y = -2. Each tree stretches it to its own size.
// Everything in a model has a rank. Up to `whole` metres from the camera a tree shows all of it. Further away the high ranks shrink away one by one while the rest grow into their place, so nothing pops, and trees further off cost little.
// Further out, at `far`, the model gives way to the flat card of trees.js, pixel by pixel.
// Autumn: shared.uFall goes from 0, summer, to 1. Each kind has its own colours, and each tree its own time to turn and to lose leaves.
import { behind } from './hidden.js';
import * as THREE from 'three';
import { shared } from './railway.js';
import { goes } from './picture.js';
import { inTurn } from './unpack.js';
import { AROUND, geometry, made } from './maker.js';
import { aside, there } from './ready.js';
import { breath } from './helper.js';
import { BARE, BLOCKS, BLOOM, FENCE, GROWN, HOOPS, IVY, LEAST, LITTER, NEEDLE, PLANTS, ROUGH, SHEETS, SMOOTH } from './tree-shapes.js';

export { IVY, LITTER, NEEDLE };
const table = [   // width, height and middle of the crown (in half crowns), and its green; height and middle together must stay what tools/trees/canopy.py has (HIGH), or measured trees change their height
  [1.18, .85, 1.72, .092, .134, .043], [1.12, 1.3, 1.92, .080, .120, .042], [.80, 1.28, 1.54, .066, .118, .036], [.60, 1.5, 1.85, .090, .134, .042], [1.2, 1.08, 1.68, .082, .137, .040], [.98, 1.22, 1.45, .078, .126, .038], [.7, 1.7, 1.75, .055, .110, .062], [1.02, .88, 1.35, .088, .132, .044]];
export const FALL = ['.50, .33, .040', '.38, .20, .035', '.40, .25, .045', '.21, .105, .035', '.33, .055, .022', '.46, .24, .035', '.60, .41, .030', '.48, .33, .035', '.30, .095, .030', '.45, .26, .040', '.30, .040, .022', '.40, .15, .030', '.05, .10, .06', '.05, .10, .06', '.34, .085, .035', '.44, .21, .04'];   // two colours for each kind, between which its trees and leaves vary
/** 0 for someone in the street, 1 for a camera high above the trees. */
export const ALOFT = 'float aloft() { return smoothstep(8., 55., cameraPosition.y); }';
/** The clumps of leaves of one crown, -1 in the gaps between them to 1 on them, at a place on its card. */
export const CLUMPS = 'float clumps(vec2 q, float own) { q = q * 2.7 + own * vec2(61., 37.); return sin(q.x * 1.9 + 1.7 * sin(q.y * 1.3 + own * 9.)) * sin(q.y * 2.3 + 1.3 * sin(q.x * 1.5)) + .35 * sin(q.x * 4.7 + q.y * 1.1) * sin(q.y * 5.3 - q.x * 1.7); }';
/** Whether the bed of a sidewalk tree at this place of the map is one that somebody tends, with a guard, an edge or flowers. Made up: all of them within 4 km of the line from the Battery to Inwood, fewer and fewer out to 9 km, none beyond, where street trees stand in plain soil or a strip of grass. */
const tended = (x, y, luck) => { const ax = -5600, ay = -3200, bx = 1500, by = 15300, t = min(1, max(0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2))), d = Math.hypot(x - ax - (bx - ax) * t, y - ay - (by - ay) * t); return (luck * 7.13) % 1 < 1 - (d - 4000) / 5000; };
/** What the laser scan says of a crown (tools/trees/crowns.py), as the two bytes behind a tree's kind hold it. How much wider than its kind it is for its height, 1 if nobody measured it. */
export const wider = c => c & 15 ? .5 * 1.1 ** ((c & 15) - 1) : 1;
export const KINDS = {
  uniform: { value: table.map(t => new THREE.Vector3(...t)) },
  shape: `uniform vec3 uKind[8]; const vec3 GREEN[8] = vec3[8](${table.map(t => `vec3(${t.slice(3)})`)});
    float middle(int sort, float big) { return big * uKind[sort].z + 1.2; }
    float swap(vec2 span, float own) { return mix(span.x + 9., span.y - 6., fract(own * 29.)); }   // at what distance the card takes over: every tree has its own, so that few are half gone at a time
    float lamp(float size, float own, float height) { return size < 0. && fract(own * 17.) < .6 ? smoothstep(12., 3.5, height) : 0.; }   // trees in the sidewalk, whose size is stored as less than nothing, may stand by a street light
    ${ALOFT}
    attribute float crown;   // measured, or 0: how wide (4 bits), where the crown starts (4 bits), how far its middle stands off the trunk, east and north (3 bits each, in steps of .8 m); 2 more are for the height, see trees.js
    vec2 leaning() { int c = int(crown + .5); if ((c & 15) == 0) return vec2(0.); ivec2 o = ivec2(c >> 8 & 7, c >> 11 & 7); return vec2(o - o / 4 * 8) * vec2(.8, -.8); }
    /** No two trees of a kind have the same build: how much wider and higher this one's crown is. Made up; the height moves little, because it is measured. */
    vec2 build(float own) { return vec2(mix(.84, 1.17, fract(own * 71.)), mix(.93, 1.08, fract(own * 113.))); }
    /** Half the width of a crown, half its height, and how high its middle is: measured, or else as its kind is built. */
    vec3 crowned(int sort, float big, float own) { vec3 k = uKind[sort] * big; int c = int(crown + .5); if ((c & 15) == 0) { vec2 b = build(own); return vec3(k.x * b.x, k.y * b.y, k.z + 1.2); }
      float top = k.y + k.z + 1.2, foot = top * float(c >> 4 & 15) * .044; return vec3(k.x * .5 * pow(1.1, float((c & 15) - 1)), (top - foot) * .5, (top + foot) * .5); }
    /** From the air a wood is deep and a little dusty, with trees of olive among those of a dark, cool green. */
    const vec3 AIR[8] = vec3[8](vec3(1.20, 1.10, .86), vec3(1.12, 1.03, .96), vec3(.80, .88, .86), vec3(1., 1.10, .80), vec3(.92, 1., .96), vec3(.93, .92, .90), vec3(.86, .80, .66), vec3(1.04, .96, 1.));   // how each kind differs from the others from above, made up after how they are known: honey locusts light and yellowish, planes pale olive, pears and lindens dark, firs dark
    vec3 rare(int sort, float own) { float r = fract(own * 131.); return sort == ${NEEDLE} ? vec3(1.) : r < (sort == 7 ? .05 : .003) ? vec3(1.62, .36, 1.05) : r < .10 ? vec3(1.) : r < .12 ? vec3(1.32, 1.10, .74) : vec3(1.); }   // made up: dark red leaves on one tree in 300, more often among cherries and plums, and one in 50 turning yellow
    vec3 green(int sort, float own) { vec3 c = GREEN[sort] * mix(vec3(.74, .82, .8), vec3(1.14, 1.14, 1.1), own); float up = aloft(), f = fract(own * 47.);
      vec3 tone = f < .32 ? vec3(.60, .72, .80) : f < .50 ? vec3(.80, .84, .60) : f < .76 ? vec3(.63, .81, .84) : f < .97 ? vec3(.70, .92, .68) : vec3(.86, .94, .72);   /* made up: dark and cool, olive, bluish, fresh green, and now and then a yellower one */
      c = mix(c, c * tone * 1.12, .45) * rare(sort, own); return up > 0. ? mix(c, mix(vec3(dot(c, vec3(.3, .59, .11))), c, .64) * mix(vec3(.82), mix(tone, vec3(.78, .86, .74), .35) * 1.02, .8) * AIR[sort], up) : c; }
    const vec3 FALL[16] = vec3[16](${FALL.map(c => `vec3(${c})`)});
    /** How far this tree has turned, and how much of its leaves it has lost, at this point of autumn. */
    vec2 autumn(int sort, float own, float fall) { if (sort == ${NEEDLE} || fall <= 0.) return vec2(0.); float late = fract(own * 5.7 + float(sort) * .23); return vec2(clamp(fall * 2.1 - late * 1.1, 0., 1.), clamp(fall * 1.5 - .55 - late * .75, 0., .75)); }
    /** The colour of the leaf with the number one on a tree that has turned so far. */
    vec3 dress(int sort, float own, float one, float turned) { vec3 c = green(sort, own) * (.84 + .32 * one); if (turned <= 0.) return c; float hue = clamp(fract(own * 3.1) * .8 + (one - .5) * .7 + .1, 0., 1.); return mix(c, mix(FALL[sort * 2], FALL[sort * 2 + 1], hue) * (.8 + .4 * one), smoothstep(one * .75, one * .75 + .25, turned)); }`,
};
// What shows on the bark and leaves, from a picture without colours: how light, the leaf's own number, and whether it is wood.
export const READ = `vec3 readLeaf(vec3 t) { float y = dot(t, vec3(.299, .587, .114)); return vec3(y * y * 4.05, clamp((t.b - y) * 1.41 + .5, 0., 1.), clamp((t.r - y) * 2.377 + .5, 0., 1.)); }`;

/** Dimmer and bluer after dark, and warm where a street light is near. */
export const NIGHT = 'totalEmissiveRadiance += diffuseColor.rgb * vec3(1., .7, .42) * .16 * vLamp * (1. - uDay); diffuseColor.rgb *= mix(vec3(.2, .24, .34) * (1. + .8 * aloft()), vec3(1.), uDay);';
/** One look at the shadow map instead of five: leaves hide the difference, and a dense crown is drawn several times over. */
export const SHADE = '#define LEAFY\n' + THREE.ShaderChunk.shadowmap_pars_fragment.replace(/shadow = \([^;]*vogelDiskSample[^;]*;/, 'shadow = mix( texture( shadowMap, shadowCoord.xyz ), 1., .38 * aloft() );');
/** Sunlight that shines through the leaves towards you. */
export const THROUGH = depth => `float against = max(dot(-geometryViewDir, directLight.direction), 0.); reflectedLight.directDiffuse += directLight.color * diffuseColor.rgb * vec3(.40, .42, .17) * ${depth} * (.45 * max(-dot(normal, directLight.direction), 0.) + .08 + against * against * against * .40) * (1. - .8 * aloft()); reflectedLight.indirectDiffuse *= 1. + .3 * aloft();`;
// The far cards show small pictures of these models: from three heights, in radians, and two sides. A picture holds how light the leaves are, the way they face, and their cover.
export const LOOKS = [.1, .675, 1.25], PICTURE = { side: 1.24, x: 1 / 2.5, y: 1 / 3.4, low: -2.14 };

const { sin, cos, max, min, abs, PI } = Math;
// --- showing the ones in view ---------------------------------------------------------------
const LEVELS = [0, 2, 3.2, 4.9];   // where the lists of trees begin, in times `whole`
const RING = 8, RINGS = 40;   // metres; trees are put in rings around the camera, nearest first, so that what they hide costs little
export class NearTrees {
  constructor(trees, renderer) {
    this.trees = trees; this.renderer = renderer; this.small = trees.small; this.object = new THREE.Group(); this.far = { value: new THREE.Vector2(-2, -1) };   // where the flat cards begin to show, and are all there
    this.reach = this.small ? 100 : 250; this.whole = this.small ? 9 : 20; this.most = this.small ? 45000 : 180000; this.out = 0; this.full = { value: this.whole }; this.tended = this.small ? 24 : 70; this.close = { value: this.tended }; this.sheet = { value: new THREE.ExternalTexture() }; this.wind = { value: 0 }; this.pictures = { value: null };
    this.at = new THREE.Vector3(1e9, 0, 0); this.turn = new THREE.Quaternion(); this.view = new THREE.Matrix4(); this.frustum = new THREE.Frustum(); this.visit = 0; this.empty();
    renderer?.domElement.addEventListener('webglcontextrestored', () => this.release());
  }
  empty() { this.found = new Float32Array(1024 * 7); this.order = null; this.lists = []; this.models = this.pits = this.feet = this.target = null; this.about = {}; }
  /** The pictures: a dozen layers, each with its own smaller copies. Phones get a file of half the size. */
  async load() {
    const { visit } = this, side = this.small ? 256 : 512, own = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }, tiles = [];
    const [shapes] = await Promise.all([Promise.all([...Array(8).keys()].map(k => made('tree', k)).concat(made('bed'))), inTurn(`${this.trees.base}leaves${this.small ? '-small' : ''}.webp`, async file => { const all = await createImageBitmap(file, own); for (const i of [0, 1, 2, 3, 4, 5, 8, 9, 10, 6, 7, 11]) tiles.push(await createImageBitmap(all, i % 4 * side, Math.floor(i / 4) * side, side, side, own)); all.close(); })]);
    if (visit !== this.visit) return tiles.forEach(im => im.close());   // let go of in the meantime
    const gl = this.renderer.getContext(), T = gl.TEXTURE_2D_ARRAY, t = gl.createTexture(), state = this.renderer.state;
    state.bindTexture(T, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.texStorage3D(T, side === 512 ? 10 : 9, gl.RGBA8, side, side, SHEETS); tiles.forEach((im, i) => { gl.texSubImage3D(T, 0, 0, 0, i, side, side, 1, gl.RGBA, gl.UNSIGNED_BYTE, im); im.close(); }); gl.generateMipmap(T);
    gl.texParameteri(T, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(T, gl.TEXTURE_MAG_FILTER, gl.LINEAR); const more = gl.getExtension('EXT_texture_filter_anisotropic'); if (more) gl.texParameterf(T, more.TEXTURE_MAX_ANISOTROPY_EXT, this.small ? 2 : 4); state.unbindTexture(); this.sheet.value.sourceTexture = t; shared.uLeaves.value = this.sheet.value;
    await breath(); if (visit !== this.visit) return; this.build(shapes.slice(0, 8), shapes[8]); await this.draw(visit); if (visit === this.visit) this.ready = this.stale = this.trees.changed = true;
  }
  /** Give the pictures, models and lists back. start() makes them anew. */
  release() {
    this.visit++; this.asked = this.ready = false; const t = this.sheet.value.sourceTexture; if (t) this.renderer.getContext().deleteTexture(t); this.sheet.value.sourceTexture = this.pictures.value = null; this.target?.dispose();
    if (this.pits) for (const l of [...this.lists, this.pits, ...(this.feet ? [this.feet] : [])]) l.mesh.geometry.dispose(); this.object.clear(); this.empty(); this.out = 0;
  }
  build(models, bed) {
    if (!this.material) this.paint(); const mat = this.material, soil = this.soil;
    this.models = models.map(m => ({ ...geometry(m), upTo: keep => m.pieces.reduce((n, [rank, many]) => n + (rank * .9 <= keep ? many : 0), 0) })); this.lists = [];   // upTo: as the shader does it, below
    // One list of trees for each kind and distance: what is further away needs only the first part of the triangles.
    LEVELS.forEach(level => this.models.forEach((m, k) => {
      const n = m.upTo(level ? min(1, 1 / (level - 4 / (this.whole * .6))) : 1), g = new THREE.InstancedBufferGeometry(); Object.assign(g.attributes, m.attributes); g.setIndex(m.index); g.setDrawRange(0, n); g.instanceCount = 0; g.boundingSphere = AROUND; const mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; mesh.receiveShadow = !this.small; mesh.visible = false; this.object.add(mesh); this.lists.push({ mesh, tris: n / 3, n: 0, room: 0 });
    }));
    this.cost = LEVELS.map((_, i) => this.lists.slice(i * 8, i * 8 + 8).reduce((a, l) => a + l.tris / 8, 0));   // triangles to a tree at each level
    const g = new THREE.InstancedBufferGeometry(), p = geometry(bed); Object.assign(g.attributes, p.attributes); g.setIndex(p.index); g.boundingSphere = AROUND; this.pits = { mesh: new THREE.Mesh(g, soil), tris: p.index.count / 3, n: 0, room: 0 }; this.pits.mesh.frustumCulled = false; this.pits.mesh.receiveShadow = true; this.object.add(this.pits.mesh);
    // A dark spot on the ground round the foot of each trunk nearby: the trunk keeps the sky off it, in the sun and all the more in the shade. One quad a tree, drawn in one go. It lies a hand above the ground and so covers the lowest part of the trunk: close to the trunk it fades, or the trunk would wear a dark cuff.
    if (!this.small) { const q = new THREE.InstancedBufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 1, 1, 0, 1, 1, 0, -1, -1, 0, -1], 3)); q.setIndex([0, 1, 2, 0, 2, 3]); q.boundingSphere = AROUND;
      this.feet = { mesh: new THREE.Mesh(q, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1, blending: THREE.CustomBlending, blendEquation: THREE.ReverseSubtractEquation, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendEquationAlpha: THREE.AddEquation, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
        vertexShader: 'attribute vec4 tree; varying vec2 vAt; varying float vFade; void main() { vAt = position.xz; vFade = tree.w; gl_Position = projectionMatrix * modelViewMatrix * vec4(position.x * tree.z + tree.x, .10, position.z * tree.z + tree.y, 1.); }',
        fragmentShader: 'varying vec2 vAt; varying float vFade; void main() { float r = length(vAt), dark = .40 * exp(-r * r * 7.) + .22 * (1. - smoothstep(.0, 1., r)); dark *= smoothstep(.12, .42, r); gl_FragColor = vec4(vec3(.12), vFade * dark); }' })), tris: 2, n: 0, room: 0 }; this.feet.mesh.frustumCulled = false; this.feet.mesh.renderOrder = 3.5; this.object.add(this.feet.mesh); }
  }
  paint() {
    const mat = this.material = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide, alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); const still = { value: new Float32Array(2) }; goes(mat, 200, still);   // in the street their leaves are seen to sway, from the air not
    mat.onBeforeCompile = s => {
      Object.assign(s.uniforms, { uStill: still, uSize: this.trees.size, uKind: KINDS.uniform, uFar: this.far, uFull: this.full, uWind: this.wind, uLeaves: this.sheet, uDay: shared.uDay, uFall: shared.uFall, uSunWay: shared.uSunWay });
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
        attribute vec4 tree, leaf, face; attribute vec3 hub; uniform float uSize, uFull, uWind, uFall; uniform vec2 uFar; varying vec4 vAt; varying vec3 vTint, vTint2, vLit; varying float vFade, vSunny, vLamp, vLost, vPick; uniform vec3 uSunWay; ${KINDS.shape}`).replace('#include <begin_vertex>', `
        int sort = int(tree.w) & 7, sheet = int(leaf.z + .5); float own = fract(tree.w), lift = floor(tree.w / 8.) * .1, big = abs(tree.z) * .88 * uSize, mid, foot, top, a = own * 61.; vec3 round3 = crowned(sort, big, own); mid = round3.z; foot = max(mid - round3.y, .4); top = mid + round3.y; mat2 turn = mat2(cos(a), sin(a), -sin(a), cos(a));
        bool wood = sheet >= ${ROUGH} && sheet <= ${SMOOTH}, spray = !wood; vec3 mirror = vec3(fract(own * 23.) < .5 ? 1. : -1., 1., 1.), eye = cameraPosition - modelMatrix[3].xyz - vec3(0., lift, 0.); float far = distance(eye, vec3(tree.x, mid, tree.y)), keep = clamp(uFull / far, ${LEAST.toFixed(2)}, 1.), rank = face.w;
        float shown = clamp(rank < 0. ? (.1 - rank * .9 - keep) * 10. : (keep - rank * .9) * 10., 0., 1.), grown = spray ? shown * min(inversesqrt(keep), ${GROWN}) : shown, pick = fract(dot(hub, vec3(17.3, 9.1, 23.7)));
        vec2 season = autumn(sort, own, uFall); if (sheet == ${IVY}) { season = vec2(0.); grown = tree.z > 4. && fract(own * 37.) < .10 ? shown : 0.; } else if (sheet < ${ROUGH} && fract(pick * 7.3) < season.y * .75) sheet = ${BARE};
        if (sheet < ${ROUGH} && sort != ${NEEDLE}) { float luck = fract(own * 53.), way = own * 211., reach = length(hub.xz) + .001, toward = dot(hub.xz, vec2(cos(way), sin(way))) / reach;   /* made up: one tree in five has a gap in its crown, where a limb was lost or a neighbour stood, and one in nine a dead branch or two with bare twigs */
          if (luck < .20 && toward > .62 - .2 * fract(own * 7.9) && hub.y > -.5 + fract(own * 3.3) && reach > .3) { if (luck < .11 && fract(pick * 5.1) < .5) sheet = ${BARE}; else grown = 0.; } }
        vec3 at = hub * mirror; at.xz *= wood && hub.y < -1. ? 1. : 1. + .13 * sin(hub.y * 2.6 + own * 90.) * smoothstep(-1., -.4, hub.y); if (spray) at *= 1. - .10 * (max(grown, 1.) - 1.) * step(-.9, hub.y);   // larger sprays move inwards, or the crown would swell; and no two crowns bulge alike
        at.xz = turn * at.xz * round3.x; at.y = at.y < -1. ? (at.y + 2.) * foot : foot + (at.y + 1.) * .5 * (top - foot); at.xz += tree.xy + leaning() * min(at.y / mid, 1.);
        vec3 out3 = position * mirror * (spray ? mix(big, round3.x / uKind[sort].x, .6) : big), look = eye - at; float close = length(look); vec3 f = face.xyz * mirror; f.xz = turn * f.xz; float facing = spray ? abs(dot(f, look)) / close : 1.;
        if (spray) grown *= smoothstep(1.2, 2.6, close) * smoothstep(.17, .5, facing);   // sprays right in front of the camera, or seen from the side, are not drawn
        out3.xz = turn * out3.xz; float bend = at.y / 14.; vec3 transformed = at + out3 * grown;
        transformed.xz += vec2(.8, .55) * bend * bend * (.16 * sin(uWind * .8 + (tree.x + tree.y) * .06) + .06 * sin(uWind * 1.9 + own * 40.));
        if (sheet < ${ROUGH} || sheet == ${BARE}) transformed += vec3(.7, .5, -.6) * (1. - leaf.y) * big * .022 * sin(uWind * (2.2 + pick) + pick * 40. + own * 9.);
        vAt = vec4(leaf.xy, float(sheet), leaf.w); if (sheet >= ${ROUGH} && sheet <= ${SMOOTH}) vAt.xy *= sort == 1 ? vec2(2., 2.) : sort == 2 ? vec2(4., 4.2) : sort == 5 ? vec2(3., 2.3) : sort == 0 ? vec2(3., 3.4) : vec2(3., 3.);   /* the picture of bark once round the trunk made its furrows a hand wide */ vec3 lit = normal * mirror; lit.xz = turn * lit.xz; vLit = mat3(viewMatrix) * lit; vFade = (1. - smoothstep(0., 5., far - swap(uFar, own))) * (spray ? 1. : smoothstep(.8, 2., close)); { vec3 h = (hub * mirror + (spray ? position * mirror * grown * .7 : vec3(0.))) * .9; h.xz = turn * h.xz; float b = dot(h, uSunWay), deep = -b + sqrt(max(b * b + 1. - dot(h, h), 0.)); vSunny = hub.y < -1.1 ? 1. : .12 + .88 * exp(-1.9 * max(deep - .12, 0.)); }   // how much sun is left after its way through the crown
        vLamp = lamp(tree.z, own, transformed.y); vLost = season.y * .8; vPick = pick; transformed.y += lift;
        float hue = mix(.86, 1.14, pick); if (wood) vTint = vTint2 = mix(vec3(1.05), vec3(.80, .77, .72), own) * (sort == 1 ? vec3(.80, .80, .70) : sort == 0 ? vec3(.40, .36, .33) : sort == 2 ? vec3(.52, .49, .46) : sort == 5 ? vec3(.50, .49, .47) : vec3(.54, .50, .46));   /* made up: plane pale and olive, honey locust nearly black, pear grey brown, oak grey */ else if (sheet == ${IVY}) { vTint = vec3(.030, .068, .020) * hue; vTint2 = vec3(.050, .105, .028) * hue; } else { vec3 even = mix(vec3(1.22), vec3(1.03, 1.04, 1.16), 1. - season.x);   /* turned leaves were a third darker near than on the cards (job 258) */ vTint = dress(sort, own, .12, season.x) * hue * even; vTint2 = dress(sort, own, .88, season.x) * hue * even; }   /* measured on the same trees in both forms: the near ones were greyer, the cards greener, so each comes half way (summer leaves only) */`);
      s.fragmentShader = s.fragmentShader.replace('#include <shadowmap_pars_fragment>', SHADE).replace('#include <common>', `#include <common>\nuniform lowp sampler2DArray uLeaves; uniform float uDay; varying vec4 vAt; varying vec3 vTint, vTint2, vLit; varying float vFade, vSunny, vLamp, vLost, vPick; ${ALOFT} ${READ}`).replace('#include <color_fragment>', `
        vec4 t = texture(uLeaves, vAt.xyz, -.6); int sheet = int(vAt.z + .5); bool wood = sheet >= ${ROUGH} && sheet <= ${SMOOTH}; float solid = 1., thin = 1.; vec3 c;
        if (wood) c = t.rgb * t.rgb * vTint;
        else {   // from close by a leaf has a sharp edge; where many share a pixel, they cover as much of it as the picture says
          vec3 l = readLeaf(t.rgb); float grain = log2(max(length(fwidth(vAt.xy)) * float(textureSize(uLeaves, 0).x), 1.)), many = clamp(grain * .36, 0., 1.); solid = mix(clamp((t.a - .45) / max(fwidth(t.a), .12) + .5, 0., 1.), clamp(t.a * 1.25 + (fract(vPick + 52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5) * .30, 0., 1.), many); thin = 1. - l.z;
          c = mix(mix(vTint, vTint2, l.y), vec3(.115, .088, .066), l.z) * l.x; if (vLost > 0. && sheet != ${BARE}) solid *= max(smoothstep(vLost - .06, vLost + .06, l.y), smoothstep(.4, .7, l.z)); }
        solid *= clamp((vFade * 1.25 - fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))))) * 4., 0., 1.); if (solid < .08) discard;
        diffuseColor = vec4(c * vAt.w, solid); ${NIGHT}`)
        .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vLit), nonPerturbedNormal = normal;')
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        if (!wood) { ${THROUGH(this.small ? 'thin * .5' : 'thin')} reflectedLight.indirectDiffuse += diffuseColor.rgb * irradiance * vec3(.20, .20, .06) * thin * max(-dot(geometryViewDir, viewMatrix[1].xyz), 0.); reflectedLight.indirectDiffuse += diffuseColor.rgb * irradiance * vec3(.60, .68, .20) * thin * (1. - vSunny) * uDay * smoothstep(-.2, .35, -dot(geometryViewDir, viewMatrix[1].xyz));   /* made up: seen from below or from the side, leaves deep in a crown glow with the light that came through those above */ } reflectedLight.directDiffuse *= vSunny;`); };
    const soil = this.soil = new THREE.MeshLambertMaterial({ side: THREE.DoubleSide }); soil.onBeforeCompile = s => {
      Object.assign(s.uniforms, { uDay: shared.uDay, uFall: shared.uFall, uClosest: this.close }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 tree, paint; uniform float uClosest, uFall; varying vec4 vPaint; varying vec2 vSoil;').replace('#include <begin_vertex>', `
        float bed = fract(tree.w * 41.7) * 10.; int part = int(paint.a + .5); bool hoops = bed > 3. && bed < 5.5, fence = bed > 5.5 && bed < 8., blocks = bed > 8., green = fract(tree.w * 17.3) < .42;
        vec3 transformed = position; if (part == ${HOOPS} && !hoops || part == ${FENCE} && !fence || part == ${BLOCKS} && !blocks || part >= ${PLANTS} && !green) transformed = vec3(0.); transformed *= clamp((uClosest - distance(cameraPosition, modelMatrix[3].xyz + vec3(tree.x, 0., tree.y))) / 12., 0., 1.); vSoil = transformed.xz; float c = cos(tree.z), d = sin(tree.z); transformed.xz = mat2(c, d, -d, c) * transformed.xz; transformed += vec3(tree.x, 0., tree.y); vPaint = paint;
        if (part == ${BLOOM}) { float h = fract(tree.w * 71.); vPaint.rgb = h < .3 ? vec3(.62, .05, .06) : h < .55 ? vec3(.70, .62, .60) : h < .8 ? vec3(.68, .40, .03) : vec3(.33, .08, .42); }`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uDay; varying vec4 vPaint; varying vec2 vSoil; float speck(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5); }').replace('#include <color_fragment>', `diffuseColor.rgb = vPaint.rgb;
        if (vPaint.a < .5) { float near = clamp(.03 / max(length(fwidth(vSoil)), .001), 0., 1.), edge = max(abs(vSoil.x) - ${1.1 - .05}, abs(vSoil.y) - ${.7 - .05}); diffuseColor.rgb *= mix(1., .45 + 1.1 * speck(floor(vSoil * 34.)), near) * mix(1., .75 + .5 * speck(floor(vSoil * 9.)), .8); if (speck(floor(vSoil * 21.) + 7.) > .93) diffuseColor.rgb *= 1. + 1.6 * near; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.21, .20, .185), smoothstep(-.01, .01, edge)); }
        diffuseColor.rgb *= mix(vec3(.2, .24, .34), vec3(1.), uDay);`); };
  }
  /** Take the small pictures for the far cards. */
  async draw(visit) {
    const { renderer } = this, wide = this.small ? 64 : 128, high = wide * 1.5, target = this.target = new THREE.WebGLArrayRenderTarget(wide, high, 48, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter }), room = this.pictures.value = target.texture;
    // Each is drawn larger first and then shrunk, or single leaves would leave hard dots in it.
    const fold = this.small ? 2 : 4, large = new THREE.WebGLRenderTarget(wide * fold, high * fold, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter }), shrink = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uLarge: { value: large.texture } }, vertexShader: 'varying vec2 vAt; void main() { vAt = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: `uniform sampler2D uLarge; varying vec2 vAt; void main() { gl_FragColor = textureLod(uLarge, vAt, ${Math.log2(fold)}.); }` }), sheet = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), shrink), table = new THREE.Scene(); sheet.frustumCulled = false; table.add(sheet);
    const mat = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uLeaves: this.sheet, uKind: { value: null }, uRight: { value: null }, uUp: { value: null }, uOut: { value: null } }, vertexShader: `attribute vec4 leaf, face; attribute vec3 hub; uniform vec3 uKind, uRight, uUp, uOut; varying vec4 vAt; varying vec3 vLie; varying float vFacing;
        void main() { bool spray = leaf.z < ${ROUGH - .5}; vec3 p = hub + position * (leaf.z > ${IVY - .5} ? 0. : 1.) / uKind.xyx; vAt = leaf; vLie = vec3(dot(normal, uRight), dot(normal, uUp), dot(normal, uOut)); vFacing = spray ? smoothstep(.12, .34, abs(dot(face.xyz, uOut))) : 1.; gl_Position = vec4(dot(p, uRight) * ${2 * PICTURE.x}, (dot(p, uUp) - ${PICTURE.low}) * ${2 * PICTURE.y} - 1., -dot(p, uOut) * .3, 1.); }`,
      fragmentShader: `uniform lowp sampler2DArray uLeaves; varying vec4 vAt; varying vec3 vLie; varying float vFacing; ${READ}
        void main() { vec4 t = texture(uLeaves, vAt.xyz); bool wood = vAt.z > ${ROUGH - .5}; if (!wood && t.a * vFacing * 1.7 < fract(52.9829189 * fract(dot(gl_FragCoord.xy + vAt.w * 90., vec2(.06711056, .00583715))))) discard; vec3 n = normalize(vLie); if (n.z < 0.) n = normalize(vec3(n.xy, .02)); gl_FragColor = vec4(vAt.w * (wood ? dot(t.rgb * t.rgb, vec3(.8)) : readLeaf(t.rgb).x) * .5, n.xy * .5 + .5, 1.); }` });
    const scene = new THREE.Scene(), eye = new THREE.Camera(), u = mat.uniforms, { models } = this, shape = m => { const g = new THREE.BufferGeometry(); Object.assign(g.attributes, m.attributes); g.setIndex(m.index); g.boundingSphere = AROUND; return g; };
    await there(renderer, aside(renderer, eye, scene, [[new THREE.Mesh(shape(models[0]), mat), mat], [sheet, shrink]]));
    for (const [k, m] of models.entries()) {
      await breath(); if (visit !== this.visit) break; const was = renderer.getRenderTarget(), clear = renderer.getClearAlpha(); renderer.setClearAlpha(0);
      const g = shape(m), mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; scene.add(mesh); u.uKind.value = KINDS.uniform.value[k];
      for (let i = 0; i < 6; i++) { const a = i < 3 ? .4 : 2.2, e = LOOKS[i % 3]; u.uOut.value = new THREE.Vector3(cos(e) * sin(a), sin(e), cos(e) * cos(a)); u.uRight.value = new THREE.Vector3(cos(a), 0, -sin(a)); u.uUp.value = new THREE.Vector3().crossVectors(u.uOut.value, u.uRight.value); room.mipmapsAutoUpdate = k === 7 && i === 5; renderer.setRenderTarget(large); renderer.clear(); renderer.render(scene, eye); renderer.setRenderTarget(target, k * 6 + i); renderer.clear(); renderer.render(table, eye); }
      scene.remove(mesh); g.attributes = {}; g.setIndex(null); g.dispose();   // the model's own lists stay
      renderer.setRenderTarget(was); renderer.setClearAlpha(clear);
    }
    mat.dispose(); shrink.dispose(); sheet.geometry.dispose(); large.dispose();
  }
  start() { if (!this.asked) { this.asked = true; const { visit } = this; this.load().catch(e => { console.warn('Leaves did not load', e); setTimeout(() => { if (visit === this.visit) this.asked = false; }, 20000); }); } }
  /** Make room for n trees in a list. three.js remembers how many the first one held, and must forget it. */
  fit(l, n) { if (n > l.room) { l.room = Math.ceil(n * 1.5) + 8; const a = l.data = new THREE.InstancedBufferAttribute(new Float32Array(l.room * 4), 4); a.setUsage(THREE.DynamicDrawUsage); l.mesh.geometry.setAttribute('tree', a); const b = l.crown = new THREE.InstancedBufferAttribute(new Float32Array(l.room), 1); b.setUsage(THREE.DynamicDrawUsage); l.mesh.geometry.setAttribute('crown', b); l.mesh.geometry._maxInstanceCount = undefined; } l.n = 0; }

  /** Pick the trees in view near the camera, again only after it has moved or turned a little. */
  update(camera, dt) {
    this.camera = camera;
    const p = camera.position, low = p.y < 62,   // from higher up the cards look better: a crown shown with few sprays has holes
       e = camera.projectionMatrix.elements, lens = e[0] * 31 + e[5] + this.trees.share, slow = this.trees.most < 1 ? .6 : 1;
    const goal = low ? min(this.reach * slow * (1 - .78 * min(max(p.y - 15, 0) / 30, 1)), this.goal ?? 1e9) : 0, far = this.out += max(-dt * 90, min(dt * 90, goal - this.out)); this.far.value.set(far * .84, max(far, .01)); this.full.value = min(this.whole * slow, far * .25); this.close.value = min(this.tended * slow, far * .5);
    if (!this.stale && lens === this.lens && far === this.last && p.distanceToSquared(this.at) < 9 && this.turn.dot(camera.quaternion) ** 2 > .9998) return;
    this.stale = false; this.lens = lens; this.last = far; this.at.copy(p); this.turn.copy(camera.quaternion); this.pick(far, low);
    // Too many of them: come a little closer next time.
    let sum = 0, r = 0; for (; r < RINGS && sum <= this.most; r++) sum += this.rings[r] * this.cost[this.level((r + .5) * RING)]; const now = this.goal ?? 1e9, fits = this.reach * slow;
    if (sum > this.most) this.goal = min(now, max(r - 1, 6) * RING);
    else if (now < fits && far >= now) { const next = far * Math.sqrt(this.most / max(sum, 1)); if (next > now + 24) this.goal = next < fits ? next - 12 : 1e9; }   // room for more: as much further as the trees so far suggest
  }
  level(d) { const t = d / this.full.value; return t < LEVELS[1] ? 0 : t < LEVELS[2] ? 1 : t < LEVELS[3] ? 2 : 3; }
  pick(far, on) {
    const { trees, frustum, rings = this.rings = new Float32Array(RINGS + 1), lists } = this, p = this.at, X = Math.round(p.x / 64) * 64, Z = Math.round(p.z / 64) * 64, limit = far + 5, full = this.close.value + 4, last = LEVELS.length * 8, hid = behind(this.cover, this.memo ||= new Map(), p.x, -p.z, p.y, 9, 45); let n = 0; rings.fill(0);   // `cover` (hidden.js, set by city.js): what houses hide from the camera. Trees behind them are left out, square by square of 16 m; the far cards throw the shadows, so those stay
    if (on && far > 1) {
      frustum.setFromProjectionMatrix(this.view.multiplyMatrices(this.camera.projectionMatrix, this.camera.matrixWorldInverse)); const [A, B, C, D] = frustum.planes, half = this.half = trees.size.value * .88;
      for (const c of trees.cells.values()) for (const t of c.parts) {
        if (!t.mesh.visible || Math.hypot(max(t.x - p.x, 0, p.x - t.x - t.side), max(t.y + p.z, 0, -p.z - t.y - t.side)) > limit) continue; const mx = t.mesh.position.x, mz = t.mesh.position.z, many = min(Math.ceil(t.n * trees.share), t.n), a = t.t;
        for (let i = 0; i < many; i++) {
          const x = a[i * 4] + mx, z = a[i * 4 + 1] + mz, dx = x - p.x, dz = z - p.z; if (dx > limit || dx < -limit || dz > limit || dz < -limit) continue; const w = a[i * 4 + 3], big = abs(a[i * 4 + 2]) * half, y = big * table[w & 7][2] + 1.2 + (w >> 3) * .1, d = Math.hypot(dx, y - p.y, dz); if (d > limit) continue;
          const room = -(big * 2.6 + 3 + d * .035); if (A.normal.x * x + A.normal.y * y + A.normal.z * z + A.constant < room || B.normal.x * x + B.normal.y * y + B.normal.z * z + B.constant < room || C.normal.x * x + C.normal.y * y + C.normal.z * z + C.constant < room || D.normal.x * x + D.normal.y * y + D.normal.z * z + D.constant < room) continue;
          if (hid && d > 30 && hid(x, -z)) continue;
          if ((n + 1) * 7 > this.found.length) { const more = new Float32Array(this.found.length * 2); more.set(this.found); this.found = more; }
          const o = n++ * 7, f = this.found; f[o + 6] = t.crowns[i]; f[o] = d; f[o + 1] = x - X; f[o + 2] = z - Z; f[o + 3] = a[i * 4 + 2]; f[o + 4] = w; f[o + 5] = a[i * 4 + 2] < 0 && d < full ? 1 : 0; rings[min(d / RING | 0, RINGS - 1)]++; if (f[o + 5]) { t.turn ||= new Float32Array(t.n).fill(9); if (t.turn[i] === 9) t.turn[i] = this.street(t.cell, a[i * 4], -a[i * 4 + 1]); f[o + 5] = 1 + t.turn[i] + PI; }
        }
      }
    }
    // Nearest ring first.
    const f = this.found, order = this.order?.length >= n ? this.order : this.order = new Uint32Array(n * 2 + 64), start = new Uint32Array(RINGS + 1), count = new Uint32Array(last + 1); for (let i = 0; i < n; i++) start[min(f[i * 7] / RING | 0, RINGS - 1) + 1]++; for (let r = 0; r < RINGS; r++) start[r + 1] += start[r];
    for (let i = 0; i < n; i++) { const d = f[i * 7]; order[start[min(d / RING | 0, RINGS - 1)]++] = i; count[this.level(d) * 8 + (f[i * 7 + 4] & 7)]++; if (f[i * 7 + 5]) count[last]++; }
    lists.forEach((l, i) => this.fit(l, count[i])); this.fit(this.pits, count[last]); if (this.feet) this.fit(this.feet, Math.min(n, 400));
    for (let q = 0; q < n; q++) {
      const o = order[q] * 7, l = lists[this.level(f[o]) * 8 + (f[o + 4] & 7)], at = l.n * 4, a = l.data.array; l.crown.array[l.n++] = f[o + 6]; a[at] = f[o + 1]; a[at + 1] = f[o + 2]; a[at + 2] = f[o + 3]; a[at + 3] = f[o + 4];
      if (this.feet && f[o] < 75 && this.feet.n < 400) { const at = this.feet.n++ * 4, a = this.feet.data.array, big = abs(f[o + 3]) * this.half; a[at] = f[o + 1]; a[at + 1] = f[o + 2]; a[at + 2] = min(2.2, .75 + big * .22); a[at + 3] = min(1, (75 - f[o]) / 20); }
      if (f[o + 5]) { const at = this.pits.n++ * 4, a = this.pits.data.array; a[at] = f[o + 1]; a[at + 1] = f[o + 2]; a[at + 2] = f[o + 5] - 1 - PI; a[at + 3] = tended(X + f[o + 1], -(Z + f[o + 2]), f[o + 4] % 1) ? f[o + 4] % 1 : .029; }   /* .029 stands for a plain bed */
    }
    let tris = 0; for (const l of [...lists, this.pits, ...(this.feet ? [this.feet] : [])]) { l.mesh.visible = l.n > 0; l.mesh.position.set(X, 0, Z); l.mesh.geometry.instanceCount = l.n; tris += l.n * l.tris; if (l.n) { l.data.clearUpdateRanges(); l.data.addUpdateRange(0, l.n * 4); l.data.needsUpdate = true; if (l.tris > 2 && l !== this.pits) { l.crown.clearUpdateRanges(); l.crown.addUpdateRange(0, l.n); l.crown.needsUpdate = true; } } } this.about = { trees: n, levels: LEVELS.map((_, i) => lists.slice(i * 8, i * 8 + 8).reduce((a, l) => a + l.n, 0)), pits: this.pits.n, tris, far: Math.round(far) };
  }
  /** Which way the nearest street runs, for the pit of a tree at (x, y) in square c: the open side looks at the curb. */
  street(c, x, y) {
    if (!this.roads) return 0; if (!c.streets) { c.streets = []; for (const [, , ...v] of this.roads[c.k] || []) { let px = 0, py = 0; for (let q = 0; q < v.length; q += 2) { const nx = px + v[q] / 10, ny = py + v[q + 1] / 10; if (q) c.streets.push(px - c.i * 2000, py - c.j * 2000, nx - px, ny - py); px = nx; py = ny; } } }
    let best = 1e9, turn = 0; const s = c.streets; for (let i = 0; i < s.length; i += 4) { const X = x - s[i], Y = y - s[i + 1], u = min(max((X * s[i + 2] + Y * s[i + 3]) / (s[i + 2] ** 2 + s[i + 3] ** 2 + 1e-6), 0), 1), a = X - s[i + 2] * u, b = Y - s[i + 3] * u, d = a * a + b * b; if (d < best) { best = d; const side = s[i + 2] * Y - s[i + 3] * X > 0 ? PI : 0; turn = Math.atan2(-s[i + 3], s[i + 2]) + side; } } return turn;
  }
}
