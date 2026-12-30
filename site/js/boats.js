// Boats on the water: ferries, ships, tugs with their barges, sailing boats, and what lies in the marinas; their wakes, and the landings of the ferries.
//
// NYC Ferry's boats keep to its published timetable (site/data/water.json, made by tools/water). The other ferries sail their real lines at about their usual pace. Ships, tugs, sailing boats and moored boats are made up.
// Where a boat is follows from the time alone, so nothing has to be remembered, and its wake is drawn through the places where it was in the last minute.
import * as THREE from 'three';
import { floored, shared } from './railway.js';
import { AIR } from './light.js';
import { goes } from './picture.js';
import { boat, dock, landing, MADE, posts, SIZE } from './boat-shapes.js';
import { LEVEL } from './water.js';

import { bytes } from './bytes.js';
const TAU = 2 * Math.PI, HAZE = 'uniform vec3 uHaze; uniform float uHazeNear, uHazeFar, uDay;', unpack = (s, Kind) => { return new Kind(bytes(s).buffer); };
const TUGS = ['#a8332a', '#1d5a43', '#c98a1c', '#274f86', '#7a2f2a', '#3a3f44'], TOURS = ['#b9283a', '#1f6b46', '#24508f'], CANVAS = ['#24487a', '#1f6a5a', '#7a2630', '#c9c2b0', '#2d3338', '#3f6ea8'];

