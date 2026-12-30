// The rivers, the bay and the ponds: waves of every size, the glitter of the sun, and the sky and the skyline mirrored in them.
//
// Waves: one picture of slopes, made at the start from many small waves that fit its edges, laid over the water five times at different sizes, turned and moving at the speed such waves have. The picture also holds the
// squares of the slopes, so its smaller copies still say how rough the water is where waves are too small to see; that decides how wide the glitter spreads and how much the mirror blurs.
// The mirror: now and then the buildings are drawn again, plainly, as seen from below the water, into a small picture that is lower than it is wide, since ripples smear a reflection up and down. Only while enough water is in view.
// The shore: how much land lies around each place, from the land as it is drawn, blurred twice. Near it the water is greener and calmer.
// Depth: depths.png (tools/water/depths.py, measured) says how deep each place is: paler and greener over the flats, darker over the dredged channels, the bottom showing through the last metre. Not on phones.
// Wind streaks: long bands along the wind where the water is a little rougher or smoother (made up). At night the lamps of the nearest shore lie on the water as streaks towards the eye (`lamps`; which lamp stands where is made up).
import * as THREE from 'three';
import { floored, shared } from './railway.js';
import { AIR } from './light.js';
import { wet } from './above.js';
import { OWN, cell } from './icons.js';
import { made } from './maker.js';
import { breath } from './helper.js';
import { aside, blank } from './ready.js';
import { slopes } from './sheets.js';

/** Metres the water lies below the streets. */
export const LEVEL = -1.7;
const TILE = 256;
/** The box of depths.png in map metres: west, south, east, north (tools/water/depths.py). */
const DEPTHS = [-27200, -27200, 22400, 23200];
//             size in metres, turned by, metres a second, steepness
const LAYERS = [[8.3, .35, 1.0, .046], [14.9, -.85, 1.3, .040], [57, .12, 2.7, .036], [93, -.55, 3.4, .026], [430, .05, 6.2, .010]], WIND = [.82, .57];

const WATER = `
  uniform float uDay, uReal, uFlip, uSmear, uHigh, uLamps, uTime; uniform vec3 uHaze, uSkyTop, uSunLight; uniform sampler2D uSlopes, uMirror, uShore, uNoise, uDepth, uPlan; uniform vec4 uLay[5], uShoreBox, uDepthBox; uniform vec2 uMid; uniform mat4 uSeen; varying vec2 vRel; varying vec3 vSpot;
  /** Slopes seen so far, and how much of the roughness is too fine to see. */
  void wave(inout vec2 s, inout vec2 rough, vec4 lay, float size, float steep, float much) {
    vec2 p = vRel / size; p = vec2(p.x * lay.x - p.y * lay.y, p.x * lay.y + p.y * lay.x) + lay.zw; vec4 t = texture2D(uSlopes, p); steep *= much; vec2 a = t.xy * steep, b = max(t.zw - t.xy * t.xy, 0.) * steep * steep;
    s += vec2(a.x * lay.x + a.y * lay.y, a.y * lay.x - a.x * lay.y); rough += mix(b, vec2(.5 * (b.x + b.y)), .5);
  }
  float lot(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  /** Metres of water below a place (depths.png); 11 where nobody looked it up. */
  float fathom(vec2 p) { vec2 q = (vec2(p.x, -p.y) - uDepthBox.xy) * uDepthBox.zw, e = abs(q - .5); return uDepthBox.z > 0. ? mix(texture2D(uDepth, q).r * 31.9, 11., smoothstep(.46, .5, max(e.x, e.y))) : 11.; }
  #ifndef FEW
  /** The lamps of the shore at night, each drawn out over the water towards the eye. Looks beyond this place for the nearest land (uShore), and asks which lamp stands there. rise: how fast the mirrored ray climbs; s: the slope of the waves, which breaks the streaks. */
  vec3 lamps(vec2 p, vec2 away, float rise, vec2 s) {
    if (uShoreBox.w <= 0.) return vec3(0.); float L = 6., before = 0., hit = -1.;
    for (int i = 0; i < 12; i++) { vec2 q = (p + away * L - uShoreBox.xy) * uShoreBox.z; if (max(abs(q.x - .5), abs(q.y - .5)) > .5) break; if (textureLod(uShore, vec2(q.x, 1. - q.y), 0.).r > .5) { hit = L; break; } before = L; L *= 1.62; }
    if (hit < 0.) return vec3(0.); for (int i = 0; i < 4; i++) { float m = .5 * (before + hit); vec2 q = (p + away * m - uShoreBox.xy) * uShoreBox.z; if (textureLod(uShore, vec2(q.x, 1. - q.y), 0.).r > .5) hit = m; else before = m; }
    vec2 x = p + away * hit, side = vec2(-away.y, away.x); float h = hit * rise, bend = dot(s, side) * hit * 1.6, along = dot(x, side) + bend; x = x - side * dot(x, side) + side * along;
    vec2 cell = floor(x / 9.); float r = lot(cell), mid = 1. - abs(fract(along / 9.) - .5) * 2., lamp = step(.80, r) * (.8 + 3.5 * step(.965, r)) * smoothstep(.2, .8, mid);
    vec3 tone = mix(vec3(1., .62, .28), vec3(.88, .94, 1.), step(.62, lot(cell + 7.3)));
    float spark = .35 + 1.5 * smoothstep(-.03, .07, -dot(s, away));   // the sides of waves that face the eye
    return (tone * lamp * (exp(-h / 9.) + .25 * exp(-h / 40.)) * spark + vec3(1., .74, .46) * (.012 + .05 * lot(floor(x / 38.))) * exp(-h / 45.)) * (1. - smoothstep(500., 1200., hit));
  }
  #endif
  vec3 plainSky(vec3 r) { return mix(uHaze, uSkyTop, 1. - exp(-max(r.y, 0.) * 3.1)); }
  vec3 mirror(vec3 v, vec3 r, float rough, float far) {
    vec3 above = plainSky(r); if (uFlip <= 0.) return above;
    vec4 q = uSeen * vec4(r.x, -r.y, r.z, 0.), q0 = uSeen * vec4(v, 0.); if (q.w <= 0. || q0.w <= 0.) return above; vec2 at = q.xy / q.w * .5 + .5, at0 = q0.xy / q0.w * .5 + .5;
    float d = textureLod(uMirror, at0, 1.).a; d = 400. * d / max(1.004 - d, .004); at = mix(at0, at, clamp((d - far) / max(d, 1.), .02, 1.));   // what stands right at the edge of the water is hardly bent
    float wide = rough * uSmear, lod = clamp(log2(max(wide, 1.)), 0., 7.); vec2 up = vec2(0., wide * .55 / float(textureSize(uMirror, 0).y)); vec4 c = .5 * (textureLod(uMirror, at - up, lod) + textureLod(uMirror, at + up, lod));
    vec2 e = abs(at - .5); float out_ = smoothstep(.40, .49, max(e.x, e.y)); if (out_ > 0.) c.rgb = mix(c.rgb, mix(textureLod(uMirror, clamp(at, .1, .9), max(lod, 5.)).rgb, above, .4), out_); return mix(above, c.rgb, uFlip);   // beyond the edge of the picture, its nearest part, much blurred
  }`;
