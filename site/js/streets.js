// The ground from close by: asphalt, curbs, sidewalks, and what is painted on the road. From further away the aerial photo takes over.
// Shapes: street-shapes.js; oil, patches, manholes and the like: road-wear.js. Data: site/data/g/ and pave.json (tools/streets), from the city's own drawings of its roads and sidewalks. Where a line runs between two curbs is worked out; patches, cracks and stains are made up.
//
// The road is an opening in the ground through which the curbs of its far side show, so the order of drawing is enough: sidewalks first, then roads, their paint, curbs, and ramps last.
import { late } from './ready.js';
import * as THREE from 'three';
import { floored, shared } from './railway.js';
import { barriers, boards, dim as dimThings, mailboxes, poles, rails } from './suburb-things.js';
import { dim as dimYards, file as yardFile, spare as spareYards, yards } from './suburb-yards.js';
import { dim as dimGrounds, file as groundFile, grounds, spare as spareGrounds } from './suburb-grounds.js';
import { PHOTO } from './earth.js';
import { AIR } from './light.js';
import { small as phone } from './small.js';
import { OVER, wet } from './above.js';
import { FALLEN } from './litter.js';
import { drawnOnce, handOver, opened } from './unpack.js';
import { BIKE, BUMP, BUS, DASH, DOUBLE, FACE, GREEN, GUTTER, HATCH, HUMP, LADDER, LINES, PLAZA, RAMP, RED, ROAD, SETT, STONE, STOP, SUNK, WALK, ZEBRA, quarter } from './street-shapes.js';
import { wearFragment, wearVertex } from './road-wear.js';
import { lean } from './bytes.js';

const CELL = 2000, SIDE = 1024, LAYERS = 5, ORDER = [-13, -12, -11, -11.9], FAR = 2600, UP = ['1.5', '1.6', '1.5'], [ASPHALT, WORN, CONCRETE, , CRACKS] = [0, 1, 2, 3, 4], FLAG = 1.524;   // pixels and number of the pictures in data/ground.webp; FAR: how many metres off streets still show from the air on computers; UP: how much lighter roads, sidewalks and paint are from the air

const COMMON = `
  precision highp sampler2DArray; uniform sampler2DArray uGround; uniform float uNear, uFades, uDetail, uPixel, uAmount; uniform vec3 uHaze, uSunAt, uTone; ${AIR} ${OVER} uniform float uHazeNear, uHazeFar; varying vec2 vAt; varying vec3 vWorld;
  float rand(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float cloud(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(rand(i), rand(i + vec2(1., 0.)), f.x), mix(rand(i + vec2(0., 1.)), rand(i + 1.), f.x), f.y); }
  /** 0 down in the street, 1 from the air: tar is dark when one stands on it, and only from above old asphalt turns grey, as in the city's own photo. By eye. */
  float high() { return smoothstep(18., 130., cameraPosition.y); }
  vec2 wideAt() { return vec2(vWorld.x, -vWorld.z); }   // for tones of many metres, so that they go on across the edge of a square (vAt starts anew there)
  float grain(int layer, vec2 p) { return texture(uGround, vec3(p, float(layer))).r * 2.; }   // 1 on average
  /** How dark the asphalt of this block is by the mark the city gave it (tools/opendata/pavement.py): new tar is nearly black, a street that waits for its turn pale and grey. 0 where there is no mark. By eye. */
  ${phone ? 'float marked() { return 0.; }' : `uniform sampler2D uMarks; uniform vec4 uMarksAt;
  float marked() { if (uMarksAt.z <= 0.) return 0.; vec2 q = (vec2(vWorld.x, vWorld.z) - uMarksAt.xy) * uMarksAt.zw; if (q.x <= 0. || q.y <= 0. || q.x >= 1. || q.y >= 1.) return 0.; float m = textureLod(uMarks, q, 0.).r * 10.2; return m < 1. ? 0. : m > 9. ? mix(.80, .50, m - 9.) : mix(1.50, .80, smoothstep(4., 9., m)); }`}
  /** How much of a pixel, w wide, lies between a and b. */
  float span(float a, float b, float x, float w) { return clamp((min(x + w * .5, b) - max(x - w * .5, a)) / w, 0., 1.); }
  bool under(vec2 a, vec2 b, float half_) { vec2 p = vWorld.xz * vec2(1., -1.) - a, d = b - a; float l = length(d); d /= l; float s = dot(p, d); return s > 0. && s < l && abs(dot(p, vec2(-d.y, d.x))) < half_; }
  // The car tunnels under the rivers, from shore to shore, and the roads of the Brooklyn Bridge, which its model carries: the city's list of roads has them, but no one sees them from above.
  bool tunnel() { vec2 p = vWorld.xz; if (p.x < -7000. || p.x > -900. || p.y < -4000. || p.y > 4900.) return false;
    return under(vec2(-5554., -3182.), vec2(-5506., -3370.), 26.) || under(vec2(-5512., -3345.), vec2(-5200., -4298.), 34.) || under(vec2(-5230., -4220.), vec2(-4933., -4846.), 34.) || under(vec2(-6842., -93.), vec2(-5208., -449.), 45.) || under(vec2(-5550., 3872.), vec2(-4485., 3385.), 55.) || under(vec2(-1514., 1999.), vec2(-928., 1422.), 50.); }
  float left() { if (tunnel()) return 0.; float far = distance(vWorld, cameraPosition); return uAmount * (1. - smoothstep(uNear * uFades, uNear, far)) * dry(vWorld); }
  /** 1 where the small things are drawn: wear, curbs, dirt along them. */
  float nearby() { return 1. - smoothstep(uDetail * .6, uDetail, distance(vWorld, cameraPosition)); }
  /** Seen from a plane, old asphalt is a middle grey and concrete nearly white; standing on it one sees both darker, with the sun low over them. By eye. */
  vec3 lifted(vec3 c, float most) { return c * mix(1., most, smoothstep(100., 420., cameraPosition.y)); }
  float gloss = 0., snowy = .22;   // snowy: how much of the snow stays lying here
  vec3 finish(vec3 c, float shine) {
    vec3 v = normalize(vWorld - cameraPosition); float far = distance(vWorld, cameraPosition), low = pow(1. - clamp(-v.y, 0., 1.), 5.); vec3 r = vec3(v.x, -v.y, v.z);
    if (uWeather.y > 0. || uWeather.z > 0.) {   // wet asphalt is dark and mirrors the sky at a low angle, most in puddles; snow is ploughed and salted off the road and stays on the sidewalks
      float puddle = smoothstep(.56, .70, cloud(wideAt() / 1.9) * .55 + cloud(wideAt() / .6 + 3.) * .25 + cloud(wideAt() / 17.) * .20); c *= wetOn(1.); c = mix(c, vec3(.60, .62, .65), snowOn(vWorld, 1.) * snowy);
      float mirror = uWeather.y * (1. - snowOn(vWorld, 1.) * snowy) * (.02 + .55 * low) * mix(.45, 1.5, puddle); c = mix(c, uHaze * .9, clamp(mirror, 0., .8)) + vec3(1., .66, .34) * uAirFrom.y * mirror * .5; }
    c = mix(c, uHaze, low * shine) + vec3(1., .9, .72) * pow(max(dot(r, uSunAt), 0.), 24.) * shine * .35;
    ${phone ? '' : 'c += vec3(1., .80, .55) * pow(max(dot(normalize(r * vec3(1., .35, 1.)), normalize(uSunAt * vec3(1., .35, 1.))), 0.), 14.) * pow(1. - clamp(-v.y, 0., 1.), 3.) * gloss * .22 * (1. - smoothstep(.10, .42, uSunAt.y)) * smoothstep(0., .05, uSunAt.y) * (1. - uAirFrom.y);'}   // towards a low sun worn asphalt and stone shine, in a long streak: only seen along the ground, never from the air
    return mix(aired(film(c * (uTone * 1.22 + vec3(1.02, .65, .32) * uAirFrom.y * uAirFrom.z * smoothstep(180., 500., far) * (1. + 1.5 * smoothstep(600., 2200., far)) + vec3(.22, .19, .30) * screensAt(vWorld.xz) * uAirFrom.z)), vWorld - cameraPosition), uHaze, smoothstep(uHazeNear, uHazeFar, far)); }`;