/** Ships that lie at one quay for good: a cruise ship at the passenger piers on the Hudson at 48th Street (made up: no ship lies there every day). x, y of its middle, direction, kind. */
/** How much of the pleasure fleet is on the water, by the month in New York: sailing boats are hauled out for the winter (our rule; `?at=` counts). */
const WARM = [.04, .04, .1, .35, .75, 1, 1, 1, 1, .6, .2, .06];
const season = () => { try { const at = +new URLSearchParams(location.search).get('at') || Date.now() / 1000; return WARM[+new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', month: 'numeric' }).format(new Date(at * 1000)) - 1]; } catch { return 1; } };
/** Where containers are handled (Red Hook, Sunset Park, Bayonne, Port Newark and Elizabeth, Howland Hook): x, y, metres around. A barge of containers tied up anywhere else carries a heap instead (our rule). */
const BOXES = [[-5070, -5000, 1300], [-5240, -7770, 1300], [-10140, -7220, 2200], [-16900, -5550, 4800], [-19430, -9990, 2200]];
const BERTHED = [[-4208, 4109, 5.753, 'cruise'], [-744, 1699, 2.89, 'gantry'], [-715, 1764, 2.89, 'gantry'], [-5121, 1743.5, 3.06, 'range'], [-5107.3, 5233, -.586, 'way'], [-5115.7, 5124.7, -2.615, 'way']];
/** Floating landings nobody mapped, by eye: the two beside the ferry terminal at Port Imperial in Weehawken, where the terminal stood alone in the water. x, y, and the way to the shore. */
const LANDINGS = [[-5112, 5226, -.55, -.83], [-5120, 5132, -.5, .86]];   /* and the two gantries of Gantry Plaza, which are no ships but stand at the water's edge (their places by eye from the shore's outline) */

/** Where each corner of a boat goes. `place`: x, z, direction, size; `paint`: its own colour, and how much it rolls. Used for the picture and for the mirror. */
export const AFLOAT = `attribute vec4 place, paint; uniform float uWave;
  vec3 afloat(inout vec3 p, inout vec3 n) {
    float c = cos(place.z), s = sin(place.z), seed = fract(place.w * 7.31 + paint.r * 3.7 + paint.g * 5.1) * 40., roll = paint.a * .16 * sin(uWave * (.6 + paint.a) + seed), tilt = paint.a * .07 * sin(uWave * (.45 + .8 * paint.a) + seed * 1.7); p *= place.w;
    if (paint.a > .98) roll += .20; p.yz = vec2(p.y * cos(roll) - p.z * sin(roll), p.z * cos(roll) + p.y * sin(roll)); n.yz = vec2(n.y * cos(roll) - n.z * sin(roll), n.z * cos(roll) + n.y * sin(roll)); p.y += p.x * tilt + paint.a * .10 * sin(uWave * .8 + seed);
    n = vec3(n.x * c + n.z * s, n.y, n.z * c - n.x * s); return vec3(p.x * c + p.z * s + place.x, p.y, p.z * c - p.x * s + place.y); }`;
const NOISE = 'float dice(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); } float cloudy(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(dice(i), dice(i + vec2(1., 0.)), f.x), mix(dice(i + vec2(0., 1.)), dice(i + 1.), f.x), f.y); }';

function painted(uniforms) {
  const m = goes(new THREE.MeshLambertMaterial({ side: THREE.DoubleSide, alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor })); m.customProgramCacheKey = () => 'boat';
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec4 tint; attribute vec2 own; varying vec4 vTint, vPaint; varying vec2 vOwn; varying vec3 vWhere, vShape; ${AFLOAT}`).replace('#include <beginnormal_vertex>', 'vec3 lies = position, objectNormal = normal; vec3 set = afloat(lies, objectNormal);').replace('#include <begin_vertex>', 'vec3 transformed = set; vTint = tint; vPaint = paint; vOwn = own; vShape = position; vWhere = set + modelMatrix[3].xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uDay; uniform vec3 uHaze; uniform sampler2D uPlan; uniform vec4 uShoreBox; varying vec4 vTint, vPaint; varying vec2 vOwn; varying vec3 vWhere, vShape; vec3 reflected(vec3 r, float rough); ${NOISE}
      float among(float x, float a, float b, float w) { return clamp((x - a) / w + .5, 0., 1.) * clamp((b - x) / w + .5, 0., 1.); }`)
      .replace('#include <color_fragment>', `if (vWhere.y < ${LEVEL} - .02) discard;   // under water
        if (vWhere.y < 0. && cameraPosition.y > .1 && uShoreBox.w > 0.) { vec2 q = (mix(cameraPosition.xz, vWhere.xz, cameraPosition.y / (cameraPosition.y - vWhere.y)) - uShoreBox.xy) * uShoreBox.z; if (textureLod(uPlan, vec2(q.x, 1. - q.y), 0.).r > .5) discard; }   // behind the edge of a quay
        int made = int(vTint.a * 255. / 16.); vec3 base = pow(made == ${MADE.OWN} ? vPaint.rgb : vTint.rgb, vec3(2.2)), glow = vec3(0.); float night = 1. - uDay, glass = 0., solid = 1., gloss = .10; vec2 w = max(fwidth(vOwn), .002); float fine = max(w.x, w.y), seed = dot(vPaint.rgb, vec3(17., 31., 7.));
        if (made == ${MADE.PANES}) { float a = 1.5, up = mod(vOwn.y, 3.); glass = among(fract(vOwn.x / a) * a, .10, 1.40, w.x) * among(up, .95, 2.05, w.y); glass = mix(glass, .87 * among(up, .95, 2.05, w.y), smoothstep(.4, 1.2, w.x)); }
        else if (made == ${MADE.TALL}) { float a = 2.3; glass = among(fract(vOwn.x / a) * a, .22, 2.08, w.x) * among(vOwn.y, .9, 2.5, w.y); glass = mix(glass, .81 * among(vOwn.y, .9, 2.5, w.y), smoothstep(.6, 1.8, w.x)); }
        else if (made == ${MADE.PORTS}) { float a = 4.2; glass = among(fract(vOwn.x / a) * a, 1.2, 2.7, w.x) * among(vOwn.y, 1.7, 2.8, w.y); glass = mix(glass, .36 * among(vOwn.y, 1.7, 2.8, w.y), smoothstep(1., 3., w.x)); }
        else if (made == ${MADE.GLASS}) glass = 1.;
        else if (made == ${MADE.WHITE}) glow = vec3(1., .96, .86) * (.4 + 3. * night); else if (made == ${MADE.RED}) glow = vec3(1., .06, .03) * (.15 + 2.5 * night); else if (made == ${MADE.GREEN}) glow = vec3(.05, 1., .35) * (.15 + 2. * night);
        else if (made == ${MADE.RAIL}) { float bars = max(max(among(vOwn.y, .96, 1.06, w.y), among(vOwn.y, .60, .64, w.y)), max(among(vOwn.y, .28, .32, w.y), among(fract(vOwn.x / 1.3) * 1.3, 0., .06, w.x))); solid = mix(bars, .22, smoothstep(.05, .22, fine)); }
        else if (made == ${MADE.BOXES}) { vec2 cell = vec2(12.2, 2.6), g = vOwn / cell; bool end = abs(vNormal.y) < 2. && fract(vOwn.x) > 2.; vec2 i = floor(g + .001), f = fract(g) * cell; float r = dice(i + floor(vShape.xz / 13.) * 3.1 + 9.); base = r < .22 ? vec3(.30, .06, .04) : r < .40 ? vec3(.04, .10, .22) : r < .55 ? vec3(.10, .22, .12) : r < .70 ? vec3(.42, .20, .05) : r < .85 ? vec3(.38, .39, .38) : vec3(.12, .13, .15); float edge = 1. - among(f.x, .07, 12.13, w.x) * among(f.y, .06, 2.54, w.y); base *= mix(.86 + .14 * sin(f.x * 22.), .86, smoothstep(.05, .2, w.x)); base *= 1. - .65 * edge; }
        else if (made == ${MADE.NET}) { vec2 g = abs(fract(vOwn / 1.1) - .5) * 1.1; float mesh = max(1. - smoothstep(.012, .012 + w.x, g.x), 1. - smoothstep(.012, .012 + w.y, g.y)); solid = mix(mesh * .8, .2, smoothstep(.04, .3, fine)); gloss = 0.; }   /* a net one sees through: threads from close by, a veil from afar */
        else if (made == ${MADE.DECK}) base *= .82 + .36 * cloudy(vOwn * 1.3 + seed) * (1. - smoothstep(.3, 1.5, fine));
        else if (made == ${MADE.SAIL}) { base *= 1. - .10 * among(fract(vOwn.y / 1.6) * 1.6, 0., .05, w.y); gloss = 0.; }
        else if (made == ${MADE.HULL}) { base = mix(base, base * vec3(.62, .56, .46), .5 * smoothstep(.55, .85, cloudy(vec2(vOwn.x * .9 + seed, vOwn.y * .22))) * (1. - smoothstep(.4, 2., fine))); base = mix(vec3(.050, .022, .018), base, smoothstep(-w.y, w.y, vOwn.y - .28)); base = mix(vec3(.018, .024, .016), base, smoothstep(0., .5, vOwn.y + .25)); gloss = .16; }
        if (glass > 0.) { base = mix(base, vec3(.018, .024, .028), glass); float lit = step(.18, dice(vec2(floor(vOwn.x / 4.6), floor(vShape.y / 2.6)) + seed)); glow += vec3(1., .82, .55) * glass * night * lit * .85; }
        gloss = mix(gloss, 1., glass); diffuseColor.rgb = base * mix(vec3(.075, .09, .125), vec3(1.), uDay); diffuseColor.a = solid;`)
      .replace('#include <opaque_fragment>', `if (gloss > 0.) { vec3 v = normalize(vWhere - cameraPosition), n = normalize(normal * mat3(viewMatrix)), r = reflect(v, n); float edge = .04 + .96 * pow(1. - max(dot(-v, n), 0.), 5.); outgoingLight = mix(outgoingLight, reflected(r, .15 * (1. - glass)), gloss * edge * (1. - .6 * night) + glass * .22 * uDay); }
        #ifdef DOUBLE_SIDED
          if (made == ${MADE.SAIL}) outgoingLight += diffuseColor.rgb * .22 * uDay;   // light through the cloth
        #endif
        outgoingLight += glow;\n#include <opaque_fragment>`);
  }; return m;
}

/** Foam behind a boat: churned water in the middle, and the two arms that spread from its bow. along: metres behind the bow, -1 to 1 across, half the width of the boat, strength. */
const wakes = uniforms => floored(new THREE.ShaderMaterial({ transparent: true, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms,
  vertexShader: 'attribute vec4 about; attribute vec2 more; varying vec4 vAbout; varying vec2 vMore; varying vec3 vAt; void main() { vAbout = about; vMore = more; vAt = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vAt, 1.); }',
  fragmentShader: `${AIR} ${HAZE} ${NOISE} uniform sampler2D uPlan; uniform vec4 uShoreBox; varying vec4 vAbout; varying vec2 vMore; varying vec3 vAt;
    void main() {
      if (uShoreBox.w > 0. && cameraPosition.y > .1) { vec2 l = (mix(cameraPosition.xz, vAt.xz, cameraPosition.y / (cameraPosition.y - vAt.y)) - uShoreBox.xy) * uShoreBox.z; if (max(abs(l.x - .5), abs(l.y - .5)) < .5 && textureLod(uPlan, vec2(l.x, 1. - l.y), 0.).r > .5) discard; }   /* no wake over a landing or behind the edge of a quay */
      float back = vAbout.x, beam = vAbout.z, wide = vMore.y, x = vAbout.y * wide, far = length(vAt - cameraPosition), w = max(fwidth(x), .01), behind = back - vMore.x * 2., soft = smoothstep(.25, 1.6, w); vec2 p = vAt.xz;
      float fine = cloudy(p * 2.9 + 7.), rough = mix(cloudy(p * .9) * .45 + fine * .35 + cloudy(p * .23) * .3, .52, soft), middle = beam * (.75 + .012 * max(behind, 0.)), age = max(behind, 0.) / (55. + beam * 22.), churn = (1. - smoothstep(middle * .45, middle * 1.05, abs(x) + (rough - .5) * beam * 1.1)) * smoothstep(-2., 4., behind) * exp(-age);
      float arm = beam * .9 + back * .165, off = (arm - abs(x)) / (.5 + beam * .10 + back * .02), crest = exp(-off * off * (off > 0. ? .22 : 1.6)) * exp(-back / (95. + beam * 20.)), comb = mix(pow(.5 + .5 * sin((back * .62 - abs(x) * 1.25) * 6.2832 / (3. + beam * .8) + rough * 2.4), 2.5), .3, smoothstep(1., 4., w));
      float lace = smoothstep(.12 + .45 * age, .50 + .45 * age, mix(rough, fine, .35 * (1. - soft))), foam = clamp(churn * (.25 + .85 * lace) * 1.2 + crest * mix(1., comb, smoothstep(3., 26., back)) * smoothstep(.2, .72, rough + crest * .25) * .9, 0., 1.), slick = .30 * (1. - smoothstep(middle, middle * 1.25, abs(x))) * smoothstep(0., 20., behind) * exp(-max(behind, 0.) / 640.);
      float a = vAbout.w * max(foam * .9, slick); a *= 1. - smoothstep(.86, 1., abs(vAbout.y)); if (a < .004) discard; vec3 c = mix(vec3(.17, .25, .26), vec3(.74, .79, .80), foam / max(foam + slick, .001)) * mix(vec3(.04, .05, .07), vec3(1.), uDay);
      gl_FragColor = vec4(mix(aired(film(c), vAt - cameraPosition), uHaze, smoothstep(uHazeNear, uHazeFar, far)), a);
      #include <colorspace_fragment>
    }` }));

/** A line over the water, by metres from its start. */
class Way {
  constructor(v) { const n = v.length / 2, X = this.X = new Float64Array(n), Y = this.Y = new Float64Array(n), S = this.S = new Float64Array(n); let x = 0, y = 0; for (let i = 0; i < n; i++) { x += v[i * 2]; y += v[i * 2 + 1]; X[i] = x / 10; Y[i] = y / 10; if (i) S[i] = S[i - 1] + Math.hypot(X[i] - X[i - 1], Y[i] - Y[i - 1]); } this.long = S[n - 1]; }
  at(s, o) { const { X, Y, S } = this; s = Math.max(0, Math.min(this.long, s)); let a = 0, b = S.length - 1; while (b - a > 1) { const m = a + b >> 1; S[m] <= s ? a = m : b = m; } const k = (s - S[a]) / Math.max(S[b] - S[a], .001); o[0] = X[a] + (X[b] - X[a]) * k; o[1] = Y[a] + (Y[b] - Y[a]) * k; return o; }
  /** Place and direction, with the corners rounded off: from two places a little before and after. */
  go(s, turn, o) { const g = Math.min(turn, 4 + Math.min(s, this.long - s)), p = this.at(s - g, A), q = this.at(s + g, B); let dx = q[0] - p[0], dy = q[1] - p[1]; const l = Math.hypot(dx, dy) || 1; this.at(s, C); o.x = (p[0] + q[0]) / 4 + C[0] / 2; o.y = (p[1] + q[1]) / 4 + C[1] / 2; o.a = Math.atan2(dy / l, dx / l); return o; }
}
const A = [0, 0], B = [0, 0], C = [0, 0];
/** 0 to 1 with a slow start and end, each taking the share r. */
const ease = (u, r) => { const v = 1 / (1 - r); return u < r ? v * u * u / (2 * r) : u > 1 - r ? 1 - v * (1 - u) * (1 - u) / (2 * r) : v * (u - r / 2); };
const near = (a, b) => { const d = (b - a) % TAU; return d > Math.PI ? d - TAU : d < -Math.PI ? d + TAU : d; }, mod = (a, b) => (a % b + b) % b;

export class Boats {
  constructor(city, small) {
    this.city = city; this.small = small; this.object = new THREE.Group(); this.object.visible = false; this.moving = new THREE.Group(); this.moving.position.y = this.object.position.y = 0; this.list = []; this.kinds = new Map(); this.most = 1; this.o = {};
    const w = city.water.uniforms; this.uniforms = { uDay: shared.uDay, uHaze: shared.uHaze, uWave: { value: 0 }, uShoreBox: w.uShoreBox, uPlan: { value: null } }; this.material = painted(this.uniforms); this.foam = wakes({ ...shared, uShoreBox: w.uShoreBox, uPlan: this.uniforms.uPlan });
  }
  async start(base) {
    const d = await fetch(base + 'water.json').then(r => { if (!r.ok) throw new Error('water.json'); return r.json(); }), b = unpack(d.wet.bits, Uint8Array); this.city.water.wetness = { ...d.wet, bits: b }; setTimeout(() => this.city.water.finer(base).catch(e => console.warn('No fine map of the water', e)), 9000); const ways = d.lines.map(v => new Way(v)), quays = [...d.landings, ...LANDINGS];
    this.piers = d.berths.map(v => { const l = []; for (let i = 0; i < v.length; i += 3) l.push({ x: v[i], y: v[i + 1], a: v[i + 2], by: null, seen: 0 }); return l; });
    d.ferry.forEach((all, day) => { for (const [colour, ...v] of all) { const trips = []; for (let i = 0; i < v.length; i += 2) { const [k, ...all] = d.patterns[v[i + 1]], n = all.length / 4, stops = all.slice(0, n * 3); trips.push({ from: v[i], way: ways[k], stops, to: v[i] + stops[n * 3 - 1], berths: all.slice(n * 3) }); } this.list.push({ kind: 'nyc', at: this.timed(trips, day), roll: .25 }); } });
    for (const [k, kind, minutes, every, first, last, ...berths] of d.shuttles) this.shuttle(ways[k], kind, minutes, every, first, last, berths);
    const [hudson, east, kill, round] = d.trade.map(k => ways[k]), through = (way, speed, phase, back, aside, kind, own, roll, load) => this.list.push({ kind, own, roll, load, at: (t, o) => { const s = mod(t * speed + phase * way.long, way.long); way.go(back ? way.long - s : s, 120, o); if (back) o.a += Math.PI; o.x += Math.sin(o.a) * aside; o.y -= Math.cos(o.a) * aside; o.v = speed; return true; } });
    [[hudson, 3.4, .42, 0, 90], [hudson, 3.1, .20, 1, 110], [hudson, 3.8, .74, 0, 120], [hudson, 3.2, .52, 1, 80], [east, 3.3, .50, 0, 45], [east, 3.0, .28, 1, 45], [east, 3.6, .72, 0, 45], [kill, 2.8, .66, 0, 45], [kill, 3.0, .24, 1, 45], [hudson, 3.6, .10, 0, 150], [east, 3.2, .08, 1, 50], [hudson, 3.3, .90, 0, 100]].forEach(([w, v, p, b, a], i) => through(w, v, p, b, a, 'tug', TUGS[i % 6], .22, i % 2 ? 'crates' : 'heap'));
    [[hudson, 5.2, .47, 1, 60], [east, 4.6, .46, 0, 30], [east, 4.9, .38, 1, 30], [kill, 4.4, .55, 0, 60], [hudson, 5, .62, 0, 70], [hudson, 4.7, .33, 1, 60], [east, 5.1, .61, 0, 30]].forEach(([w, v, p, b, a], i) => through(w, v, p, b, a, 'tug', TUGS[(i + 3) % 6], .28));
    through(kill, 5, .55, 0, 60, 'ship', null, .015); through(kill, 5, .30, 1, 90, 'ship', null, .015); through(hudson, 5.5, .35, 1, 130, 'tanker', null, .02);
    TOURS.forEach((c, i) => { const go = (t, o) => { const s = mod(t * 5.6 + round.long * i / 3, round.long); round.go(s, 60, o); o.x += Math.sin(o.a) * 22; o.y -= Math.cos(o.a) * 22; o.v = 5.6; const h = t / 3600 % 24; return h > 9.5 && h < 21; }; this.list.push({ kind: 'tour', own: c, roll: .15, at: go }); });
    const warm = season(); let x = 0, y = 0; for (let i = 0; i < d.sails.length; i += 2) { x += d.sails[i]; y += d.sails[i + 1]; if (i * .309 % 1 >= warm) continue; const X = x, Y = y, p = i * 1.7, R = 210, w = 2.3 / 320, sail = { kind: 'sail', roll: 1, big: .8 + i * .37 % .5, at: (t, o) => { const a = t * w + p; o.x = X + R * Math.sin(a); o.y = Y + R * .62 * Math.sin(2 * a + p); o.a = Math.atan2(2 * .62 * Math.cos(2 * a + p), Math.cos(a)); o.v = 2.3; const h = t / 3600 % 24; return h > 8.5 && h < 20 && shared.uDay.value > .3; } }; this.list.push(sail); }
    for (let i = 0; i < d.tied.length; i += 4) { const [X, Y, a, k] = d.tied.slice(i, i + 4), named = ['heap', 'crates', 'tug', 'tour', 'way', 'ship', 'tanker', 'car'][k], kind = named === 'crates' && !BOXES.some(([x, y, r]) => Math.hypot(X - x, Y - y) < r) ? 'heap' : named; this.list.push({ kind, own: kind === 'tour' ? TOURS[i / 4 % 3] : kind === 'tug' ? TUGS[i / 4 % 6] : null, roll: .02, at: (t, o) => { o.x = X; o.y = Y; o.a = a; o.v = 0; return true; } }); }
    for (const [X, Y, a, kind] of BERTHED) this.list.push({ kind, roll: kind === 'gantry' || kind === 'range' ? 0 : .004, at: (t, o) => { o.x = X; o.y = Y; o.a = a; o.v = 0; return true; } });
    x = y = 0; for (let i = 0; i < d.anchored.length; i += 2) { x += d.anchored[i]; y += d.anchored[i + 1]; const X = x, Y = y, a = 1.2 + i * .06; this.list.push({ kind: i % 6 === 4 ? 'ship' : i % 4 ? (i % 3 ? 'tanker' : 'heap') : 'tanker', roll: .015, at: (t, o) => { o.x = X; o.y = Y; o.a = a; o.v = 0; return true; } }); }
    const m = d.moored, mx = unpack(m.x, Int16Array), my = unpack(m.y, Int16Array), f = unpack(m.fine, Uint8Array), turn = unpack(m.turn, Uint8Array), kind = unpack(m.kind, Uint8Array); this.moored = Array.from(mx, (v, i) => ({ x: v + f[i * 2] / 255 - .5, y: my[i] + f[i * 2 + 1] / 255 - .5, a: turn[i] / 255 * TAU, kind: kind[i] > 127 ? 'mast' : 'motor', size: (kind[i] & 127) / 10, own: CANVAS[i % 6] })).filter((b, i) => (b.x < -10420 || b.x > -10170 || b.y < -9640 || b.y > -9400) && i * .618 % 1 < .3 + .7 * warm); /* the slips of the big ferries at St. George are no marina */ this.lying = { x: 1e9, y: 0 };
    this.quays(quays); this.wake = this.ribbons(this.small ? 14 : 40); this.object.add(this.wake); this.ready = true;
  }
  /** NYC Ferry: from stop to stop by the timetable, at the quay in between. */
  timed(trips, day) {
    trips.sort((a, b) => a.from - b.from); const stay = .35, week = 10080, rest = (t, i, o) => { t.way.go(t.stops[i * 3], 14, o); o.pier = t.berths[i]; o.close = 1; o.v = 0; return true; };
    return (seconds, o) => {
      const m = mod(seconds / 60, week); for (const late of [0, 1440]) {   // the last boats sail after midnight
        const at = m - late, d = Math.floor(mod(at, week) / 1440), min = mod(at, week) - d * 1440 + late; if ((d > 4 ? 1 : 0) !== day || late && min > 1440 + 240) continue; let last = null;
        for (const t of trips) {
          if (min < t.from - stay) { if (!last || t.from - min < last.to + 3 - min || t.from - min < 5) return last || t.from - min < 8 ? rest(t, 0, o) : false; return min < last.to + 40 && rest(last, last.berths.length - 1, o); }
          if (min > t.to + stay) { last = t; continue; } const u = min - t.from, n = t.berths.length;
          for (let i = 0; i < n; i++) {
            const arr = t.stops[i * 3 + 1] - (i ? stay : 0), dep = t.stops[i * 3 + 2] + (i < n - 1 ? stay : 0); if (u >= arr && u <= dep || i === n - 1) return rest(t, i, o); if (u > t.stops[i * 3 + 4] - stay) continue; if (u < arr) return rest(t, i, o);
            const span = t.stops[i * 3 + 4] - stay - dep, k = (u - dep) / Math.max(span, .1), s0 = t.stops[i * 3], s1 = t.stops[i * 3 + 3], r = Math.min(.3, .7 / Math.max(span, .1)), s = s0 + (s1 - s0) * ease(k, r); t.way.go(s, 22, o); o.v = (s1 - s0) / Math.max(span, .1) / 60 * Math.min(1, Math.min(k, 1 - k) / r) * 1.15;
            const first = s - s0 < s1 - s; o.pier = t.berths[first ? i : i + 1]; o.close = 1 - Math.min(1, Math.min(s - s0, s1 - s) / 90); const aside = 14 * Math.min(1, Math.min(s - s0, s1 - s) / 250); o.x += Math.sin(o.a) * aside; o.y -= Math.cos(o.a) * aside; return true;
          }
        }
        if (last && min < last.to + 6) return rest(last, last.berths.length - 1, o);
      } return false;
    };
  }
  /** Two or more boats that go back and forth all day. */
  shuttle(way, kind, minutes, every, first, last, berths) {
    const n = Math.max(1, Math.ceil((2 * minutes + 6) / every)), C = n * every, stay = C / 2 - minutes, both = kind === 'big' || kind === 'car';   // alike at both ends: these never turn
    for (let i = 0; i < n; i++) this.list.push({ kind, own: kind === 'tour' ? TOURS[2] : null, roll: kind === 'big' ? .04 : .2, at: (t, o) => {
      const m = t / 60 + i * C / n, u = mod(m, C), begun = mod(t / 60 - u, 10080), h = begun % 1440 / 60, day = Math.floor(begun / 1440); if (h < first || h >= last) return false; if (kind === 'big' && i % 2 && !(day < 5 && (h > 6.2 && h < 9.4 || h > 15 && h < 19.4))) return false;
      const go = u < minutes, back = u >= minutes + stay && u < C - stay, k = go ? u / minutes : back ? 1 - (u - minutes - stay) / minutes : u < minutes + stay ? 1 : 0, r = .06, short = kind === 'big' ? 53 : kind === 'car' ? 29 : 0, s = short + (way.long - 2 * short) * ease(k, r); way.go(s, kind === 'big' ? 60 : 22, o); o.v = go || back ? way.long / minutes / 60 * Math.min(1, Math.min(k, 1 - k) / r) : 0; const right = (back ? 1 : -1) * -28 * Math.min(1, Math.min(s, way.long - s) / 420);
      o.x += Math.sin(o.a) * right; o.y -= Math.cos(o.a) * right; o.pier = berths[s < way.long / 2 ? 0 : 1]; o.close = 1 - Math.min(1, Math.min(s, way.long - s) / 90); if (back) o.a += both ? 0 : Math.PI; return true;
    } });
  }
  /** Where a boat is, drawn over to its berth near the end of its way. The first to come takes the best berth and keeps it till it has left; it lies as it came. False if there is no room for it. */
  where(b, t, o, now) {
    o.pier = -1; if (!b.at(t, o)) return false; if (!(o.pier >= 0) || o.close <= 0) return true; const list = this.piers[o.pier]; let q = list.find(v => v.by === b);
    if (now) { if (!q && (q = list.find(v => !v.by || v.seen < this.count - 1))) { q.by = b; const d = near(q.a, o.a); b.flip = Math.abs(d) < Math.PI / 2 ? 0 : Math.PI; } if (q) q.seen = this.count; } if (!q) return o.close < .5;
    const k = o.close * o.close * (3 - 2 * o.close); o.x += (q.x - o.x) * k; o.y += (q.y - o.y) * k; o.a += near(o.a, q.a + b.flip) * k; return true;
  }
  mesh(shape, most) {
    const g = new THREE.InstancedBufferGeometry(); for (const k of ['position', 'normal', 'tint', 'own']) g.setAttribute(k, shape[k]); g.setIndex(shape.index); const list = {}; for (const [k, a] of [['place', new THREE.InstancedBufferAttribute(new Float32Array(most * 4), 4)], ['paint', new THREE.InstancedBufferAttribute(new Uint8Array(most * 4), 4, true)]]) { a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); list[k] = a; }
    g.instanceCount = 0; const m = new THREE.Mesh(g, this.material); m.frustumCulled = false; m.position.y = LEVEL; m.visible = false; m.renderOrder = -38; this.object.add(m); return Object.assign(m, list, { n: 0, most });
  }
  put(m, x, y, a, size, own, roll) { if (m.n >= m.most) return; m.place.array.set([x, -y, a, size], m.n * 4); const v = own ? parseInt(own.slice(1), 16) : 0; m.paint.array.set([v >> 16, v >> 8 & 255, v & 255, Math.min(255, roll * 255)], m.n * 4); m.n++; }
  close(m) { m.geometry.instanceCount = m.n; m.visible = m.n > 0; if (m.n) { m.place.clearUpdateRanges(); m.place.addUpdateRange(0, m.n * 4); m.place.needsUpdate = true; m.paint.clearUpdateRanges(); m.paint.addUpdateRange(0, m.n * 4); m.paint.needsUpdate = true; } m.n = 0; }
  kind(k, most = 40) { let v = this.kinds.get(k); if (!v) this.kinds.set(k, v = { fine: this.mesh(boat(k, true), Math.min(most, 24)), far: this.mesh(boat(k, false), most) }); return v; }
  /** Steel posts at the berths, and a floating landing where the city has drawn none. */
  quays(list) {
    this.berths = [this.mesh(landing(true, 16), 8), this.mesh(posts(), 60)]; for (const [x, y, wx, wy] of list) this.put(this.berths[0], x, y, Math.atan2(wy, wx) - Math.PI / 2, 1, null, .02); for (const l of this.piers) this.put(this.berths[1], l[0].x, l[0].y, l[0].a, 1, null, 0); for (const b of this.berths) this.close(b);
  }
  ribbons(most) {
    const N = this.steps = 15, g = new THREE.BufferGeometry(), I = []; for (let b = 0; b < most; b++) for (let i = 0; i + 1 < N; i++) { const q = (b * N + i) * 2; I.push(q, q + 1, q + 2, q + 1, q + 3, q + 2); }
    for (const [k, n] of [['position', 3], ['about', 4], ['more', 2]]) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(most * N * 2 * n), n).setUsage(THREE.DynamicDrawUsage)); g.setIndex(I); const m = new THREE.Mesh(g, this.foam); m.frustumCulled = false; m.renderOrder = -29; m.position.y = LEVEL; return Object.assign(m, { most });
  }
  trail(n, boat, t, half, beam, v, strong, p, long_ = half * 2) {
    const { position, about, more } = this.wake.geometry.attributes, N = this.steps, o = this.o, long = Math.min(v * 150, 300 + beam * 95); let x = p.x + Math.cos(p.a) * half, y = p.y + Math.sin(p.a) * half, a = p.a, gone = 0;
    for (let i = 0; i < N; i++) {
      const back = long * Math.pow(i / (N - 1), 1.5); if (back > half) { if (this.where(boat, t - (back - half) / v, o)) { x = o.x; y = o.y; a = o.a; } gone = back; } else { x = p.x + Math.cos(p.a) * (half - back); y = p.y + Math.sin(p.a) * (half - back); }
      const wide = beam * 1.5 + 1.5 + back * .20, nx = -Math.sin(a), ny = Math.cos(a), fade = strong * (1 - Math.pow(i / (N - 1), 3)); for (const s of [0, 1]) { const q = (n * N + i) * 2 + s, e = s ? 1 : -1; position.setXYZ(q, x + nx * wide * e, 0, -(y + ny * wide * e)); about.setXYZW(q, back, e, beam, fade); more.setXY(q, long_ / 2, wide); }
    }
  }
  /** Each frame. `t` seconds of the week, `wave` seconds of the wind. */
  update(t, wave, camera, D, on) {
    this.object.visible = this.moving.visible = on = on && this.ready && D < 14000; if (!on) return; const u = this.uniforms, c = camera.position, d = camera.getWorldDirection(V), p = this.p ||= {}; u.uWave.value = wave; u.uPlan.value = this.city.water.plan?.texture; let n = 0; const px = innerHeight / (2 * Math.tan(camera.fov * Math.PI / 360));
    this.count = (this.count || 0) + 1;
    for (const b of this.list) {
      if (!this.where(b, t, p, true)) continue;
      const [half, beam] = SIZE[b.kind], big = b.big || 1, dx = p.x - c.x, dz = -p.y - c.z, far = Math.hypot(dx, dz, c.y), ahead = dx * d.x + dz * d.z - c.y * d.y; if (ahead < -half * 2 - 60 || far > half * px / 1.6 || far > 26000) continue;
      const k = this.kind(b.kind), fine = far < half * 5 + 110 && k.fine.n < k.fine.most; this.put(fine ? k.fine : k.far, p.x, p.y, p.a, big, b.own, b.roll);
      if (b.load) { const l = this.kind(b.load), r = 14 + 38.6; this.put(far < 260 ? l.fine : l.far, p.x + Math.cos(p.a) * r, p.y + Math.sin(p.a) * r, p.a, 1, null, .02); }
      if (p.v > .8 && n < this.wake.most && far < 7000) { const v = p.v, load = b.load ? 77 : 0; this.trail(n++, b, t, load ? half + load : half * big, load ? 8.6 : beam * big, v, Math.min(1, v / (b.kind === 'sail' ? 9 : 5.5)) * (b.kind === 'ship' ? .6 : 1), { ...p }, load ? half * 2 + load : half * big * 2); /* a tug that pushes a barge: from the barge's bow to the tug's stern */ }
    }
    const g = this.wake.geometry; this.wake.visible = n > 0; if (n) { g.setDrawRange(0, n * (this.steps - 1) * 6); for (const a of Object.values(g.attributes)) { a.clearUpdateRanges(); a.addUpdateRange(0, n * this.steps * 2 * a.itemSize); a.needsUpdate = true; } }
    for (const [k, v] of this.kinds) if (k !== 'mast' && k !== 'motor') { this.close(v.fine); this.close(v.far); }
    for (const b of this.berths) b.visible = b.geometry.instanceCount > 0 && D < 3500; if (Math.hypot(c.x - this.lying.x, c.z - this.lying.y) > 25 || Math.abs(D - this.lying.D) > 60) this.moor(c, D);
  }
  /** Boats in the marinas near the camera, gathered anew when it has moved. */
  moor(c, D) {
    this.lying = { x: c.x, y: c.z, D }; const reach = this.small ? 700 : 1500, m = { mast: this.kind('mast', 700), motor: this.kind('motor', 700) }, by = []; for (const b of this.moored) { const far = Math.hypot(b.x - c.x, -b.y - c.z, c.y); if (far < reach) by.push([far, b]); } by.sort((a, b) => a[0] - b[0]);
    this.docks ||= this.mesh(dock(), 700); let left = this.small ? 160 : 600;
    for (const [far, b] of by) { if (!b.size) { this.put(this.docks, b.x, b.y, b.a, 1, null, .02); continue; } if (left-- <= 0) continue; const k = m[b.kind]; this.put(far < 110 && k.fine.n < k.fine.most ? k.fine : k.far, b.x, b.y, b.a, b.size, b.own, .30); } for (const v of Object.values(m)) { this.close(v.fine); this.close(v.far); } this.close(this.docks);
  }
}
const V = new THREE.Vector3();