const SHADE = `if (uReal > 0.) {
    vec3 ray = vSpot - cameraPosition; float far = length(ray); vec3 v = ray / far; vec2 q = (vSpot.xz - uShoreBox.xy) * uShoreBox.z, e = abs(q - .5); vec2 land = uShoreBox.w > 0. && max(e.x, e.y) < .5 ? textureLod(uShore, vec2(q.x, 1. - q.y), 0.).rg : vec2(0.); land *= 1. - smoothstep(.42, .5, max(e.x, e.y));
    vec3 c = vec3(.05, .08, .08);
    if (land.r < .985) {   // else well under the land, where nobody sees it
      vec4 n1 = texture2D(uNoise, (vRel + uMid) / 5200.), n2 = texture2D(uNoise, (vRel + uMid) / 1450. + .37); vec2 pw = vRel + uMid, wind = vec2(${WIND[0]}, ${WIND[1]}), across = vec2(-wind.y, wind.x); float lane = smoothstep(.30, .70, texture2D(uNoise, vec2(dot(pw, across) / 520., dot(pw, wind) / 4300.) + .13).g * .55 + texture2D(uNoise, vec2(dot(pw, across) / 130., dot(pw, wind) / 1700.) + .71).r * .45);   // streaks along the wind: rougher and smoother water side by side
      float band = texture2D(uNoise, vec2(dot(pw, across) / 3900., dot(pw, wind) / 21000.) + .52).b * .7 + texture2D(uNoise, vec2(dot(pw, across) / 1300., dot(pw, wind) / 9000.) + .29).g * .3 + (n2.r - .5) * .06, slick = (1. - smoothstep(.004, .022, abs(band - .5))) * smoothstep(.45, .7, n1.g);   /* slicks: long smooth bands where the tide lines lie, a few to a river */
      float depth = fathom(vSpot.xz), thin = exp(-depth / 3.), channel = smoothstep(5., 17., depth);
      float gust = clamp(.5 + (n1.r - .5) * 1.3 + (n2.b - .5) * .9, 0., 1.), much = mix(.62, 1.22, gust) * mix(.84, 1.10, lane) * mix(1., .36, slick) * mix(1., .45, smoothstep(.02, .60, land.g)) * mix(1., .72, uHigh), swell = much * mix(1., .34, uHigh);   // cat's-paws, and the lee of the land
      vec2 s = vec2(0.), rough = vec2(.0009 * much); wave(s, rough, uLay[0], ${LAYERS[0][0]}, ${LAYERS[0][3]}, much); wave(s, rough, uLay[1], ${LAYERS[1][0].toFixed(1)}, ${LAYERS[1][3]}, much); wave(s, rough, uLay[2], ${LAYERS[2][0]}., ${LAYERS[2][3]}, swell);
      #ifndef FEW
        wave(s, rough, uLay[3], ${LAYERS[3][0]}., ${LAYERS[3][3]}, swell); wave(s, rough, uLay[4], ${LAYERS[4][0]}., ${LAYERS[4][3]}, swell);
      #endif
      vec2 back = -normalize(v.xz + 1e-5); float low = max(-v.y, .004), fuzz = sqrt(.5 * (rough.x + rough.y)); vec2 seen = s + back * min(fuzz * fuzz / low, fuzz * 1.1);   // seen at a flat angle, the sides of waves that face the eye hide the others
      vec3 n = normalize(vec3(seen.x, 1., seen.y)); float cosine = max(dot(-v, n), .02); vec3 r = reflect(v, n); r.y = abs(r.y); r = normalize(r + vec3(0., .004, 0.));
      float edge = .02 + .98 * pow(1. - cosine, 5. * exp(-2.7 * fuzz)) / (1. + 22. * pow(fuzz, 1.5));
      float shoal = smoothstep(.01, .46, land.r), mud = smoothstep(.05, .75, land.g); vec3 deep = mix(vec3(.022, .060, .072), vec3(.034, .068, .064), mud); deep = mix(deep, vec3(.056, .084, .066), shoal * .40); deep = mix(deep, vec3(.060, .082, .058), thin * .5) * mix(1.10, .80, channel); deep *= (.90 + .22 * gust) * (.96 + .08 * lane);   // greener over the flats, darker over the channels
      float silt = smoothstep(.36, .66, .55 * n1.b + .45 * n2.g); deep = mix(deep, mix(vec3(.040, .049, .044), vec3(.056, .063, .052), clamp(silt * .55 + mud * .30 + shoal * .55 + thin * .55, 0., 1.)) * (.94 + .12 * gust) * mix(1.12, .78, channel) * (.95 + .10 * lane) * (1. + .16 * slick), uHigh); deep = mix(deep, vec3(.098, .094, .068), .55 * exp(-depth / .9) * uHigh);   // the bottom shows through the last metre   // the harbour's grey-green, with paler clouds of silt
      deep *= 1. + clamp(dot(seen, uSunWay.xz) * -1.2, -.25, .45);   // light through the backs of the waves
      vec3 above = mirror(v, r, fuzz, far); above = mix(above, vec3(dot(above, vec3(.30, .55, .15))) * vec3(.97, 1., .98) * .84, .72 * uHigh * uDay); c = mix(deep * mix(vec3(.10, .13, .19), vec3(1.), uDay), above * mix(1. - .45 * (1. - uFlip), 1., uDay), edge);
      #ifndef FEW
        if (uDay < .98 && uLamps > 0.) c += lamps(vSpot.xz, -back, low / sqrt(max(1. - low * low, .0004)), s) * (1. - uDay) * (.05 + .45 * edge) * 2.2 * (1. - .5 * uFlip);
      #endif
      vec3 h = normalize(uSunWay - v); vec2 z = h.xz / h.y - s, w = rough + .0006; float glint = .5 * exp(-.5 * (z.x * z.x / w.x + z.y * z.y / w.y)) / (6.2832 * sqrt(w.x * w.y)), f = .02 + .98 * pow(1. - max(dot(h, uSunWay), 0.), 5.);
      float G = glint * f / (4. * h.y * h.y * h.y * h.y * max(low, .06)), sun = max(uSunLight.g, 1e-4);
      #ifndef FEW
        float cell = exp2(floor(log2(max(far * .0019, .1)))), odds = clamp(G * sun / 2.4, 0., 1.), ticks = uTime * 1.3; vec2 pc = (vRel + uMid) / cell; float lit = step(fract(lot(floor(pc)) + ticks * (.6 + .8 * lot(floor(pc) + 7.3))), odds) * .65 + step(fract(lot(floor(pc * .5) + 3.1) + ticks * .7), odds) * .35;   /* glitter: single flashes, as many as the smooth figure says, and each one bright */
        G = mix(G, lit * 2.4 / sun, .8 * uLamps * smoothstep(.012, .05, low) * (1. - smoothstep(.75, 1., odds)));
      #endif
      c += min(uSunLight * G, vec3(1.7));
    }
    #ifndef FEW
      if (uLamps > 0. && uShoreBox.w > 0. && uShoreBox.z > .00008 && land.r > .08 && land.r < .985) {   /* foam where the water works against walls and piles; only while the plan of the land is fine enough to know the wall to a few metres */
        vec2 qp = vec2(q.x, 1. - q.y); float wall = textureLod(uPlan, qp, .6).r, at = textureLod(uPlan, qp, 0.).r, fine = smoothstep(.00008, .00016, uShoreBox.z);
        if (wall > .12 && at < .6) { vec2 pf = vRel + uMid, drift = vec2(.011, .007) * uTime; float lace = texture2D(uNoise, pf / 23. + drift).r * .5 + texture2D(uNoise, pf / 6.1 - drift * 1.7).g * .32 + texture2D(uNoise, pf / 1.9 + drift * 2.3).b * .18, patch_ = texture2D(uNoise, pf / 170. + .6).g;
          float close = smoothstep(.16, .5, wall), foam = smoothstep(.66 - .30 * close - .08 * patch_, .74 - .26 * close, lace) * smoothstep(.13, .30, wall) * fine * (.25 + .75 * smoothstep(.3, .62, patch_));
          c = mix(c, (vec3(dot(uSunLight, vec3(.3, .5, .2))) * .15 + uSunLight * .03 + uSkyTop * .13 + vec3(.012)) * mix(.5, 1., uDay) * (.8 + .4 * lace), foam * .7); }
      }
    #endif
    diffuseColor.rgb = mix(diffuseColor.rgb, c, uReal);
  }`;