const groundVertex = `attribute vec4 about; varying vec2 vAt; varying vec3 vWorld; varying vec4 vAbout; void main() { vAt = vec2(position.x, -position.z); vAbout = about; vec4 w = modelMatrix * vec4(position, 1.); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;
const groundFragment = `${PHOTO} ${COMMON} ${FALLEN} varying vec4 vAbout;
  /** From where a pixel takes half a metre or more, one tone does for each surface: no pictures are read. */
  vec3 broad(int kind, vec2 p, vec2 q, float w) {
    p = wideAt();
    float wide = cloud(p / 55.), some = cloud(p / 14. + 7.);
    if (kind == ${ROAD}) { float m = marked(); return vec3(.097, .0985, .1005) * (m > 0. ? m * mix(.90, 1.10, wide * .6 + some * .4) : mix(.78, 1.22, wide * .6 + some * .4)) * mix(.47, 1., high()); }
    if (kind == ${SETT}) return vec3(.150, .148, .144) * mix(.84, 1.16, some);
    vec2 l = floor(q / vec2(6.1, 4.6)); return (kind == ${PLAZA} ? vec3(.295, .286, .272) : vec3(.292, .286, .275)) * mix(.86, 1.12, cloud(p / 31.)) * (1. + (rand(l + 11.) - .5) * .34 * clamp(2.5 / w, 0., 1.));
  }
  vec3 asphalt(vec2 p, float w) {
    vec2 g = wideAt(); float up = high(), fine = grain(${ASPHALT}, p / mix(1.25, 2.3, up)), rough = grain(${ASPHALT}, mat2(.8, .6, -.6, .8) * g / 6.7 + .3), old = grain(${WORN}, mat2(.96, -.28, .28, .96) * g / 24.), wide = cloud(g / 55.) * .6 + cloud(g / 14. + 7.) * .4;
    float c = .099 * mix(.70, 1.30, wide) * (1. + (fine - 1.) * mix(.40, 1.15, up)) * (1. + (rough - 1.) * mix(.15, .80, up)) * (1. + (old - 1.) * .66); c = (max(c, .018) + mix(.012, .060, up) * smoothstep(1.42, 1.85, fine) * clamp(.02 / w, 0., 1.)) * mix(.47, 1., up);   // pale stones show where the tar has gone
    float m = marked(); return vec3(c) * vec3(.975, 1., 1.04) * (m > 0. ? m : 1.);
  }
  /** Sidewalks are poured in flags of five feet, a few at a time and each lot by its owner, so their greys differ. In the old quarters many are bluestone. */
  vec3 slabs(vec2 p, vec2 q, float w, bool old) {
    vec2 lot = vec2(${FLAG} * 4., ${FLAG} * 3.); float row = floor(q.y / lot.y); vec2 o = q + vec2(floor(rand(vec2(row, 3.)) * 4.) * ${FLAG}, 0.), l = floor(o / lot); float by = rand(l + 11.), blue = old && rand(l + 61.) < .42 ? 1. : 0.;
    vec2 size = vec2(${FLAG}); if (blue > .5) { size.x = ${FLAG} * (rand(vec2(row, l.x)) < .5 ? 1.333333 : .8); } vec2 inside = o - l * lot, i = floor((blue > .5 ? inside : q) / size), f = (blue > .5 ? inside : q) - i * size; if (blue > .5) i += l * 7.; float one = rand(i);
    float gap = blue > .5 ? .007 : .010, joint = max(span(-gap, gap, f.x, w) + span(size.x - gap, size.x + gap, f.x, w), span(-gap, gap, f.y, w) + span(size.y - gap, size.y + gap, f.y, w)), turn = floor(rand(i + 31.) * 4.);
    vec2 t = turn < 1. ? p : turn < 2. ? p.yx : turn < 3. ? -p : -p.yx; float fine = grain(${CONCRETE}, t / 2.6 + one), stain = grain(${WORN}, p / 11.) * .5 + cloud(p / 5.) * .55;
    vec3 c = by < .13 ? vec3(.375, .364, .342) : by < .30 ? vec3(.262, .257, .248) : by < .42 ? vec3(.292, .300, .309) : by < .50 ? vec3(.327, .310, .290) : by < .54 && !old ? vec3(.195, .196, .199) : vec3(.316, .309, .296);
    if (blue > .5) c = (one < .25 ? vec3(.218, .206, .204) : one < .6 ? vec3(.205, .217, .222) : vec3(.190, .203, .220)) * (.90 + .24 * rand(i + 5.));
    c *= mix(.84, 1.13, cloud(wideAt() / 31.)) * (1. + (fine - 1.) * .72) * (1. + (stain - 1.) * .42) * (one > .93 ? 1.17 : one < .05 ? .78 : .94 + .12 * rand(i + 5.));
    vec2 rim = min(f, size - f); float edge = min(rim.x, rim.y); c *= mix(.87, 1., smoothstep(0., .11, edge)); c *= 1. - .72 * joint;
    if (blue < .5 && rand(i + 77.) < .055) { float bent = f.x - .3 - .9 * rand(i + 78.) - (f.y - .76) * (rand(i + 79.) - .5) + .10 * (cloud(p * 4.) - .5); c *= 1. - .5 * span(-.005, .005, bent, w); }   // a cracked flag
    if (w < .05) { vec2 h = p / .42, k = floor(h); float r = rand(k + 3.), many = .03 + .26 * smoothstep(.35, .8, cloud(p / 17.)); if (r < many) { float d = length(h - k - .25 - .5 * vec2(rand(k + 1.), rand(k + 2.))) * .42; c *= 1. - .46 * (1. - smoothstep(.007 + r * .07, .011 + r * .07 + w, d)) * clamp(.03 / w, 0., 1.); } }   // chewing gum
    return c;
  }
  vec3 pavers(vec2 p, vec2 q, float w) {
    vec2 g = q / vec2(.92, .46); g.x += .5 * mod(floor(g.y), 2.); vec2 i = floor(g), f = (g - i) * vec2(.92, .46); float joint = max(span(-.006, .006, f.x, w) + span(.914, .926, f.x, w), span(-.006, .006, f.y, w) + span(.454, .466, f.y, w)), one = rand(i);
    vec3 c = mix(vec3(.265, .262, .256), vec3(.335, .322, .302), cloud(p / 60.)) * (1. + (grain(${CONCRETE}, p / 2.3 + one) - 1.) * .62) * (1. + (grain(${WORN}, p / 13.) - 1.) * .34) * mix(1., cloud(p / 8.) + .5, .24) * (1. + (one - .5) * .26 * clamp(.5 / w, 0., 1.)) * (1. - .5 * joint);
    if (w < .05) { vec2 h = p / .5, k = floor(h); float r = rand(k + 3.); if (r < .13) c *= 1. - .4 * (1. - smoothstep(.02, .024 + w, length(h - k - .25 - .5 * vec2(rand(k + 1.), rand(k + 2.))) * .5)) * clamp(.03 / w, 0., 1.); }
    return c;
  }
  /** Blocks of granite in rows across the street, worn round, with a dark gap between them. */
  vec3 setts(vec2 p, vec2 q, float w, vec3 ray) {
    vec2 fade = smoothstep(.030, .085, fwidth(q) * .8);   // far off the gaps blur, first those across the view
    q.x += .045 * (cloud(q * vec2(.5, 1.7)) - .5); float row = floor(q.x / .135), size_ = .20 + .09 * rand(vec2(row, 9.)), y = q.y / size_ + rand(vec2(row, 1.)) * 7. + .12 * (cloud(vec2(row * .7, q.y * 1.3)) - .5), k = floor(y); vec2 i = vec2(row, k), f = vec2(q.x / .135 - row, y - k) - .5, half_ = vec2(.0675, size_ * .5), d = half_ - abs(f) * 2. * half_ + fade * .06; float one = rand(i), round = min(d.x, d.y) + (one - .5) * .012 - .003 * grain(${WORN}, p * 1.7) - .35 * max(0., .035 - d.x) * step(d.y, .035), near = 1. - max(fade.x * fade.y, .72 * max(fade.x, fade.y));
    vec3 c = one < .10 ? vec3(.205, .180, .165) : one < .40 ? vec3(.168, .173, .180) : one < .9 ? vec3(.198, .194, .186) : vec3(.255, .248, .235); c *= (.84 + .32 * rand(i + 4.)) * (1. + (grain(${ASPHALT}, p / 1.3 + one) - 1.) * .8);
    float stain = grain(${WORN}, p / 5.), top = smoothstep(.004, .034, round), tilt = dot(f * 2., normalize(ray.xz + .001) * vec2(1., -1.)) * .26 + (rand(i + 8.) - .5) * .16; c *= mix(.25, 1. + tilt, top); c = mix(vec3(.150, .148, .144) * (.8 + .4 * cloud(p / 1.4)) * (.7 + .3 * stain), c, near);
    float lost = smoothstep(.755, .785, cloud(p / 3.7) * .78 + stain * .11); c = mix(c, vec3(.088) * grain(${ASPHALT}, p / 2.3), lost * .9);   // filled with asphalt here and there
    return c * mix(.82, 1.18, cloud(p / 12.));
  }
  void main() {
    float a = left(), all = a; if (a <= .003) discard; int kind = int(vAbout.x + .5); float turn = vAbout.y / 256. * 3.14159265 * (kind > ${PLAZA} && kind != ${SETT} ? 2. : 1.); bool old = vAbout.w > .5; vec2 d = vec2(cos(turn), sin(turn)), p = vAt, q = vec2(dot(p, d), dot(p, vec2(-d.y, d.x))); float w = max(length(fwidth(p)) * .7, .0015); vec3 c = vec3(0.); float shine = .16, plain = kind == ${ROAD} || kind == ${WALK} || kind == ${PLAZA} || kind == ${SETT} ? smoothstep(.30, .62, w) : 0.;
    if (plain >= 1.) c = broad(kind, p, q, w);
    else if (kind == ${ROAD}) { c = asphalt(p, w); gloss = .55 + .9 * cloud(p / 3.1) * cloud(vec2(q.x / 23., q.y / 1.7)); }   // where tyres have polished it
    else if (kind == ${GUTTER}) {   // dirt, damp and litter along the curb
      float t = (1. - vAbout.z / 255.) * .7; vec2 toward = (cameraPosition.xz - vWorld.xz) * ${SUNK} / (cameraPosition.y + ${SUNK}); if (t + dot(vec2(toward.x, -toward.y), vec2(-d.y, d.x)) < 0.) discard;   // behind the curb on this side of the road
      float edge = 1. - t / .7, dirt = edge * edge * (.30 + .62 * cloud(p * 1.3)), damp = smoothstep(.60, .74, cloud(vec2(q.x / 5.3, 7.)) * .7 + cloud(vec2(q.x / 1.1, q.y)) * .3) * smoothstep(.55, .30, t + .16 * cloud(q * 3.)); float k = max(max(dirt * .72, damp * .62), .62 * (1. - smoothstep(.0, .09, t))) * nearby();
      c = mix(vec3(.060, .053, .043), vec3(.022, .023, .025), max(damp, 1. - smoothstep(0., .07, t))); shine = damp * .35;
      vec2 h = vec2(q.x / .23, t / .175), g = floor(h); float r = rand(g + 17.), full = (g.y < 1. ? .34 : g.y < 2. ? .12 : .04) * smoothstep(.25, .75, cloud(vec2(q.x / 4.1, 2.))); if (r < full && w < .06) {
        float turn_ = rand(g + 1.) * 6.3; vec2 u = (h - g - .5) * vec2(.23, .175); u = vec2(u.x * cos(turn_) + u.y * sin(turn_), u.y * cos(turn_) - u.x * sin(turn_)); float n = rand(g + 2.), e = n < .74 ? .033 - length(u * vec2(1., 1.7)) - .010 * sin(atan(u.y, u.x) * 5.) : n < .86 ? min(.045 - abs(u.x), .03 - abs(u.y)) : n < .95 ? min(.035 - abs(u.x), .005 - abs(u.y)) : .032 - length(u);
        float in_ = clamp(e / w + .5, 0., 1.) * clamp(.045 / w, 0., 1.); vec3 bit = n < .74 ? mix(vec3(.20, .115, .045), vec3(.30, .20, .06), rand(g + 3.)) : n < .95 ? vec3(.40, .39, .36) : vec3(.24, .26, .29); c = mix(c, bit, in_); k = max(k, in_); }
      a *= k;
    } else if (kind == ${WALK}) c = slabs(p, q, w, old);
    else if (kind == ${PLAZA}) c = pavers(p, q, w);
    else if (kind == ${SETT}) { c = setts(p, q, w, vWorld - cameraPosition); shine = .22; }
    else {   // the curb: granite blocks in the old quarters, elsewhere mostly concrete, some of it behind a steel edge
      float block = rand(vec2(floor(q.y / 9.), floor(q.x / 46.))), size_ = old || block < .3 ? 1.75 : 3.05, s = q.x / size_ + .16 * sin(floor(q.x / size_ + .5) * 2.4), i = floor(s), joint = span(-.006, .006, (s - floor(s + .5)) * size_, w), one = rand(vec2(i, floor(q.y / 4.))); bool granite = size_ < 2.; vec2 at = vec2(q.x, q.y + vWorld.y);
      c = granite ? vec3(.375, .368, .355) * (1. + (grain(${ASPHALT}, at / .95) - 1.) * .85) * (.80 + .36 * one) : vec3(.335, .328, .310) * (1. + (grain(${CONCRETE}, at / 1.7) - 1.) * .7) * (.90 + .16 * one); c *= (1. - .62 * joint) * (.80 + .4 * cloud(at / vec2(2.3, .5)));
      float mark = rand(vec2(floor(q.x / 7.5), floor(q.y / 9.) + 3.)); if (mark < .045) { float kept = smoothstep(.35, .62, cloud(at * vec2(3., 9.)) * .55 + grain(${ASPHALT}, at / 1.1) * .22 + .24 * cloud(at / 2.)); c = mix(c, mark < .036 ? vec3(.52, .35, .045) : vec3(.27, .055, .042), kept * .8); }
      if (kind == ${FACE}) { float up = clamp(vWorld.y / ${SUNK} + 1., 0., 1.); vec3 n = vec3(-d.y, 0., -d.x); float lit = max(dot(n, uSunAt), 0.); if (!granite && block > .72) c = mix(c, mix(vec3(.13, .085, .06), vec3(.20, .19, .18), cloud(q / vec2(.8, .2))), smoothstep(.55, .62, up)); c *= (.46 + .75 * lit) * mix(.42, 1., smoothstep(0., .8, up)); shine = 0.; }
    }
    if (plain > 0. && plain < 1.) c = mix(c, broad(kind, p, q, w), plain);
    c = lifted(c, kind == ${ROAD} || kind == ${SETT} ? ${UP[0]} : kind == ${GUTTER} ? 1. : ${UP[1]});
    if (uFall > 0. && kind != ${FACE}) { float edge = vAbout.z / 255.; vec4 l = litter(p, vWorld.xz, w, kind == ${ROAD} ? .4 : kind == ${GUTTER} ? .4 + 2.4 * edge * edge : 1.); c = mix(c, l.rgb, l.a); a = mix(a, all, l.a); }
    snowy = kind == ${WALK} || kind == ${PLAZA} ? .72 : kind == ${ROAD} || kind == ${SETT} ? .22 : .5; gl_FragColor = vec4(finish(c, shine), a);
    #include <colorspace_fragment>
  }`;

const paintVertex = `attribute vec4 place, sort; varying vec2 vAt, vOn; varying vec3 vWorld; varying vec4 vSort; varying float vLong, vThin; uniform float uPixel; void main() {
  float c = cos(place.z), s = sin(place.z), kind = sort.x; bool ramp = kind > ${RAMP - 0.5} && kind < ${RAMP + 0.5};
  // Lines thinner than a pixel are drawn a pixel wide and fainter, or they would flicker; a little stronger than that, because the eye follows them.
  float px = distance(cameraPosition, (modelMatrix * vec4(place.x, 0., -place.y, 1.)).xyz) * uPixel, more = kind < ${DOUBLE + .5} || kind == ${STOP}. ? max(1., px / sort.y) : 1.; vThin = pow(more, -.62); vec2 on = ramp ? vec2(position.x + .5, position.y) * vec2(place.w, sort.y) : position.xy * vec2(place.w, sort.y * more), at = place.xy + vec2(on.x * c - on.y * s, on.x * s + on.y * c);
  vOn = vec2(on.x, on.y / more); vSort = sort; vLong = place.w; vAt = at; vec4 w = modelMatrix * vec4(at.x, ramp ? -${SUNK} * (.5 - position.x) : -${SUNK}, -at.y, 1.); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;
const paintFragment = `uniform float uDay; uniform sampler2D uSigns; ${COMMON} varying vec2 vOn; varying vec4 vSort; varying float vLong, vThin;
  void main() {
    float a = left() * vThin; if (a <= .003) discard; int kind = int(vSort.x + .5); float wide = vSort.y, x = vOn.x + vLong * .5, y = vOn.y + wide * .5; float wx = max(length(vec2(dFdx(vOn.x), dFdy(vOn.x))), .001), wy = max(length(vec2(dFdx(vOn.y), dFdy(vOn.y))), .001), w = max(wx, wy); vec3 c = vec3(.62, .62, .60) * mix(.80, 1.24, high()); float on = 1., shine = .12;   // paint seen from the street is a worn off-white, not paper
    float worn = grain(${WORN}, vAt / 6.1) * .55 + grain(${ASPHALT}, vAt / 1.9) * .45, keep = .90;
    if (kind == ${RAMP}) {
      float g = grain(${CONCRETE}, vAt / 2.2); c = vec3(.40, .39, .37) * mix(1., g, .5); float edge = min(y, wide - y); on = clamp(edge / max(w, .02) + .5, 0., 1.); c *= 1. - .25 * (1. - smoothstep(0., .09, edge));
      float pad = span(.16, .77, vOn.x, wx) * span(.10, wide - .10, y, wy); vec3 tile = vSort.z < 4.2 ? vec3(.60, .40, .055) : vSort.z < 8.4 ? vec3(.36, .085, .06) : vec3(.30, .30, .29); vec2 k = fract(vec2(vOn.x, y) / .06) - .5; float dome = 1. - smoothstep(.16, .30, length(k)); tile *= mix(1., .82 + .5 * dome, clamp(.02 / w, 0., 1.)) * mix(1., worn, .5); c = mix(c, tile, pad); keep = 1.; worn = 1.;
    }
    else if (kind == ${DASH}) { float s = x + vSort.z, f = s - floor(s / 12.) * 12.; on = span(0., 3., f, wx) + span(12., 15., f, wx); }
    else if (kind == ${DOUBLE}) { c = vec3(.62, .38, .045); on = span(0., .12, y, wy) + span(wide - .12, wide, y, wy); }
    else if (kind == ${ZEBRA} || kind == ${LADDER}) { float n = max(1., floor(vLong / .9144 + .5)), s = vLong / n, f = x - floor(x / s) * s; on = span(s * .25, s * .75, f, wx); if (kind == ${LADDER}) on = max(on, span(0., .3, y, wy) + span(wide - .3, wide, y, wy));
      float dug = fract(vSort.w * 37.7 + vLong * 3.1), from = dug * 91.; from = (from - floor(from)) * max(0., vLong - 3.); if (dug < .3 && vLong > 7.) { float cut = span(from, from + 1.1 + dug * 5., x + .10 * (cloud(vAt * 2.) - .5), wx); on *= 1. - cut * (dug < .12 ? .92 : .55); } }   // where the road was dug up through a crosswalk its bars are gone, or only half of them came back
    else if (kind == ${LINES}) on = span(0., .3, y, wy) + span(wide - .3, wide, y, wy);
    else if (kind == ${GREEN}) { c = mix(vec3(.075, .30, .155), vec3(.120, .200, .130) * mix(.86, 1.14, cloud(wideAt() / 23.)), smoothstep(12., 75., cameraPosition.y)) * mix(1., worn, .5); keep = .86; }
    else if (kind == ${RED}) { c = mix(vec3(.33, .075, .060), vec3(.225, .098, .085) * mix(.86, 1.14, cloud(wideAt() / 23.)), smoothstep(12., 75., cameraPosition.y)) * mix(1., worn, .5); keep = .84; }   // seen from above both are dusty: red is a brick tone, green a pale one, in the proportion to the road that the city's photo of 2024 shows
    else if (kind == ${HATCH}) { float s = (x + y) / 3.2; on = span(0., .20, (s - floor(s)) * 3.2, wx + wy); }
    else if (kind == ${BIKE} || kind == ${BUS} || kind == ${BUMP}) { vec2 u = vec2(1. - y / wide, x / vLong); on = texture2D(uSigns, vec2((u.x + (kind == ${BUS} ? 1. : kind == ${BUMP} ? 2. : 0.)) / 3., u.y)).r; }
    else if (kind == ${HUMP}) { float s = abs(vOn.y), h = vLong * .5; on = max(span(-.17, .17, (s - (h - vOn.x) * .46) * .91, w), min(clamp((h * -.28 - vOn.x) / w + .5, 0., 1.), clamp(((h * -.28 - vOn.x) * .60 - s) / w + .5, 0., 1.))); on *= clamp((h - abs(vOn.x)) / w + .5, 0., 1.); }   // before a speed hump: an arrowhead with a small filled one inside, as the city's photo of 2024 shows them
    if ((kind == ${HATCH} || kind == 0) && vSort.z > 11.93) c = vec3(.62, .38, .045);   // a painted median between the two directions is yellow, with the line around it (tools/streets/painted.py)
    // Tires take the paint off, first in their tracks and where the stones stick out. Every line was painted in another year.
    if (kind != ${RAMP}) {
      float fine = grain(${ASPHALT}, vAt / 2.3), wear = mix(.25 + .38 * vSort.w, .02 + .66 * vSort.w * vSort.w, high()) + (cloud(vAt / 1.3) - .5) * .55 + (cloud(wideAt() / 47.) - .5) * .45 + (kind == ${ZEBRA} || kind == ${LADDER} ? .13 * sin(x * 3.6 + vSort.w * 9.) : kind == ${RED} ? .26 * exp(-pow((abs(vOn.y) - .85) / .30, 2.)) - .06 : 0.), soft = .10 + min(w * 3., .5);
      float gone = smoothstep(-soft, soft, wear - .02 - .42 * mix(1., fine, clamp(.05 / w, .25, 1.)) - .16 * worn) * mix(1., .45, smoothstep(.15, .7, w)); a *= on * mix(keep, .96, high()) * (1. - mix(.9, .74, high()) * gone); c *= (1. + (fine - 1.) * .30) * (.80 + .22 * cloud(vAt / 2.7 + 3.)) * (1. - .18 * vSort.w);
    } else a *= on * keep;
    if (a < .004) discard;
    gloss = .5; gl_FragColor = vec4(finish(lifted(c, ${UP[2]}), shine), a);
    #include <colorspace_fragment>
  }`;

/** What is written on lanes: a bicycle under two chevrons, BUS ONLY and BUMP, each stretched to be read from a low angle. */
function signs() {
  const c = document.createElement('canvas'); c.width = 768; c.height = 1024; const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, 768, 1024); g.strokeStyle = g.fillStyle = '#fff'; g.lineCap = 'round'; g.lineJoin = 'round'; g.lineWidth = 20;
  g.save(); g.scale(1, 1.55); const ring = (x, y, r) => { g.beginPath(); g.arc(x, y, r, 0, 7); g.stroke(); }, line = (...p) => { g.beginPath(); p.forEach((v, i) => i % 2 || g[i ? 'lineTo' : 'moveTo'](v, p[i + 1])); g.stroke(); };
  ring(66, 560, 46); ring(190, 560, 46); line(66, 560, 104, 490, 168, 490, 128, 560, 66, 560); line(128, 560, 96, 470); line(190, 560, 160, 460, 186, 452); line(78, 468, 114, 468); g.lineWidth = 34; line(40, 190, 128, 110, 216, 190); line(40, 290, 128, 210, 216, 290); g.restore();
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = 'bold 200px Arial, Helvetica, sans-serif'; for (const [t, y] of [['ONLY', 270], ['BUS', 760]]) { g.save(); g.translate(384, y); const k = 236 / g.measureText(t).width; g.scale(k, 2.35); g.fillText(t, 0, 0); g.restore(); }
  g.save(); g.translate(640, 512); g.scale(236 / g.measureText('BUMP').width, 6.2); g.fillText('BUMP', 0, 0); g.restore();
  const t = new THREE.CanvasTexture(c); t.anisotropy = 4; return drawnOnce(t);
}

const pictures = url => opened(url, SIDE, SIDE, async (image, g) => {
  const out = new Uint8Array(SIDE * SIDE * LAYERS);
  for (let l = 0; l < LAYERS; l++) { g.drawImage(image, 0, -l * SIDE); const p = g.getImageData(0, 0, SIDE, SIDE).data; for (let i = 0, o = l * SIDE * SIDE; i < SIDE * SIDE; i++) out[o + i] = p[i * 4]; await new Promise(ok => setTimeout(ok)); }
  return out;
});

const SQUARE = new THREE.Float32BufferAttribute([-.5, -.5, 0, .5, -.5, 0, .5, .5, 0, -.5, .5, 0], 3), CORNERS = new THREE.Uint16BufferAttribute([0, 1, 2, 0, 2, 3], 1);
/** The part of pave.json, lanes.json with humps.json, and drives.json for one square, in metres from its corner. */
function around(all, k, i, j) {
  const X = i * CELL, Y = j * CELL, near = r => { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (let q = 0; q < r.length; q += 2) { a = Math.min(a, r[q]); c = Math.max(c, r[q]); b = Math.min(b, r[q + 1]); d = Math.max(d, r[q + 1]); } return a < X + CELL && c > X && b < Y + CELL && d > Y; };
  return { old: (all.old || []).filter(near).map(r => r.map((v, q) => v - (q % 2 ? Y : X))), setts: (all.setts?.[k] || []).map(p => p.map(r => r.map(v => v / 10))), bus: all.bus?.[k] || [], more: all.more?.[k] || [], drives: all.drives?.[k] || [], stops: all.drives?.stops?.[k] || [], at: [X, Y] };
}