/** A building in the mirror: its colour, sun and shade, windows as an even tone by day and as lamps by night. The last number says how far away it is. */
const plainWalls = tint => new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { ...shared, uSunLight: { value: new THREE.Color() }, uSkyLight: { value: new THREE.Color() }, uStyle: { value: null }, uLow: { value: LEVEL } }, defines: tint ? { TINT: 1 } : {},
  vertexShader: `varying vec3 vAt, vPaint; varying float vGlass;
    #ifdef TINT
      attribute vec4 tint; ${tint || ''}
    #else
      attribute vec4 wall, look; uniform highp sampler2D uStyle;
    #endif
    void main() { vec4 w = modelMatrix * vec4(position, 1.);
      #ifdef TINT
        vec3 lies = position, n = normal; w = vec4(afloat(lies, n) + modelMatrix[3].xyz, 1.); int made = int(tint.a * 255. / 16.); vPaint = pow(made == 5 ? paint.rgb : tint.rgb, vec3(2.2)); vGlass = made == 7 || made == 8 ? 1. : 0.;
      #else
        float kind = floor(wall.a * 255. / 16. + .5); if (kind == ${OWN}.) { int id = int(look.b * 255. + .5) + 256 * int(floor(look.a * 255. + .5)); vec4 a = texelFetch(uStyle, ${cell(2, 'id')}, 0), b = texelFetch(uStyle, ${cell(4, 'id')}, 0); vPaint = mix(a.rgb, b.rgb, .4); } else vPaint = pow(wall.rgb, vec3(2.2)) * (.72 + .28 * look.g) * .86; vGlass = position.y > 3. ? 1. : 0.;
      #endif
      vAt = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
  fragmentShader: `${AIR} uniform vec3 uSunLight, uSkyLight, uHaze; uniform float uDay, uLow; varying vec3 vAt, vPaint; varying float vGlass;
    float dice(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
    void main() {
      if (vAt.y < uLow) discard; vec3 n = normalize(cross(dFdx(vAt), dFdy(vAt))), ray = vAt - cameraPosition; if (dot(n, ray) > 0.) n = -n;    // the eye is under water, so it sees decks from below, where the sun does not reach
      vec3 c = vPaint * (uSunLight * max(dot(n, uSunWay), 0.) + uSkyLight * (.55 + .40 * n.y));
      if (uDay < 1. && vGlass > .5 && abs(n.y) < .5) { vec2 g = floor(vec2(dot(vAt.xz, vec2(-n.z, n.x)) / 6.8, vAt.y / 3.7)); float on = step(.70, dice(g + floor(n.xz * 7.) * 31.)); c += vec3(1., .76, .45) * on * (1. - uDay) * .85; }
      gl_FragColor = vec4(aired(c, ray), length(ray) / (length(ray) + 400.));
    }` });

export class Water extends THREE.Mesh {
  constructor(city, renderer, small) {
    const rings = [0, 6, 30, 150, 900, 6000, 40000, 150000], P = [], I = [], N = 40; for (const r of rings) for (let k = 0; k < N; k++) P.push(Math.cos(k / N * 2 * Math.PI) * r, 0, Math.sin(k / N * 2 * Math.PI) * r);
    for (let i = 0; i + 1 < rings.length; i++) for (let k = 0; k < N; k++) { const a = i * N + k, b = i * N + (k + 1) % N; I.push(a, b, a + N, b, b + N, a + N); }   // small triangles near the eye, or places on the water would be a little off and ripples would tremble
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I);
    super(g, new THREE.MeshBasicMaterial({ color: '#6f8494', fog: true, side: THREE.DoubleSide })); this.frustumCulled = false; this.renderOrder = -30;
    this.city = city; this.renderer = renderer; this.small = small; this.lands = []; this.sight = new THREE.Frustum(); this.wetness = null; this.beat = 0; this.shoreKey = '';
    const u = this.uniforms = { uDay: shared.uDay, uHaze: shared.uHaze, uSkyTop: shared.uSkyTop, uSunLight: { value: new THREE.Color() }, uSlopes: { value: null }, uMirror: { value: null }, uShore: { value: null }, uPlan: { value: null }, uTime: { value: 0 }, uNoise: city.earth.sky.material.uniforms.uNoise, uLay: { value: LAYERS.map(([, turn]) => new THREE.Vector4(Math.cos(turn), Math.sin(turn), 0, 0)) }, uShoreBox: wet.uShoreBox, uMid: { value: new THREE.Vector2() }, uSeen: { value: new THREE.Matrix4() }, uDepth: { value: null }, uLamps: { value: 1 }, uDepthBox: { value: new THREE.Vector4() }, uFlip: { value: 0 }, uSmear: { value: 1 }, uReal: city.earth.uniforms.uReal, uHigh: { value: 0 } };
    const m = this.material; if (small) m.defines = { ...m.defines, FEW: 1 };
    else new THREE.TextureLoader().load(city.base + 'depths.png', t => { t.colorSpace = THREE.NoColorSpace; t.format = THREE.RedFormat; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.LinearFilter; u.uDepth.value = t; const [w, s, e, n] = DEPTHS; u.uDepthBox.value.set(w, s, 1 / (e - w), 1 / (n - s)); city.changed = true; }, undefined, () => {});   // without it the water is as deep everywhere
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vRel; varying vec3 vSpot;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvSpot = (modelMatrix * vec4(position, 1.)).xyz; vRel = vSpot.xz - modelMatrix[3].xz;');
      s.fragmentShader = '#define FILMED\n' + s.fragmentShader.replace('#include <common>', `#include <common>\n${WATER}`).replace('#include <color_fragment>', SHADE);
    }; floored(m); m.customProgramCacheKey = () => 'water';
    this.walls = plainWalls(''); this.decks = plainWalls('const vec4 paint = vec4(1.); vec3 afloat(vec3 p, vec3 n) { return p; }'); this.stage = new THREE.Scene(); this.stage.matrixWorldAutoUpdate = false; this.eye = new THREE.PerspectiveCamera(); this.eye.matrixAutoUpdate = this.eye.matrixWorldAutoUpdate = false;
    renderer.domElement.addEventListener('webglcontextrestored', () => this.shoreKey = '');
    this.waves = made('waves', TILE).catch(() => slopes(TILE)).then(v => { this.slopes = v; });
  }
  /** Boats show in the mirror too. `afloat`: how they lie, see boats.js. */
  carry(fleet, afloat, wave) { this.fleet = fleet; this.hulls = plainWalls(afloat); this.hulls.uniforms.uWave = wave; }
  /** The pictures, made when the realistic look is first shown. */
  ready() {
    if (this.image) return; const s = this.small, u = this.uniforms, t = u.uSlopes.value = new THREE.DataTexture(this.slopes[0].data, TILE, TILE, THREE.RGBAFormat, THREE.HalfFloatType); t.mipmaps = this.slopes; this.slopes = null; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; t.needsUpdate = true;
    this.image = new THREE.WebGLRenderTarget(s ? 512 : 1024, s ? 160 : 288, { samples: 4, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, colorSpace: THREE.SRGBColorSpace }); u.uMirror.value = this.image.texture;
    const n = this.n = s ? 512 : 1024, target = o => new THREE.WebGLRenderTarget(n, n, { depthBuffer: false, minFilter: THREE.LinearFilter, ...o }); this.plan = target({ generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.half = target(); this.shore = target(); u.uShore.value = this.shore.texture; u.uPlan.value = this.plan.texture; wet.uPlan.value = this.plan.texture;
    this.white = new THREE.MeshBasicMaterial({ color: '#fff', side: THREE.DoubleSide, fog: false, depthTest: false }); this.above = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 1000); this.above.up.set(0, 0, -1);
    this.blur = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { uFrom: { value: null }, uWay: { value: new THREE.Vector2() }, uWide: { value: new THREE.Vector4() } }, vertexShader: 'varying vec2 vUv; void main() { vUv = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }',
      fragmentShader: 'uniform sampler2D uFrom; uniform vec2 uWay; uniform vec4 uWide; varying vec2 vUv; void main() { vec3 a = vec3(0.); for (int i = -6; i <= 6; i++) { float x = float(i) / 2.4, w = exp(-.5 * x * x); a += vec3(textureLod(uFrom, vUv + uWay * x * uWide.x, uWide.z).r, textureLod(uFrom, vUv + uWay * x * uWide.y, uWide.w).g, 1.) * w; } gl_FragColor = vec4(a.rg / a.b, 0., 1.); }' })); this.blur.frustumCulled = false; this.none = new THREE.Camera();
    this.early = aside(this.renderer, this.above, this.stage, [[blank(), this.white], [this.blur, this.blur.material]]);
  }
  /** Land near (x, z), blurred over 30 and 260 metres. */
  shoreline(x, z, D, force) {
    const size = 3000 * 2 ** Math.max(0, Math.ceil(Math.log2(Math.max(D, 200) * 4 / 3000))), box = this.uniforms.uShoreBox.value; if (size > 200000 || !this.lands.length || !force && !this.early()) { box.w = 0; return; }
    const grid = size / 8, cx = Math.round(x / grid) * grid, cz = Math.round(z / grid) * grid, key = [cx, cz, size, this.lands.length].join(); if (key === this.shoreKey) return; this.shoreKey = key;
    const a = this.above, h = size / 2, s = this.stage, b = this.blur.material.uniforms; a.left = a.bottom = -h; a.right = a.top = h; a.position.set(cx, 500, cz); a.lookAt(cx, 0, cz); a.updateProjectionMatrix(); a.updateMatrixWorld();
    this.apart(r => {
      s.children = this.lands; s.overrideMaterial = this.white; r.setRenderTarget(this.plan); r.clear(); for (const m of this.lands) m.userData.tiled.pick(b => b[2] > cx - h && b[0] < cx + h && b[3] > -cz - h && b[1] < h - cz); r.render(s, a);   // all that lies in this square, also what is not in sight; before the picture itself cull() picks anew
      s.children = []; s.overrideMaterial = null;
      const near = Math.max(30, size / this.n * 2.5) / size, wide = Math.max(260, size / this.n * 6) / size, lod = v => Math.max(0, Math.log2(v * this.n / 2.4)); b.uWide.value.set(near, wide, lod(near), lod(wide));
      for (const [from, to, dx, dz] of [[this.plan, this.half, 1, 0], [this.half, this.shore, 0, 1]]) { b.uFrom.value = from.texture; b.uWay.value.set(dx, dz); r.setRenderTarget(to); r.render(this.blur, this.none); }
    }); box.set(cx - h, cz - h, 1 / size, 1);
  }
  /** Draw something beside the picture itself, and leave everything as it was. */
  apart(what) {
    const r = this.renderer, was = r.getRenderTarget(), alpha = r.getClearAlpha(), colour = r.getClearColor(new THREE.Color()), auto = r.autoClear, shade = r.shadowMap.autoUpdate; r.setClearColor(0, 0); r.shadowMap.autoUpdate = false; r.autoClear = false;
    try { what(r); } finally { r.setRenderTarget(was); r.setClearColor(colour, alpha); r.autoClear = auto; r.shadowMap.autoUpdate = shade; }
  }
  /** Where the land lies in squares of 50 m, drawn once from its outline (base.json): extent() asks it, so that a 500 m square with water in a far corner doesn't turn the mirror on behind houses. Computers only, and a few milliseconds' worth at a time. */
  async finer(base) {
    const w = this.wetness; if (!w || this.small || typeof OffscreenCanvas === 'undefined') return; const d = await fetch(base + 'base.json').then(r => r.json()), K = 10, n = w.w * K, m = w.h * K, s = w.size / K, c = new OffscreenCanvas(n, m).getContext('2d', { willReadFrequently: true }); c.fillStyle = '#fff'; let from = performance.now(); const rest = async () => { if (performance.now() - from > 6) { await breath(); from = performance.now(); } };
    for (const p of d.land) { await rest(); c.beginPath(); for (const r of p) { let x = 0, y = 0; for (let i = 0; i < r.length; i += 2) { x += r[i]; y += r[i + 1]; const px = (x / 10 - w.x * w.size) / s, py = (y / 10 - w.y * w.size) / s; if (i) c.lineTo(px, py); else c.moveTo(px, py); } c.closePath(); } c.fill('evenodd'); }
    const dry = new Uint8Array(n * m), high = 50; for (let j = 0; j < m; j += high) { await rest(); const a = c.getImageData(0, j, n, Math.min(high, m - j)).data, at = j * n; for (let i = 3, k = at; i < a.length; i += 4, k++) dry[k] = a[i] > 215 ? 1 : 0; } w.dry = dry; w.k = K;
  }
  /** How many pixels high the nearest water in view is at most, and in `share` how much of the picture water takes up. Water that houses hide doesn't count, as long as hidden.js looks from about the same place: while the camera moves its table is a picture old. */
  extent(camera, D) {
    const w = this.wetness; if (!w) return 1e3; const { x, y, z } = camera.position, d = new THREE.Vector3(), { city } = this; let { cover } = city, houses = cover.on && Math.abs(cover.x - x) + Math.abs(cover.y + z) + Math.abs(cover.h - y) < 40;
    if (!houses && w.dry) { const { ground } = cover; cover = this.veil ||= new cover.constructor(); cover.ground = ground; cover.look(x, -z, y, (i, j) => city.cells.get(i + '_' + j)?.low, city.version); houses = cover.on; }   // the city itself only looks for what houses hide from low down, and not while some of them are shown as glass
    camera.getWorldDirection(d); const l = Math.hypot(d.x, d.z) || 1, dx = d.x / l, dz = d.z / l, half = Math.atan(Math.tan(camera.fov * Math.PI / 360) * camera.aspect) + .1, reach = Math.min(16000, 2500 + y * 12); let near = 1e9;
    const fine = !!w.dry, up = y - LEVEL + (this.hills && !this.hills.idle ? this.hills.zero || 0 : 0), px = innerHeight / (2 * Math.tan(camera.fov * Math.PI / 360)), tv = Math.tan(camera.fov * Math.PI / 360), top = (-d.y - tv * l) / Math.hypot(1, tv, tv * camera.aspect) - .01, lim = Math.min(px * up / 20, top > 0 ? up * Math.sqrt(1 - top * top) / top : 1e9), foot = Math.asin(Math.max(-1, Math.min(1, -d.y))) + camera.fov * Math.PI / 360 + .03, close = foot < 1.5 ? up / Math.tan(Math.max(foot, .01)) : 0; this.share = fine ? 0 : 1;   // lim: water further off than this is under 20 pixels high, or above the picture when one looks down (top: how steeply its upper corners do); close: nearer than this it lies below the picture
    const n = Math.ceil(reach / w.size), cx = Math.floor(x / w.size), cy = Math.floor(-z / w.size);
    for (let i = cx - n; i <= cx + n; i++) for (let j = cy - n; j <= cy + n; j++) {
      const k = (j - w.y) * w.w + i - w.x; if (i < w.x || i >= w.x + w.w || j < w.y || j >= w.y + w.h || !(w.bits[k >> 3] >> (k & 7) & 1)) continue;
      const ax = (i + .5) * w.size - x, az = -(j + .5) * w.size - z, a = Math.hypot(ax, az), wide = w.size * .71; if (a - wide >= (fine ? lim : near)) continue; if (a > wide && Math.abs(Math.atan2(ax * dz - az * dx, ax * dx + az * dz)) > half + Math.asin(wide / a)) continue; if (houses && cover.box(i * w.size, j * w.size, (i + 1) * w.size, (j + 1) * w.size, 0)) continue;
      if (fine) {   // ask square by square of 50 m, further off of 100 m, where in it the water is, and whether houses hide that
        const K = w.k, t = a < 1900 ? 1 : 2, s = w.size / K * t, row = w.w * K, small = s * .71;
        for (let q = 0; q < K; q += t) for (let p = 0; p < K; p += t) { if (w.dry[((j - w.y) * K + q) * row + (i - w.x) * K + p]) continue; const x0 = i * w.size + p * s / t, y0 = j * w.size + q * s / t, bx = x0 + s / 2 - x, bz = -(y0 + s / 2) - z, b = Math.hypot(bx, bz); if (b - small >= lim || b + small < close) continue; if (b > small && Math.abs(Math.atan2(bx * dz - bz * dx, bx * dx + bz * dz)) > half + Math.asin(small / b)) continue; if (cover.box(x0, y0, x0 + s, y0 + s, 0)) continue; this.share += px * px * s * s * up / Math.max(b, s, up) ** 3 / (innerWidth * innerHeight); near = Math.min(near, Math.max(1, b - small)); }
        continue;
      }
      near = Math.max(1, a - wide);
    }
    return px * up / near;
  }
  /** From above only the water at a building's foot shows it, on the side of the camera. Tells of a box of the map, as cull.js has them, whether there is none. */
  inland(camera) {
    const w = this.wetness, { x, y: up, z } = camera.position; if (!w) return null; const S = w.size;
    return (b, at, high) => {
      const x0 = b[at], y0 = b[at + 1], x1 = b[at + 2], y1 = b[at + 3], dx = x - (x0 + x1) / 2, dy = -z - (y0 + y1) / 2, d = Math.hypot(dx, dy) || 1, steep = Math.atan2(up, d + Math.hypot(x1 - x0, y1 - y0) / 2) - .08; if (steep < .1) return false;   // .08: the waves bend it a little
      const far = b[at + 4] * high / Math.tan(steep), u = dx / d * far, v = dy / d * far, wide = 60 + far * .15; if (far > 4000) return false;
      for (let i = Math.floor((x0 + Math.min(u, 0) - wide) / S), i1 = (x1 + Math.max(u, 0) + wide) / S; i <= i1; i++) for (let j = Math.floor((y0 + Math.min(v, 0) - wide) / S), j1 = (y1 + Math.max(v, 0) + wide) / S; j <= j1; j++) { const k = (j - w.y) * w.w + i - w.x; if (i >= w.x && i < w.x + w.w && j >= w.y && j < w.y + w.h && w.bits[k >> 3] >> (k & 7) & 1) return false; }
      return true;
    };
  }
  /** Before each picture. `sun`, `sky`: colour and strength of the light; `busy`: a shadow map is drawn with this picture. */
  update(camera, target, D, time, sun, sky, force, busy) {
    const scale = Math.max(1, D / 22000), u = this.uniforms; this.position.set(target.x, LEVEL * Math.min(1, u.uReal.value * 2), target.z); this.scale.set(scale, 1, scale); if (!(u.uReal.value > 0) || !this.image && !this.slopes) return; this.ready(); this.shoreline(target.x, target.z, D, force);
    u.uTime.value = time % 4096; u.uMid.value.set(target.x, target.z); LAYERS.forEach(([size, turn, speed], k) => { const c = Math.cos(turn), s = Math.sin(turn), x = target.x / size, z = target.z / size, v = u.uLay.value[k], way = speed * time / size, f = a => a - Math.floor(a); v.z = f(x * c - z * s - way * (WIND[0] * c - WIND[1] * s)); v.w = f(x * s + z * c - way * (WIND[0] * s + WIND[1] * c)); });
    u.uSunLight.value.copy(sun).multiplyScalar(shared.uDay.value); u.uSmear.value = this.image.height / (camera.fov * Math.PI / 180) * 1.5;
    u.uLamps.value = this.city.share < 1 ? 0 : 1; /* a slow device gives up the lamps on the water, see pace.js */ u.uHigh.value = THREE.MathUtils.smoothstep(camera.position.y, 40, 190);   // from the air: calm, grey-green, and hardly a mirror
    const pitch = Math.asin(THREE.MathUtils.clamp(-camera.getWorldDirection(new THREE.Vector3()).y, -1, 1)) - camera.fov * Math.PI / 360, strong = (1 - THREE.MathUtils.smoothstep(camera.position.y, 180, 300)) * (1 - THREE.MathUtils.smoothstep(pitch, .5, .7));
    if (strong <= 0) { u.uFlip.value = 0; return; } if (force || !(this.beat % 10)) this.much = this.extent(camera, D); const want = this.much > 20 && this.share > (this.fade && !force ? .004 : .006) ? 1 : 0;   /* nor do glimpses between houses that take up less than half a percent of the picture */   /* a strip of water under 20 pixels high shows no mirror worth 400,000 triangles (it was 10) */ this.beat++; this.fade = force ? want : Math.max(0, Math.min(1, (this.fade ?? want) + (want ? .06 : -.06)));   /* comes and goes over a third of a second, never at once */ if (!this.fade) { u.uFlip.value = 0; return; }
    this.old = (this.old || 0) + 1; if (force || !u.uFlip.value || this.old >= (this.small ? 4 : 3) && (!busy || this.old > 5)) { if (!force && !([this.city.near, this.city.icons].some(g => g.visible && this.can(g, this.walls)) && this.can(this.city.earth.sky))) { u.uFlip.value = 0; return; } this.old = 0; this.reflect(camera, sun, sky, D, force); } u.uFlip.value = strong * this.fade;   // not in the same picture as a shadow map, which costs as much
  }
  /** Is the program there that draws these things into the mirror? The first time it is ordered. */
  can(o, material = o.material) {
    const m = o.isMesh ? o : o.children.find(c => c.isMesh); return !!m && (material.order ||= aside(this.renderer, this.eye, this.stage, [[m, material]]))();
  }
  reflect(camera, sun, sky, D, force) {
    const e = this.eye, c = this.city, s = this.stage, w = this.walls.uniforms, flip = new THREE.Matrix4().set(1, 0, 0, 0, 0, -1, 0, 2 * LEVEL, 0, 0, 1, 0, 0, 0, 0, 1);
    e.projectionMatrix.copy(camera.projectionMatrix); e.projectionMatrix.elements[0] /= -1.25; e.projectionMatrix.elements[5] /= 1.25; e.projectionMatrixInverse.copy(e.projectionMatrix).invert(); e.matrixWorld.multiplyMatrices(flip, camera.matrixWorld); e.matrixWorldInverse.multiplyMatrices(camera.matrixWorldInverse, flip); e.near = camera.near; e.far = camera.far;
    // Turned left to right as well, so that the front sides of things stay in front.
    this.uniforms.uSeen.value.multiplyMatrices(e.projectionMatrix, new THREE.Matrix4().extractRotation(camera.matrixWorld).invert());
    for (const m of [this.walls, this.hulls, this.decks]) if (m) { m.uniforms.uSunLight.value.copy(sun).multiplyScalar(1 / Math.PI); m.uniforms.uSkyLight.value.copy(sky).multiplyScalar(1 / Math.PI); } w.uStyle.value = c.styles.uStyle.value;
    c.seen(this.sight.setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(e.projectionMatrix, e.matrixWorldInverse)), D, this.inland(camera));
    c.object.updateMatrixWorld(); const hilly = this.hills?.aim(e); this.apart(r => {   // with hills (hills.js), houses and bridges stand in the mirror as high as they show
      const sky_ = c.earth.sky; r.setRenderTarget(this.image); r.clear(); const f = sky_.material.uniforms.uFrame.value, blue = f[2]; f[2] = 0; r.render(sky_, e); f[2] = blue;   // the bluer sky of the view from the air would make the river blue
      s.overrideMaterial = this.walls; s.children = [c.near, c.mid, c.icons].filter(o => o.visible); r.render(s, e); s.overrideMaterial = this.decks; s.children = c.bridges.mirrored(camera.position.y); if (s.children.length && (force || this.can(s.children[0], this.decks))) r.render(s, e);
      if (this.hulls && this.fleet.visible) { s.overrideMaterial = this.hulls; s.children = this.fleet.children.filter(o => o.visible && o.place); if (s.children.length && (force || this.can(s.children[0], this.hulls))) r.render(s, e); } s.children = []; s.overrideMaterial = null;
    }); if (hilly) this.hills.done();
  }
}