export class Streets {
  /** @param ask loads and builds a square in the worker; @param real the photo's uniforms; @param sky an object whose `sun` is a direction */
  constructor(base, small, ask, real, sky) {
    this.base = base; this.small = small; this.ask = ask; this.object = new THREE.Group(); this.object.visible = false; this.cells = new Map(); this.changed = false; const up = new THREE.Vector3(0, 1, 0);
    const make = (data, side) => { const t = new THREE.DataArrayTexture(data, side, side, LAYERS); t.format = THREE.RedFormat; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = small ? 4 : 8; t.unpackAlignment = 1; return handOver(t); };
    const uGround = this.ground = { value: make(new Uint8Array(16 * LAYERS).fill(128), 4) }; this.pictures = () => { this.pictures = () => {}; pictures(base + 'ground.webp').then(v => { uGround.value.dispose(); uGround.value = make(v, SIDE); this.changed = true; }).catch(() => {}); };
    const uniforms = { ...real, ...shared, ...wet, uGround, uNear: this.near = { value: 900 }, uFades: { value: small ? .55 : .75 }, uDetail: this.detail = { value: 600 }, uPixel: this.pixel = { value: .001 }, uAmount: this.amount = { value: 0 }, uMarks: this.marks = { value: null }, uMarksAt: this.marksAt = { value: new THREE.Vector4() }, uSunAt: { get value() { return sky.sun || up; } } };
    // Over the photo, not see-through in the sense of three.js: these must be drawn before everything that stands on them.
    const mix = { blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };
    this.material = floored(new THREE.ShaderMaterial({ vertexShader: groundVertex, fragmentShader: groundFragment, uniforms, ...mix })); this.paint = floored(new THREE.ShaderMaterial({ vertexShader: paintVertex, fragmentShader: paintFragment, uniforms: { ...uniforms, uSigns: { value: signs() } }, ...mix, side: THREE.DoubleSide }));
    this.wear = floored(new THREE.ShaderMaterial({ vertexShader: wearVertex(SUNK), fragmentShader: wearFragment(COMMON, CRACKS), uniforms, ...mix, side: THREE.DoubleSide }));
  }
  /** The marks of the city's streets, as a picture of one tone. */
  async graded() {
    const [at, im] = await Promise.all([fetch(this.base + 'y/pavement.json').then(r => r.json()), fetch(this.base + 'y/pavement.webp').then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.blob(); }).then(b => createImageBitmap(b, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }))]);
    const t = new THREE.Texture(im); t.format = THREE.RedFormat; t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; t.onUpdate = () => { im.close(); t.onUpdate = null; }; this.marks.value = t; this.marksAt.value.set(at[0], -at[3], 1 / (at[2] - at[0]), 1 / (at[3] - at[1])); this.changed = true;
  }
  /** Old quarters, streets of stone blocks, more bus lanes and, on computers, the lines and lanes that the packed streets lack; without the files all is asphalt and concrete. */
  set most(share) { spareYards(share); spareGrounds(share); }
  old() { const read = f => fetch(this.base + f).then(r => r.ok ? r.json() : {}).catch(() => ({})); return this.pave ||= Promise.all([read('pave.json'), ...['lanes.json', 'drives.json', 'humps.json'].map(f => this.small ? {} : read(f))]).then(([all, more, drives, humps]) => { for (const [k, l] of Object.entries(humps.paint || {})) { const all = more[k] = [...more[k] || [], ...l]; for (let i = 0; i < l.length; i += 6) if (l[i + 5] === 43) { const a = l[i + 4] / 2048 * Math.PI; all.push(BUMP, l[i + 1] - Math.cos(a) * 180, l[i + 2] - Math.sin(a) * 180, 24, l[i + 4], 46); } }   /* the word BUMP, 18 m before the arrowhead of a speed hump */ this.stops = drives?.stops; this.counts = drives?.cars; return Object.assign(all, { more, drives }); }); }
  /** Load the squares around the camera at (x, y), h metres up, and draw them if `on`. `amount` is how far the realistic look has faded in, `pixel` how much of the view a pixel takes, `D` how far away the place is that one looks at: from the height the map opens at, streets wait. */
  update(x, y, h, on, amount, pixel, D) {
    if (shared.uDay.value !== this.dayWas) { this.dayWas = shared.uDay.value; dimThings(this.dayWas); dimYards(this.dayWas); dimGrounds(this.dayWas); }   // plain things of the suburbs go dark with the night
    const sharp = this.detail.value = Math.min(this.small ? 800 : 1100, .62 / pixel), far = this.near.value = this.small ? sharp : sharp + (FAR - sharp) * THREE.MathUtils.smoothstep(h, 40, 220), reach = Math.sqrt(Math.max(0, far * far - h * h)), few = this.small ? 1e9 : sharp * .75; this.pixel.value = pixel; this.amount.value = amount * (1 - THREE.MathUtils.smoothstep(D, 2600, 3000)); this.object.visible = on && h < far * .9 && this.amount.value > .02; if (!this.object.visible || !this.have) return; this.pictures(); if (!this.small && !this.asked) { this.asked = true; this.graded().catch(e => console.warn('The marks of the asphalt did not load', e)); } const now = performance.now();
    for (let i = Math.floor((x - reach) / CELL); i <= Math.floor((x + reach) / CELL); i++) for (let j = Math.floor((y - reach) / CELL); j <= Math.floor((y + reach) / CELL); j++) {
      const k = i + '_' + j, gap = Math.hypot(Math.max(i * CELL - x, 0, x - (i + 1) * CELL), Math.max(j * CELL - y, 0, y - (j + 1) * CELL)); if (gap > reach) continue;
      for (const sub of [false, true]) {   // the city's drawn streets, and those of the suburbs (`more`, suburb-streets.js); a square on the border has both
      const both = this.have.has(k); if (!(sub ? this.more?.has(k) : both)) continue; const id = sub && both ? k + 's' : k; let c = this.cells.get(id); if (!c) this.cells.set(id, c = this.load(k, i, j, sub, id)); c.used = now; if (c.wait && gap < 1200) { c.along = c.wait.along; c.ways = c.wait.ways; c.wait = null; if (id === k) this.onalong?.(k, c.along); }
      for (const q of c.far) q.whole = Math.hypot(Math.max(q.x - x, 0, x - q.x - CELL / 2), Math.max(q.y - y, 0, y - q.y - CELL / 2), h) > few;   // a quarter of the square all at once
      for (const m of c.meshes) if (m.userData.ball) { const [bx, by, r] = m.userData.ball, { near, flat, q } = m.userData, away = Math.hypot(bx + i * CELL - x, -by + j * CELL - y) - r; m.visible = m.userData.whole ? c.far[q].whole && away < reach : !(flat && c.far[q]?.whole) && (flat ? away < reach : Math.hypot(Math.max(away, 0), h) < Math.min(sharp, near)); }
      }
    }
    for (const [k, c] of this.cells) { const old = c.used < now; for (const m of c.meshes) if (old || !m.userData.ball) m.visible = !old; if (old && this.cells.size > (this.small ? 2 : 16)) { c.dead = true; this.cells.delete(k); for (const m of c.meshes) { this.object.remove(m); m.userData.kept ? m.dispose?.() : m.geometry.dispose(); } } }
  }
  load(k, i, j, sub = false, id = k) {
    const c = { used: 0, meshes: [], far: this.small ? [] : [0, 1, 2, 3].map(q => ({ x: i * CELL + (q & 1) * CELL / 2, y: j * CELL + (q >> 1) * CELL / 2 })), wait: null }, add = (g, mat, order, ball, near = 1e9, flat = false, q = -1, whole = false) => { const m = new THREE.Mesh(g, mat); m.position.set(i * CELL, 0, -j * CELL); m.renderOrder = order; Object.assign(m.userData, { near, flat, q, whole }); if (ball) { m.userData.ball = ball; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(ball[0], 0, ball[1]), ball[2]); } else g.boundingSphere = new THREE.Sphere(new THREE.Vector3(CELL / 2, 0, -CELL / 2), CELL * .75); c.meshes.push(m); this.object.add(m); };
    this.old().then(all => sub ? this.ask('suburb', `w/${Math.floor(i / 6)}_${Math.floor(j / 6)}.json`, { cell: k, pave: { at: [i * CELL, j * CELL] } }) : this.ask('streets', `g/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, { cell: k, pave: { ...around(all, k, i, j), far: !this.small } })).then(v => {
      if (c.dead) return; const position = new THREE.BufferAttribute(v.position, 3), about = new THREE.BufferAttribute(v.about, 4), index = new THREE.BufferAttribute(v.index, 1);
      for (const t of v.tiles) t.parts.forEach(([from, n], q) => { if (!n) return; const g = new THREE.BufferGeometry(); g.setAttribute('position', position); g.setAttribute('about', about); g.setIndex(index); g.setDrawRange(from, n); add(g, this.material, ORDER[q], t.ball, 1e9, q < 2, quarter(t.t)); lean(g); });
      const marks = (layer, from, n, ball, near, ...more) => { const g = new THREE.InstancedBufferGeometry(), four = a => new THREE.InstancedBufferAttribute(a.subarray(from, from + n), 4); g.setAttribute('position', SQUARE); g.setIndex(CORNERS); g.setAttribute('place', four(v.place)); g.setAttribute('sort', four(v.sort)); g.instanceCount = n / 4; add(g, layer % 2 ? this.paint : this.wear, [-11.7, -11.5, -11.4, -10.7][layer], ball, near, ...more); };
      for (const [layer, from, n, ball, t] of v.spans) marks(layer, from, n, ball, [this.small ? 300 : 520, 1e9, this.small ? 150 : 260, 700][layer], layer === 1, quarter(t));
      if (!this.small) for (let q = 0; q < 4; q++) {   // for far off: sidewalks with roads, and lines, of a quarter of the square at once
        const ball = [((q & 1) + .5) * CELL / 2, -((q >> 1) + .5) * CELL / 2, 780], [from, n] = v.quarters[q]; if (n) { const g = new THREE.BufferGeometry(); g.setAttribute('position', position); g.setAttribute('about', about); g.setIndex(index); g.setDrawRange(from, n); add(g, this.material, ORDER[0], ball, 1e9, false, q, true); lean(g); } if (v.far[q][1]) marks(1, ...v.far[q], ball, 1e9, false, q, true);
      }
      for (let t = 0; v.boxes && t < 16; t++) { const own = []; for (let q = 0; q < v.boxes.length; q += 4) if (Math.min(3, Math.max(0, Math.floor(v.boxes[q] / 500))) + 4 * Math.min(3, Math.max(0, Math.floor(v.boxes[q + 1] / 500))) === t) own.push(...v.boxes.subarray(q, q + 4)); const m = mailboxes(own); if (m) { m.position.set(i * CELL, 0, -j * CELL); Object.assign(m.userData, { near: 170, flat: false, q: -1, whole: false, kept: true }); c.meshes.push(m); this.object.add(m); } }   // mailboxes of the suburbs, by quarter kilometre
      if (sub && !this.small && this.grounds?.has(`${Math.floor(i / 6)}_${Math.floor(j / 6)}`)) groundFile(this.base, i, j).then(b => { if (!b || c.dead) return; for (const m of grounds(b)) { m.position.set(i * CELL, 0, -j * CELL); m.visible = false; Object.assign(m.userData, { near: 1100, flat: false, q: -1, whole: false, kept: true }); c.meshes.push(m); this.object.add(m); } });   /* fields, tracks, pools and the stalls of parking lots in the suburbs */
      if (sub && !this.small && this.yards?.has(`${Math.floor(i / 6)}_${Math.floor(j / 6)}`)) yardFile(this.base, i, j).then(b => { if (!b || c.dead) return; for (const m of yards(b)) { m.position.set(i * CELL, 0, -j * CELL); m.visible = false; Object.assign(m.userData, { near: 900, flat: false, q: -1, whole: false, kept: true }); c.meshes.push(m); this.object.add(m); } });   /* fences, hedges and sheds behind the houses of the suburbs */
      for (let t = 0; v.poles && t < 16; t++) { const own = []; let last = false; for (let q = 0; q < v.poles.length; q += 4) { const here = Math.min(3, Math.max(0, Math.floor(v.poles[q] / 500))) + 4 * Math.min(3, Math.max(0, Math.floor(v.poles[q + 1] / 500))) === t; if (here || last && v.poles[q + 3]) own.push(v.poles[q], v.poles[q + 1], v.poles[q + 2], last ? v.poles[q + 3] : 0); last = here; } const [m, l] = poles(own) || []; for (const [o, near] of [[m, 420], [l, 190]]) if (o) { o.position.set(i * CELL, 0, -j * CELL); Object.assign(o.userData, { near, flat: false, q: -1, whole: false, kept: true }); c.meshes.push(o); this.object.add(o); } }   /* wooden poles and their wires in the suburbs, by quarter kilometre */
      for (const [m, near] of [[v.walls?.length ? barriers(v.walls) : null, 1500], [v.rails?.length ? rails(v.rails) : null, 600], ...(v.boards?.length ? boards(v.boards) || [] : []).map(m => [m, 900])]) if (m) { m.position.set(i * CELL, 0, -j * CELL); Object.assign(m.userData, { near, flat: false, q: -1, whole: false, kept: true }); c.meshes.push(m); this.object.add(m); }   // the barrier in the middle of highways, the green boards at exits
      c.wait = { along: v.along, ways: v.ways }; c.come = late.turn + 1; this.changed = true;
    }).catch(e => { console.warn('Streets did not load', e); this.cells.delete(id); }); return c;
  }
}
