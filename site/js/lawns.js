// Parks, yards and the waterfront from close by: grass, earth, sand and concrete on the ground, ball courts and their lines, fences, playgrounds, plants, and the walls along the water.
// Data: site/data/l/ and piers.json, made by tools/lawns, whose gather.py says what is measured and what is made up. Unpacked by lawn-shapes.js; the shapes of things: lawn-things.js.
//
// Four layers. SURFACE turns the aerial photo into a real surface near the camera, on the land itself (city.js) and on the city's own outlines of lawns and courts, which are drawn over it like the streets.
// Things stand where the data says, as in things.js. Blades of grass, shrubs in yards and headstones are too many for a list: a patch of them is repeated round the camera, and each asks a small
// picture of the ground seen from above (the plan) whether it stands on grass. Last, the walls below the edge of the land.
import { late } from './ready.js';
import { opening } from './cuts.js';
import * as THREE from 'three';
import { floored, shared } from './railway.js';
import { PHOTO } from './earth.js';
import { FALLEN } from './litter.js';
import { LITTER, READ } from './trees-near.js';
import { HighLine } from './highline.js';
import { Island } from './island.js';
import { AIR, OPEN as SKYLIGHT, few } from './light.js';
import { BASKET, BENCH, BOARDWALK, BOULDER, BUSH, CLAY, CLIMBER, COURT, DIAMOND, EARTH, FERN, FIELD, FLOWERS, FOOTBALL, FOUNTAIN, FULL, GARDEN, GRASS, GRAVEL, GRAVES, GUARD, HALF, HANDBALL, HEDGE, HOOP, IRON, KINDS, LAMP, LOT, PARKED, PARKLAND, MESH, PAVED, POOL, REEDS, ROCK, ROUGH, RUBBER, SAND, SEESAW, SOCCER, SPRING, STONE, SWINGS, TABLE, TENNIS, TRACK, TURF, VOLLEY, WALL, WOODS } from './lawn-shapes.js';
import { OF, forget, shape } from './lawn-things.js';
import { outside } from './suburb-trees.js';
import { lean } from './bytes.js';
import { SURF } from './shore.js';
import { breath } from './helper.js';

const CELL = 2000, PATCH = 100, SIDE = CELL / PATCH, PLAN = 320, FINE = 1024, OPEN = 40, PARK = 41, PIER = 42, STREET = 50;   // metres: a square, a patch of it, the plan; pixels of the plan; what the plan says where no outline lies
const LOW = 700, HIGH = 1500;   // on a phone nothing here is loaded until the camera is so low, and all is given back when it is so high
const BED = 4, SOIL = Uint8Array.from({ length: 256 }, (_, k) => (k >= 1 && k <= GARDEN + 1 && k !== GRAVES + 1 || k === PARKLAND + 1 || k === PARK ? 1 : 0) | (k === GRAVES + 1 ? 3 : 0) | (k === OPEN ? 5 : 0));   // metres to a square of learn(); what a number of the plan is good for: 1 blades of grass, 2 headstones, 4 shrubs
const YARD = -1, GREEN = -2, DECK = -3;   // surfaces of the land itself: anywhere, in a park, on a pier

/** Shader code: lie(kind, place, along, metres to a pixel, photo) is the ground near the camera. Needs photo() and uGround, the four grey pictures of streets.js. */
const NOISE = `
  float dice(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float cloudy(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(dice(i), dice(i + vec2(1., 0.)), f.x), mix(dice(i + vec2(0., 1.)), dice(i + 1.), f.x), f.y); }
  /** How green the photo is, 0 to 1. */
  float greenness(vec3 c) { float deep = 1. - smoothstep(.07, .15, c.g); return smoothstep(.024, .12, (c.g - mix(.5 * (c.r + c.b), max(c.r, c.b), .65)) / (c.r + c.g + c.b + .02) * 1.6 + .012) * (1. - smoothstep(.26, .42, c.g)) * smoothstep(mix(1.10, 1., deep), mix(1.36, 1.13, deep), c.g / max(c.b, .004)); }   // dark lawns are bluish in the photos of spring
  /** Paved ground is never as bright as the white roofs that the photo shows in some places. */
  vec3 tame(vec3 c) { float L = dot(c, vec3(.3, .59, .11)); return mix(vec3(L), c, 1. - .7 * smoothstep(.2, .5, L)) * min(1., (.15 + .22 * L) / max(L, .01)); }
  /** The colour of a lawn, from the photo's: as light as it is there, but as if the sun shone on it, since the shadows of trees come on top. */
  vec3 lawn(vec3 seen, vec2 p) { float L = dot(seen, vec3(.3, .59, .11)); vec3 g = mix(vec3(.128, .180, .046) * clamp(L / .085, .78, 1.40), seen * 1.1, .26); g *= .84 + .32 * cloudy(p / 7.); return mix(g, g * vec3(1.34, 1.10, .82), smoothstep(.45, .90, cloudy(p / 3.1 + 40.)) * .45) * mix(vec3(1.), vec3(1.22, 1.03, .92), smoothstep(.50, .85, cloudy(p / 17. + 9.) * .7 + cloudy(p / 2.2) * .3) * .7); }`;
/** From the air, the ground of woods is deeper than in the photos; open lawns (`park`: 1) are not. */
const LOFTY = `
  /** Worn and dry grass, which is grey in the photos of spring, looks like a patch of asphalt from the air: it gets the colour of straw and earth instead. */
  vec3 dry(vec3 c, vec2 p, float much) { float l = dot(c, vec3(.3, .59, .11)), most = max(max(c.r, c.g), max(c.b, .004)), grey = 1. - smoothstep(.16, .40, 1. - min(c.r, min(c.g, c.b)) / most); return mix(c, max(l, .05) * mix(vec3(1.02, 1.12, .42), vec3(1.20, 1.03, .62), .6 * cloudy(p / 9.)), much * grey * (1. - smoothstep(.17, .27, l)) * smoothstep(30., 300., cameraPosition.y) * .85); }
  /** How much of the ground some 60 m around is green, from the photo washed out: car parks inside a park stay grey. */
  float meadow(vec3 wide) { return smoothstep(.99, 1.07, wide.g / max(max(wide.r, wide.b * .9), .004)); }
  vec3 lofty(vec3 c, vec2 p, float park) { float up = smoothstep(30., 300., cameraPosition.y); if (up <= 0.) return c; float leaf = smoothstep(1.02, 1.16, c.g / max(max(c.r, c.b), .004)), l = dot(c, vec3(.3, .59, .11)), open_ = park * smoothstep(.022, .052, l) * (1. - smoothstep(.10, .16, l)); c *= mix(1., mix(.60, .92, open_) + .16 * cloudy(p / 23.) + .10 * cloudy(p / 6.), leaf * up);
    float dim = max(park, leaf) * up * (1. - smoothstep(.014, .046, l)); return mix(c, vec3(.040, .056, .022) * mix(.75, 1.25, cloudy(p / 7.)), dim * .8); }`;   // `dim`: the photo has the crown of a tree or the shade of a house here, which is black as a lawn
const SURFACE = `
  precision highp sampler2DArray; uniform sampler2DArray uGround; ${NOISE}
  float grit(int layer, vec2 p) { return texture(uGround, vec3(p, float(layer))).r * 2.; }   // 1 on average
  float mild(int layer, vec2 p) { return texture(uGround, vec3(p, float(layer)), 1.6).r * 2.; }   // for small repeats, where the squares in which the picture was packed would show
  float gap(float x, float every, float wide, float w) { float d = abs(x - floor(x / every + .5) * every); return clamp((wide * .5 - d) / w + .5, 0., 1.) * clamp(wide / w, 0., 1.); }
  /** How light a lawn is from blade to blade, at every size a pixel can have. */
  float blady(vec2 p, float sharp) { return mix(1., mild(3, p / 1.13), 1.) * mix(1., grit(3, mat2(.8, .6, -.6, .8) * p / 4.3 + .3), .9) * mix(1., mild(3, mat2(.55, -.835, .835, .55) * p / .71), .45 * sharp) * (.74 + .52 * mix(cloudy(p * 5.3), cloudy(p * 1.9 + 4.), .4)); }
  vec3 beach(vec3 seen, vec2 p, float sharp) { float rip = sin(dot(p, vec2(5.1, 2.3)) + 5. * cloudy(p * .8)) * .5 + .5, foot = smoothstep(.62, .80, cloudy(p * 2.6)) * smoothstep(.3, .6, cloudy(p / 9.)); return mix(vec3(.50, .42, .305), seen * 1.05, .45) * (.93 + .10 * rip * sharp) * (1. - .09 * foot * sharp) * mix(1., grit(0, p / 1.9), .28); }
  vec3 lie(int kind, vec2 p, vec2 q, float w, vec3 seen) {
    bool planks = kind == ${BOARDWALK}; if (planks) kind = ${DECK}; bool cars = kind == ${PARKED}; if (cars) kind = ${YARD};
    float dune = 0.; vec3 dry = seen; if (kind == ${YARD} || kind == ${GREEN}) { float l = dot(seen, vec3(.3, .59, .11)); dune = smoothstep(.26, .40, l) * smoothstep(.16, .30, (seen.r - seen.b) / (l + .02)) * (1. - greenness(seen)); }   // bright and yellowish: a beach that no map drew
    if (kind < 0 || kind == ${COURT} || kind == ${RUBBER} || kind == ${LOT}) { float g = greenness(seen); seen = mix(tame(seen), seen, g); } float L = dot(seen, vec3(.3, .59, .11)), sharp = 1. - smoothstep(.03, .22, w); vec3 c = seen;
    if (kind == ${YARD} || kind == ${GREEN} || kind == ${DECK}) {   // what is it? ask the photo
      float g = greenness(seen), brown = smoothstep(.10, .26, (seen.r - seen.b) / (L + .02) * .5) * (1. - g); if (kind == ${GREEN}) g = max(g, .75 * (1. - smoothstep(.16, .30, L)) * (1. - brown)); if (kind == ${DECK}) g = smoothstep(.45, .8, g) * (1. - smoothstep(.12, .22, L)); if (cars) g = smoothstep(.45, .85, g);
      float rag = (cloudy(p * .47) - .5) * .30 + (cloudy(p * 1.73 + 3.) - .5) * .22 + (cloudy(p * 5.3 + 8.) - .5) * .22 + (grit(3, p / 1.9) - 1.) * .25; g = smoothstep(.28, .66, g + rag); brown = smoothstep(.30, 1.0, brown + rag * .7); vec3 hard;
      if (kind == ${DECK}) { float wood = planks ? 1. : step(.52, cloudy(floor(p / 90.) * 7.3) + (seen.r - seen.b) * 2.); hard = seen * (planks ? vec3(1.04, .97, .88) : vec3(1.)) * mix(1., grit(2, p / 2.7), .45); hard *= 1. - .55 * mix(gap(q.x, 4.5, .025, w) + gap(q.y, 4.5, .025, w), gap(q.x, .145, .014, w), wood); hard *= mix(1., .82 + .36 * dice(vec2(floor(q.x / .145), floor(q.y / 3.6 + dice(vec2(floor(q.x / .145), 1.))))), wood * sharp); }
      else { float dark = 1. - smoothstep(.09, .17, L); hard = (seen * .82 + .18 * vec3(L)) * mix(1.08, .98, dark) * mix(1., mix(grit(2, p / 2.9), grit(0, p / 2.6), dark), .55) * mix(1., grit(1, p / 11.), .35); hard *= 1. - .40 * (gap(q.x, 2.6, .018, w) + gap(q.y, 2.6, .018, w)) * (1. - dark); float weed = smoothstep(.58, .80, cloudy(p * 1.1 + 5.) * .45 + cloudy(p * 5.7) * .30 + cloudy(p * 17.) * .25) * smoothstep(.50, .80, cloudy(p / 6.)); hard = mix(hard, vec3(.075, .105, .035), weed * .55 * sharp); }
      vec3 soil = mix(vec3(.130, .096, .064), seen, .5) * mix(1., grit(0, p / 1.7), .7) * (.8 + .4 * cloudy(p / 1.3)); c = mix(hard, soil, brown * (1. - g)); if (dune > 0.) c = mix(c, beach(dry, p, sharp), dune); if (g <= 0.) return c; vec3 was = c; c = lawn(seen, p); kind = ${GRASS}; c *= blady(p, sharp); return mix(was, c, g);
    }
    if (kind <= ${GARDEN}) {
      c = lawn(seen, p); float bare = 0.; vec3 soil = vec3(.118, .086, .056) * mix(1., mild(0, p / 1.5), .9) * (.75 + .5 * cloudy(p / .9));
      float leafy = smoothstep(.58, .66, cloudy(p / 2.3 + 70.) + .12 * (cloudy(p * 3.) - .5)); c = mix(c, c * vec3(.74, .97, .80), leafy * .5);   // clover
      if (kind == ${FIELD}) { float s = q.y / 5.; c *= 1. + .13 * (smoothstep(-.06, .06, abs(fract(s * .5) - .5) - .25) - .5); }
      if (kind == ${GRASS} || kind == ${GRAVES}) { bare = smoothstep(.70, .84, cloudy(p / 5.3 + 11.) * .60 + cloudy(p * 1.3) * .22 + cloudy(p * 6.1) * .18); soil = mix(soil * 1.35, c, .35); }
      if (kind == ${ROUGH}) { c = mix(c, vec3(.165, .145, .062), .35 + .3 * cloudy(p / 4.)); bare = .35 * cloudy(p * 1.3); }
      if (kind == ${WOODS}) { soil = mix(vec3(.105, .070, .038), vec3(.150, .105, .055), cloudy(p * 7.)) * mix(1., mild(3, p / .8), .8) * (.75 + .5 * cloudy(p * 9.)); bare = smoothstep(.30, .55, cloudy(p / 3.7) * .6 + cloudy(p * 1.1) * .4); c *= .8; }
      if (kind == ${GARDEN}) { soil = vec3(.062, .043, .030) * mix(1., mild(3, p / .7), .9) * (.7 + .6 * cloudy(p * 11.)); bare = smoothstep(.12, .34, cloudy(p * 1.7) * .4 + cloudy(p * 5.) * .25 + cloudy(p / 2.1) * .35); }
      c *= blady(p, sharp); c = mix(c, soil, bare);
      if (w < .03 && kind != ${GARDEN}) { vec2 g = p / .55, i = floor(g); float r = dice(i + 7.) * mix(1.7, .45, smoothstep(.45, .75, cloudy(p / 4.7 + 21.))); if (r < .16) { vec2 d = g - i - .25 - .5 * vec2(dice(i + 1.), dice(i + 2.)); float a = r * 70.; d = mat2(cos(a), sin(a), -sin(a), cos(a)) * d * .55; float on = 1. - smoothstep(.8, 1.2, length(d / vec2(.032, .017)) ); c = mix(c, r < .11 ? vec3(.30, .19, .06) : vec3(.62, .60, .50), on * clamp(.02 / w, 0., 1.)); } }   // a leaf, or a clover flower
      return c;
    }
    if (kind == ${LOT}) { float dark = clamp(L, .075, .24); return mix(vec3(dark), seen, .35 * (1. - greenness(seen))) * mix(1., grit(0, p / 2.6), .55) * mix(1., grit(1, p / 13.), .45) * (.84 + .30 * cloudy(p / 9.)) * (1. - .35 * smoothstep(.485, .5, 1. - abs(cloudy(p / 3.3) - .5)) * smoothstep(.45, .65, cloudy(p / 11. + 3.)) * sharp); }
    if (kind == ${EARTH}) { c = mix(vec3(.150, .108, .070), seen, .30) * mix(1., grit(0, p / 1.6), .75) * mix(1., grit(1, p / 5.), .4) * (.80 + .40 * cloudy(p / 1.4)); float g = smoothstep(1.0, 1.14, seen.g / max(seen.r, .004)); return g > 0. ? mix(c, lawn(seen, p) * blady(p, sharp), g) : c; }   // the grass inside a diamond shows in the photo
    if (kind == ${GRAVEL}) { vec2 g = p / .045, i = floor(g); float s = dice(i); return mix(vec3(.30, .275, .24), seen, .3) * (.72 + .56 * mix(.5, s, clamp(.05 / w, 0., 1.))) * mix(1., grit(0, p / 1.1), .8); }
    if (kind == ${SAND}) return beach(seen, p, sharp);
    if (kind == ${TURF}) return mix(vec3(.052, .118, .040), seen, .50) * mix(1., grit(3, p / .9), .45) * mix(1., grit(0, p / .7), .30 * sharp) * (.94 + .12 * cloudy(p / 9.));
    if (kind == ${CLAY}) { c = mix(vec3(.290, .165, .095), seen, .45) * mix(1., grit(0, p / 2.1), .40) * (.88 + .24 * cloudy(vec2(q.x / 1.1, q.y * 2.2))); float g = smoothstep(1.0, 1.14, seen.g / max(seen.r, .004)); return g > 0. ? mix(c, lawn(seen, p) * blady(p, sharp), g) : c; }
    if (kind == ${TRACK}) return mix(mix(seen, vec3(.200, .062, .044), .55), mix(vec3(.052, .118, .040), seen, .50) * mix(1., grit(3, p / .9), .6), greenness(seen)) * mix(1., grit(0, p / .9), .50) * (.95 + .1 * cloudy(p / 4.));
    if (kind == ${COURT}) { float crack = smoothstep(.485, .5, 1. - abs(cloudy(p / 3.3) - .5)) * smoothstep(.5, .7, cloudy(p / 11. + 3.)); return seen * 1.04 * mix(1., grit(0, p / 2.6), .40) * mix(1., grit(1, p / 9.), .30) * (1. - .30 * crack * sharp); }
    if (kind == ${RUBBER}) {   // black mats, with rounds of coloured soft paving that are made up
      vec2 t = p / 15., i = floor(t), f = (t - i - .5) * 15. - (vec2(dice(i), dice(i + 9.)) - .5) * 3.; float die = dice(i + 21.), r = length(f) + .5 * sin(atan(f.y, f.x) * 3. + die * 40.), round_ = (1. - smoothstep(-w, w, r - 5.4)) * step(.35, die), rim = round_ * smoothstep(-w, w, r - 4.7); vec3 mat_ = mix(seen * mix(1., .11 / max(L, .03), .45), vec3(.105, .108, .110), .75 * greenness(seen)) * mix(1., grit(0, p / 1.0), .45) * (1. - .22 * (gap(q.x, .61, .012, w) + gap(q.y, .61, .012, w)));
      vec3 dye = die < .58 ? vec3(.045, .105, .165) : die < .8 ? vec3(.060, .130, .075) : vec3(.210, .070, .045); return mix(mat_, mix(dye, vec3(.30, .24, .13), rim) * mix(1., grit(0, p / .7), .5) * mix(1., .8, cloudy(p / 3.)), .88 * round_);
    }
    if (kind == ${ROCK}) { vec2 r = vec2(q.x * .35, q.y); float seam = smoothstep(.02, .0, abs(cloudy(r * 1.7 + cloudy(p * .7) * 2.) - .5)); return mix(vec3(.235, .228, .215), seen, .35) * (.70 + .60 * cloudy(r * 2.1)) * mix(1., grit(1, p / 1.7), .7) * (1. - .5 * seam * sharp); }
    if (kind == ${POOL}) { float ring = 1. - abs(cloudy(p * 2.2 + 3. * cloudy(p)) * 2. - 1.); return vec3(.10, .40, .50) * (.85 + .5 * pow(ring, 6.)); }
    return mix(vec3(.150, .150, .148), seen, .35) * mix(1., grit(0, p / 2.6), .55) * mix(1., grit(1, p / 13.), .45) * (.86 + .28 * cloudy(p / 17.));   // a paved path
  }`;

/** What city.js adds to the land, the parks and the piers: near the camera, a surface instead of the blurred photo. `kind` is one of the three above. */
export const NEAR = kind => ({ code: `uniform float uLawn, uBeyond; ${SURFACE.replace('precision highp sampler2DArray;', '')} ${LOFTY}`, use: `
    { float far = distance(vec3(vSpot.x, 0., vSpot.y), cameraPosition), k = uLawn * (1. - smoothstep(70., 210., far)) * (1. - keen * smoothstep(60., 110., far)); if (k > .003) { vec2 p = vec2(vSpot.x, -vSpot.y); float w = max(length(fwidth(p)) * .7, .0015); vec3 seen = photo(vSpot, vec2(1.3, 0.), vec2(0., 1.3));
      seen = pow(mix(vec3(dot(seen, vec3(.3, .59, .11))), seen, 1.), vec3(1.)); vec3 made = lie(${kind}, p, vec2(p.x * .8727 - p.y * .4883, p.x * .4883 + p.y * .8727), w, seen);
      if (uBeyond > .5) made = mix(graded(found, .42, 1.35, .75) * .66 * mix(1., grit(0, p / 2.6), .5) * mix(1., grit(1, p / 13.), .4), made, max(.3, smoothstep(.25, .6, greenness(seen))));   // outside the city streets are only in the photo
      found = mix(found, made, k); } }
    ${kind === GREEN ? '' : `if (uBeyond < 0.) { float k = -uBeyond * (1. - smoothstep(120., 420., distance(vec3(vSpot.x, 0., vSpot.y), cameraPosition))); if (k > .003) { vec2 p = vec2(vSpot.x, -vSpot.y); found = mix(found, vec3(.150, .150, .148) * mix(1., grit(0, p / 2.6), .55) * mix(1., grit(1, p / 13.), .45), k); } }   /* the streets are still on their way: asphalt, not the crowns of trees in the photo */`}
    ${kind === GREEN ? 'found = dry(found, vec2(vSpot.x, -vSpot.y), meadow(photo(vSpot, vec2(60., 0.), vec2(0., 60.))));' : ''} found = lofty(found, vec2(vSpot.x, -vSpot.y), ${kind === GREEN ? '1.' : '0.'});` });   // from the air, grass and the ground of woods are deeper than in the photos
export const TELL = { YARD, GREEN, DECK };

const FINISH = `uniform float uHazeNear, uHazeFar; uniform vec3 uHaze, uTone; ${AIR} vec3 finish(vec3 c, vec3 ray, vec3 lit) { c = mix(c * wetOn(1.), vec3(.72, .74, .78), snowOn(cameraPosition + ray, 1.)); return mix(aired(film(c * uTone) * lit, ray), uHaze, smoothstep(uHazeNear, uHazeFar, length(ray))); } vec3 finish(vec3 c, vec3 ray) { return finish(c, ray, vec3(1.)); }`;
const flatVertex = 'attribute vec4 about; varying vec2 vAt; varying vec3 vWorld; varying vec4 vAbout; void main() { vAt = vec2(position.x, -position.z); vAbout = about; vec4 w = modelMatrix * vec4(position, 1.); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }';
/** Grass wears off where people cut the corner: how near a place is to paving, from the plan. */
const WORN = `uniform sampler2D uPlan; uniform vec3 uPlanAt; float paving(vec2 xz) { vec2 u = (xz - uPlanAt.xy) / ${PLAN}. + .5; return int(texelFetch(uPlan, ivec2(vec2(u.x, 1. - u.y) * ${FINE}.), 0).r * 255. + .5) == ${STREET} ? 1. : 0.; }
  float worn(vec2 xz, float w) { if (w > .09 || max(abs(xz.x - uPlanAt.x), abs(xz.y - uPlanAt.y)) > ${PLAN / 2 - 2}.) return 0.; vec2 p = vec2(xz.x, -xz.y); float r = .16 + 1.1 * smoothstep(.45, .8, cloudy(p / 6.)) * cloudy(p / 1.1), turn = 6.283 * dice(floor(p * 40.)); float n = 0.; for (int i = 0; i < 4; i++) { float a = turn + 1.5708 * float(i); n += paving(xz + vec2(cos(a), sin(a)) * r * (.6 + .13 * float(i))); } return smoothstep(0., 2., n) * (1. - smoothstep(.04, .09, w)); }`;
/** Headstones beyond the reach of the solid ones (see stones(), which has the same rows): painted on the lawn as they cover it when seen from the camera, each with its shadow. `px`: metres to a pixel, across the view. */
const GRAVED = `
  /** The first stone on the way back from the ground at p, where a step of 1 m up goes s metres along: how much of the pixel it fills, and its number. */
  vec2 graven(vec2 p, vec2 s, float px) {
    float z = s.y < 0. ? min(s.y, -.02) : max(s.y, .02), side = sign(z), was = 0., on = 0., row = z > 0. ? ceil((p.y - z - 1.3) / 2.6) : floor((p.y - z - 1.3) / 2.6);
    for (int k = 0; k < 3 && on < .95; k++, row += side) {
      float h = (p.y - 1.3 - 2.6 * row) / z; if (h < -px) break; float x = p.x - s.x * h, tile = floor(x / 13.), i = floor((x - tile * 13. - .25) / 1.5), own = dice(vec2(i + 8. * tile, row)), big = fract(own * 37.), wide = .26 + .20 * big, high = own > .93 ? 1.4 : .6 + .45 * fract(own * 91.); if (own < .16 || i < 0. || i > 7.) continue;
      float t = clamp((wide - abs(x - tile * 13. - 1. - 1.5 * i)) / px + .5, 0., 1.) * min(1., 2. * wide / px) * clamp((high - h) / px + .5, 0., 1.) * clamp(h / px + .5, 0., 1.) * min(1., high / px); if (t > on) { on = t; was = own; }
    } return vec2(on, was);
  }
  vec3 graves(vec3 c, vec3 at, float px) {
    vec3 d = at - cameraPosition; float far = length(d), there = smoothstep(86., 108., far) * (1. - smoothstep(.5, 1.4, px)); if (there <= 0.) return c; vec2 s = d.xz / max(-d.y, .06 * far);
    if (uSunWay.y > .05) c *= 1. - .45 * there * graven(at.xz, -uSunWay.xz / max(uSunWay.y, .2), max(px, .12)).x;
    vec2 g = graven(at.xz, s, px); float lit = max(-sign(d.z) * uSunWay.z, 0.); return mix(c, (g.y < .45 ? vec3(.40, .39, .37) : g.y < .70 ? vec3(.25, .245, .24) : g.y < .84 ? vec3(.34, .24, .21) : vec3(.10, .10, .105)) * (.62 + .60 * lit), g.x * there);
  }`;
const flatFragment = `${PHOTO} ${SURFACE} ${LOFTY} ${FINISH} ${FALLEN} ${WORN} ${GRAVED} uniform float uLawn; varying vec2 vAt; varying vec3 vWorld; varying vec4 vAbout;
  void main() {
    float far = distance(vWorld, cameraPosition), a = uLawn * (1. - smoothstep(330., 560., far)); if (a <= .003) discard; int kind = int(vAbout.x + .5); float turn = vAbout.y / 256. * 3.14159265, w = max(length(fwidth(vAt)) * .7, .0015); vec2 p = vAt, d = vec2(cos(turn), sin(turn)), q = vec2(dot(p, d), dot(p, vec2(-d.y, d.x)));
    if (vAbout.z > 0.) { float e = vAbout.z / 255.; if (kind == ${EARTH} || kind == ${GRAVEL} || kind == ${SAND}) e += (cloudy(p * 2.1) - .5) * .9; a *= 1. - smoothstep(kind == ${PAVED} ? .97 : .62, 1., e); }
    else if (kind <= ${ROUGH} || kind == ${SAND}) a *= 1.; bool painted = kind == ${COURT} || kind == ${RUBBER}; float soft = painted ? .8 : 1.3;
    vec3 seen = photo(vWorld.xz, vec2(soft, 0.), vec2(0., soft)), c = lie(kind == ${PARKLAND} ? ${GREEN} : kind, p, q, w, seen); if (kind == ${GRAVES}) c = graves(c, vWorld, max(min(length(dFdx(vWorld.xz)), length(dFdy(vWorld.xz))), .004)); float k = (1. - smoothstep(160., 480., far)) * (1. - .8 * smoothstep(60., 260., cameraPosition.y)); if (k < 1.) c = mix(groundAbove(photo(vWorld.xz, dFdx(vWorld.xz), dFdy(vWorld.xz)), kind == ${TURF} || kind == ${FIELD} ? above() : lawnAbove(photo(vWorld.xz, vec2(10., 0.), vec2(0., 10.)))), c, k); if (kind <= ${FIELD} || kind == ${TURF} || kind == ${CLAY} || kind == ${PARKLAND}) c = dry(c, vec2(vWorld.x, -vWorld.z), kind == ${PARKLAND} ? meadow(photo(vWorld.xz, vec2(60., 0.), vec2(0., 60.))) : 1.); if (!painted) c = lofty(c, p, kind == ${WOODS} ? 0. : 1.); if (kind <= ${FIELD} || kind == ${PARKLAND}) { float t = worn(vWorld.xz, w); if (t > 0.) c = mix(c, vec3(.118, .088, .058) * mix(1., mild(0, p / 1.4), .8) * (.8 + .4 * cloudy(p * 3.)), t * .8); } if (kind != ${POOL}) c = strewn(c, vWorld.xz, w);
    gl_FragColor = vec4(finish(c, vWorld - cameraPosition), a);
    #include <colorspace_fragment>
  }`;

const markVertex = `attribute vec4 place; attribute vec3 sort; varying vec2 vOn, vAt; varying vec3 vSort, vWorld; varying float vLong; void main() { float c = cos(place.z), s = sin(place.z); vec2 on = position.xy * vec2(place.w, sort.y), at = place.xy + vec2(on.x * c - on.y * s, on.x * s + on.y * c); vOn = on; vAt = at; vSort = sort; vLong = place.w; vec4 w = modelMatrix * vec4(at.x, 0., -at.y, 1.); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;
const markFragment = `uniform float uDay, uLawn; ${SURFACE} ${FINISH} varying vec2 vOn, vAt; varying vec3 vSort, vWorld; varying float vLong; float w;
  float line(float d, float wide) { return clamp((wide * .5 - abs(d)) / w + .5, 0., 1.) * min(1., wide * 2.4 / w); }   // 2.4: a painted line is far lighter than the court, so from 100 m it still reads at a pixel of twice its width (job 234)
  float only(float d) { return clamp(d / w + .5, 0., 1.); }   // 1 where d is above 0
  float ring(vec2 p, float r, float wide) { return line(length(p) - r, wide); }
  float frame(vec2 p, vec2 h, float wide) { vec2 d = abs(p) - h; return max(line(d.x, wide) * only(wide * .5 - d.y), line(d.y, wide) * only(wide * .5 - d.x)); }
  void main() {
    float far = distance(vWorld, cameraPosition), a = uLawn * (1. - smoothstep(300., 520., far)); if (a <= .003) discard; int kind = int(vSort.x + .5); vec2 p = vOn, h = vec2(vLong, vSort.y) * .5 - .15; w = max(length(fwidth(vOn)) * .7, .002); float on = 0.; vec3 c = vec3(.66, .66, .63); float grass = 0.;
    if (kind == ${FULL} || kind == ${HALF}) { vec2 e = p; float H = h.x; if (kind == ${FULL}) { on = max(frame(p, h, .05), line(p.x, .05) * only(h.y - abs(p.y))); on = max(on, ring(p, 1.8, .05)); e.x = abs(p.x); } else { e.x = -p.x; on = line(e.x - H + .05, .05) * only(h.y - abs(p.y)); }
      float b = H - e.x, key = 5.8, half_ = 1.83, R = min(6.1, h.y - .45); on = max(on, max(line(abs(e.y) - half_, .05) * only(key - b) * only(b), line(b - key, .05) * only(half_ - abs(e.y)))); on = max(on, ring(vec2(b - key, e.y), 1.83, .05) * only(b - key)); on = max(on, ring(vec2(b - 1.575, e.y), R, .05) * only(b - 1.575)); on = max(on, line(abs(e.y) - R, .05) * only(1.575 - b) * only(b)); }
    else if (kind == ${TENNIS}) { on = max(frame(p, h, .06), line(abs(p.y) - 4.115, .05) * only(h.x - abs(p.x))); on = max(on, line(abs(p.x) - 6.4, .05) * only(4.115 - abs(p.y))); on = max(on, line(p.y, .05) * only(6.4 - abs(p.x))); }
    else if (kind == ${HANDBALL}) { float b = h.x - p.x; float W = min(3.05, h.y); on = max(line(abs(p.y) - W, .05) * only(10.36 - b), line(b - 4.88, .05) * only(W - abs(p.y))); on = max(on, line(b - 10.36, .05) * only(W - abs(p.y))); }
    else if (kind == ${VOLLEY}) on = max(frame(p, h, .05), line(abs(p.x) - 3., .05) * only(h.y - abs(p.y)));
    else if (kind == ${SOCCER}) { grass = 1.; vec2 e = vec2(h.x - abs(p.x), abs(p.y)); float B = min(20.15, h.y * .62), D = min(16.5, h.x * .32); on = max(frame(p, h, .11), line(p.x, .11) * only(h.y - abs(p.y))); on = max(on, ring(p, min(9.15, h.y * .3), .11)); on = max(on, max(line(e.y - B, .11) * only(D - e.x) * only(e.x), line(e.x - D, .11) * only(B - e.y))); on = max(on, max(line(e.y - 9.16, .11) * only(5.5 - e.x) * only(e.x), line(e.x - 5.5, .11) * only(9.16 - e.y))); on = max(on, 1. - only(length(vec2(e.x - 11., e.y)) - .13)); }
    else if (kind == ${FOOTBALL}) { grass = 1.; float s = p.x / 4.572; on = max(frame(p, h, .11), line((s - floor(s + .5)) * 4.572, .10) * only(h.y - abs(p.y)) * only(h.x - 9.1 - abs(p.x))); float t = p.x / .9144; on = max(on, line((t - floor(t + .5)) * .9144, .10) * line(abs(p.y) - 6.5, .6) * only(h.x - 9.1 - abs(p.x))); }
    else { float B = vSort.z, k = .70710678; vec2 e = vec2(p.x + B * k, p.y), f = vec2(e.x + e.y, e.x - e.y) * k; on = 0.; vec2 m = abs(f - vec2(B * .5)) - B * .5;   // f: along the two foul lines, from home plate
      on = max(line(f.x, .06) * only(f.y) * only(B * 1.35 - f.y), line(f.y, .06) * only(f.x) * only(B * 1.35 - f.x)) * .75; vec2 s1 = f - vec2(B - .2, .2), s2 = f - vec2(.2, B - .2), s3 = f - vec2(B); for (int i = 0; i < 3; i++) { vec2 s = abs(i == 0 ? s1 : i == 1 ? s2 : s3) - .22; on = max(on, 1. - only(max(s.x, s.y))); } on = max(on, 1. - only(max(abs(e.x) - .24, abs(e.y) - .22)));
      float mound = 1. - smoothstep(1.9, 2.5, length(f - vec2(B * .5)) + cloudy(vAt * 2.) * .3); if (mound > on) { c = vec3(.290, .165, .095) * mix(1., grit(0, vAt / 2.1), .4); on = max(on, mound); } }
    float worn = grit(1, vAt / 5.1) * .55 + grit(0, vAt / 1.7) * .45; a *= on * (1. - (grass > 0. ? .35 : .72) * smoothstep(.72, .42, worn + (cloudy(vAt / 2.7) - .5) * .4)) * .9; if (a < .004) discard;
    gl_FragColor = vec4(finish(c, vWorld - cameraPosition), a);
    #include <colorspace_fragment>
  }`;

const edgeVertex = 'attribute vec4 about; varying vec3 vWorld; varying vec4 vAbout; void main() { vAbout = about; vec4 w = modelMatrix * vec4(position, 1.); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }';
const edgeFragment = `uniform float uDay, uLawn, uWind; uniform sampler2D uCoast; uniform vec4 uShoreBox; ${SURFACE} ${FINISH} ${SURF} varying vec3 vWorld; varying vec4 vAbout;
  void main() {
    float far = distance(vWorld, cameraPosition), a = uLawn * (1. - smoothstep(500., 850., far)); if (a <= .003) discard; int kind = int(vAbout.x + .5); vec2 p = vec2(vAbout.z, vAbout.w); float w = max(length(fwidth(p)) * .7, .002); vec3 c;
    if (kind == 3) {
      vec2 dx = dFdx(vWorld.xz), dy = dFdy(vWorld.xz), out_ = vec2(dFdx(p.y) * dy.y - dFdy(p.y) * dx.y, dFdy(p.y) * dx.x - dFdx(p.y) * dy.x); out_ *= sign(dx.x * dy.y - dx.y * dy.x) / max(length(out_), 1e-9);   // straight out to sea
      vec2 at = (vWorld.xz + out_ * (9. - p.y) - uShoreBox.xy) * uShoreBox.z; if (uShoreBox.w > 0. && max(abs(at.x - .5), abs(at.y - .5)) < .5 && textureLod(uCoast, vec2(at.x, 1. - at.y), 0.).r > .5) discard;   // a pier begins here
      vec4 s = surf(vWorld.xz, p.y, uWind); c = s.rgb; a *= s.a;
    }
    else if (kind == 1) {   // p.y is metres from the edge of the land out to sea: wet ground, thin water, and two rows of foam that come and go
      float go = uWind * .55, m = p.y + 1.1 * (cloudy(vec2(p.x / 5., 3.)) - .5) + .5 * (cloudy(vec2(p.x / 1.3, 9.)) - .5), run = -.7 + 1.1 * sin(go + 2.5 * cloudy(vec2(p.x / 23., 1.))), wet = smoothstep(-3.6, -2.2, m) * (1. - smoothstep(run - .1, run + .1, m)), thin = smoothstep(run - .1, run + .1, m) * (1. - smoothstep(2.5, 6., m));
      float next = 2.6 + .9 * sin(go * .8 + 2. + 2. * cloudy(vec2(p.x / 17., 5.))), lace = smoothstep(.40, .62, cloudy(vec2(p.x * 1.4, m * 2.6 - go)) * .6 + cloudy(vec2(p.x * 5., m * 7.)) * .4), foam = max(smoothstep(.0, .12, m - run) * (1. - smoothstep(.10, .85, m - run)) * mix(lace, 1., .45), .7 * smoothstep(.55, .0, abs(m - next)) * lace * step(.35, cloudy(vec2(p.x / 9., 2.)) + .1));
      c = mix(vec3(.150, .122, .085), vec3(.085, .125, .120), step(run, m)); c = mix(c, vec3(.66, .69, .67), foam); a *= max(max(wet * .62, thin * mix(.92, .62, smoothstep(.6, 3., m))), foam * .92) * (1. - smoothstep(160., 420., far));
    }
    else {
      if (kind == 0 && uShoreBox.w > 0.) { vec3 n = cross(dFdx(vWorld), dFdy(vWorld)); if (dot(n, cameraPosition - vWorld) < 0.) n = -n; vec2 at = (vWorld.xz + normalize(n.xz + 1e-6) * 3.5 - uShoreBox.xy) * uShoreBox.z; if (max(abs(at.x - .5), abs(at.y - .5)) < .5 && textureLod(uCoast, vec2(at.x, 1. - at.y), 0.).r > .5) discard; }   // land on the other side as well: a seam of the map, or the root of a pier
      float down = p.y / 1.7; if (kind == 2) { float pile = abs(fract(p.x / 2.6) - .5) * 2.6, on = 1. - smoothstep(.17 - w, .17 + w, pile), beam = 1. - smoothstep(.42 - w, .42 + w, p.y); c = mix(vec3(.012, .016, .018), vec3(.105, .080, .058) * (1. - .75 * smoothstep(.05, .18, pile)) * mix(1., grit(1, p / vec2(1.3, 3.)), .6), on); c = mix(c, vec3(.27, .26, .24) * mix(1., grit(2, p / 2.), .6), beam); }
      else { float steel = step(.45, dice(vec2(vAbout.y, 3.))), rib = abs(fract(p.x / .9) - .5) * 2.; vec3 sheet = vec3(.115, .075, .052) * (.62 + .6 * smoothstep(.35, .62, rib)) * mix(1., grit(1, p / vec2(2.2, 3.)), .8), slab = vec3(.255, .245, .225) * mix(1., grit(2, p / 2.4), .7) * (1. - .4 * gap(p.x, 6., .04, w)); c = mix(slab, sheet, steel); c = mix(c, vec3(.34, .33, .31) * mix(1., grit(2, p / 1.9), .5), 1. - smoothstep(.34 - w, .34 + w, p.y)); }
      float weed = smoothstep(.45, .75, down + .25 * (cloudy(p * vec2(1.7, 4.)) - .5)); c = mix(c, vec3(.030, .040, .022), weed * .85); c *= mix(1., .55, down);
      float mark = down + .10 * (cloudy(vec2(p.x / 2.3, 1.)) - .5) + .05 * (cloudy(p * vec2(6., 9.)) - .5), shells = smoothstep(.30, .38, mark) * (1. - smoothstep(.42, .52, mark)); c = mix(c, vec3(.33, .32, .28) * (.7 + .5 * cloudy(p * vec2(9., 14.))), shells * .55 * (1. - smoothstep(.02, .2, w)));   // the tide line: a pale band of shells where high water stands, weed below it
      c *= mix(1., .62, smoothstep(.84, .95, down + .035 * sin(uWind * 1.1 + p.x * .7) + .02 * sin(uWind * 1.9 + p.x * 2.3)));   // wet from the last wave
    }
    gl_FragColor = vec4(finish(c, vWorld - cameraPosition), a);
    #include <colorspace_fragment>
  }`;

// --- things -------------------------------------------------------------------------------------------------------------
//             bench lamp climber swings spring seesaw hoop net net wall goal backstop table mesh low iron hoops boards stone hedge guard bush flowers reeds fern boulder
const CLOSE = [60, 70, 75, 70, 35, 40, 70, 60, 60, 60, 60, 80, 40, 40, 34, 40, 30, 40, 1, 40, 40, 34, 24, 24, 22, 45, 40, 40], REACH = [200, 340, 360, 320, 170, 200, 330, 230, 230, 420, 330, 420, 190, 330, 240, 230, 130, 240, 300, 240, 260, 170, 90, 110, 80, 210, 200, 170];   // metres from the camera: the detailed shape, any shape
const NEARBY = 900, FURTHER = 5200, LUMP = [BUSH, FLOWERS, REEDS, FERN, BOULDER];
const BRIGHT = ['#c8321f', '#1d63ad', '#e0a313', '#2b8a4a', '#d9641c', '#5b3d91', '#1f9aa0', '#8a9298'], BLOOM = ['#d8416b', '#e7c93a', '#f1efe6', '#a24fb5', '#e2702a', '#c92a2a', '#6f77d6', '#f0b3c6'];
const PLACE = `attribute vec4 spot; attribute vec4 tint; attribute vec3 leaf; varying vec4 vTint; varying vec3 vOwn, vLeaf, vWhere; varying vec2 vSeed; uniform float uWind;
  vec3 turned(vec3 p) { float c = cos(spot.z), s = sin(spot.z); return vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s); }`;
/** All kinds share one drawing program, which takes a phone less memory than one for each: a fence is stretched, a plant grows and sways. */
const settle = `float made = floor(tint.a * 255. + .5), own = spot.w, seed = own / 255.; vec3 shape = position;
  if (uKind >= ${MESH} && uKind <= ${GUARD}) { float reach = own / 64.; if (shape.z > .5) shape.z += reach - 1.; else if (shape.z > .06) shape.z *= reach; seed = fract(spot.x * .173 + spot.y * .311); }
  else if (uKind == ${WALL}) { shape.z *= own / 20.; seed = .5; }
  else if (uKind >= ${BUSH} && uKind < ${BASKET}) { shape *= uSize * (.72 + .62 * fract(seed * 7.3)); shape.y *= .85 + .4 * fract(seed * 3.1); }`, SOFT = `uKind >= ${BUSH} && uKind < ${BOULDER} || uKind == ${HEDGE}`;

const EACH = '(floor(spot.w / 256.) * .07)';   // for what stands on hills: its own height comes with it, in steps of 7 cm
function material(kind, uniforms, depth, lift = 0) {
  const each = lift === EACH, own = { uKind: { value: kind }, uSize: { value: { [BUSH]: 1.05, [REEDS]: 1.1, [FERN]: 1.1, [BOULDER]: .95 }[kind] || 1 }, uLift: { value: each ? 0 : lift } };
  const m = depth ? new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }) : new THREE.MeshLambertMaterial({ side: THREE.DoubleSide, alphaToCoverage: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
  m.customProgramCacheKey = () => 'lawn' + (depth ? 'd' : '') + (each ? 'e' : '');
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uniforms, own); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\n#define RAILS ${MESH}\n#define GUARDS ${GUARD}\nuniform int uKind; uniform float uSize, uLift; ${PLACE}`).replace('#include <beginnormal_vertex>', depth ? '' : 'vec3 objectNormal = turned(normal);').replace('#include <begin_vertex>', `${each ? settle.replace('own = spot.w', 'own = mod(spot.w, 256.)') : settle}
      ${depth ? `if (made == ${OF.LINKS}. || made == ${OF.PICKETS}. || made == ${OF.NET}. || made == ${OF.PETALS}.) shape = vec3(0.);` : ''} vOwn = shape; vec3 transformed = turned(shape) + vec3(spot.x, ${each ? EACH : 'uLift'}, spot.y); if (${SOFT}) transformed.xz += vec2(.05, .035) * shape.y * sin(uWind * 1.7 + spot.x * .7 + shape.x * 3.); vTint = vec4(tint.rgb, made); vLeaf = leaf; vSeed = vec2(seed, own); vWhere = transformed + modelMatrix[3].xyz;`);
    if (depth) { s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nprecision highp sampler2DArray; uniform lowp sampler2DArray uLeaves; varying vec4 vTint; varying vec3 vLeaf;').replace('#include <alphatest_fragment>', `if (vTint.a > ${OF.LEAVES}. - .5 && vTint.a < ${OF.LEAVES}. + .5 && texture(uLeaves, vLeaf).a < .4) discard; if (vTint.a > ${OF.REED}. - .5 && vTint.a < ${OF.REED}. + .5 && fract(vLeaf.x * 7.) > .4) discard;`); return; }
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nprecision highp sampler2DArray; uniform lowp sampler2DArray uLeaves; uniform sampler2DArray uGround; uniform int uKind; uniform float uDay; uniform vec3 uPaints[${BRIGHT.length}], uBlooms[${BLOOM.length}]; varying vec4 vTint; varying vec3 vOwn, vLeaf, vWhere; varying vec2 vSeed; ${NOISE} ${READ}
      float gritty(int l, vec2 p) { return texture(uGround, vec3(p, float(l))).r * 2.; } float thread(float x, float every, float wide, float w) { float d = abs(fract(x / every + .5) - .5) * every; return clamp((wide * .5 - d) / w + .5, 0., 1.); }`)
      .replace('#include <color_fragment>', `int made = int(vTint.a + .5); vec3 base = pow(vTint.rgb, vec3(2.2)), glow = vec3(0.), ruffle = vec3(0.); float solid = 1., night = 1. - uDay, w = max(length(fwidth(vOwn)) * .7, .0008); vec2 face = vec2(vOwn.z, vOwn.y);
        if (made == ${OF.PAINT}) base *= uPaints[int(vSeed.x * 7.99)]; else if (made == ${OF.PAINT2}) base *= uPaints[int(fract(vSeed.x * 5.37 + .31) * 7.99)];
        else if (made == ${OF.LINKS}) { vec2 d = vec2(face.x + vOwn.x + face.y, face.x + vOwn.x - face.y); float t = max(thread(d.x, .078, .0065, w), thread(d.y, .078, .0065, w)); solid = mix(t, .20, smoothstep(.012, .035, w)); }
        else if (made == ${OF.PICKETS}) { float t = thread(face.x, .115, .018, w); solid = mix(t, .30, smoothstep(.03, .08, w)); }
        else if (made == ${OF.NET}) { float t = max(thread(face.x + vOwn.x, .055, .005, w), thread(face.y, .055, .005, w)); solid = mix(t, .28, smoothstep(.010, .028, w)); }
        else if (made == ${OF.LEAVES}) { vec4 t = texture(uLeaves, vLeaf, -.5); solid = clamp((t.a - .40) / max(fwidth(t.a), .12) + .5, 0., 1.); vec3 l = readLeaf(t.rgb); base = mix(base, vec3(.075, .052, .034), step(.62, l.z)) * l.x * (.62 + .76 * l.y); base *= mix(vec3(.62, .78, .62), vec3(.98, .90, .75), vSeed.x) * mix(.35, 1.05, clamp(vOwn.y / .6, 0., 1.)); }
        else if (made == ${OF.BODY}) { vec3 l = readLeaf(texture(uLeaves, vLeaf).rgb); float near = 1. - smoothstep(.012, .06, w); if (abs(dot(normalize(vNormal), normalize(vViewPosition))) < .42 * (1. - l.y) * near) solid = 0.; base *= mix(vec3(.72, .92, .75), vec3(1.10, 1.0, .92), vSeed.x) * mix(2.20, l.x * mix(.10, 1.05, smoothstep(.15, .85, l.y)), near) * (.55 + .8 * cloudy(vec2(vOwn.x + vOwn.y * 1.3, vOwn.z - vOwn.y) * 5.)); ruffle = mix(.5, 1.1, near) * (vec3(l.y, fract(l.y * 7.3), fract(l.y * 3.7)) - .5); }
        else if (made == ${OF.PETALS}) { vec2 g = vLeaf.xy * 4., i = floor(g), f = g - i - .5 - .22 * vec2(dice(i + vSeed.x * 91.) - .5, dice(i + vSeed.x * 47.) - .5); float r = length(f), a = atan(f.y, f.x); solid = 1. - smoothstep(.0, .10, r - .28 - .07 * cos(a * 5.)); if (dice(i + vSeed.x * 13.) < .35) solid = 0.; vec2 bed = floor(vWhere.xz / 5.); base = mix(uBlooms[int(dice(bed) * 7.99)], vec3(.60, .42, .05), 1. - smoothstep(.05, .10, r)) * .85; base *= 1. - .6 * night; }
        else if (made == ${OF.REED}) { float x = vLeaf.x * 9. + vLeaf.y * (vSeed.x - .5) * 2., i = floor(x), f = abs(x - i - .5), up = 1. - vLeaf.y, tall = .55 + .45 * dice(vec2(i, vSeed.x * 33.)); solid = step(up, tall) * (1. - smoothstep(.32, .42, f + .30 * up / tall)); base *= mix(.22, .85, up) * (.6 + .6 * dice(vec2(i, 2.))) * mix(vec3(1.), vec3(1.3, 1.1, .8), smoothstep(.7, 1., up / tall) * .6); }
        else if (made == ${OF.WOOD}) base *= mix(1., gritty(1, vec2(vOwn.z * .35, (vOwn.y + vOwn.x) * 3.)), .5) * (uKind == ${MESH + 4} ? 1. - .55 * thread(vOwn.z, .14, .012, w) : 1.);
        else if (made == ${OF.MASONRY}) { vec2 s = vec2(vWhere.x + vWhere.z, vOwn.y) / vec2(.62, .26); s.x += .5 * mod(floor(s.y), 2.) + .3 * dice(vec2(floor(s.y), 4.)); vec2 i = floor(s), f = (s - i) * vec2(.62, .26); float joint = max(1. - smoothstep(.008, .02 + w, min(f.x, .62 - f.x)), 1. - smoothstep(.008, .02 + w, min(f.y, .26 - f.y))); base *= (.78 + .44 * dice(i)) * mix(1., gritty(1, vec2(vWhere.x + vWhere.z, vOwn.y)), .6) * (1. - .45 * joint); }
        else if (made == ${OF.CONCRETE}) { base *= mix(1., gritty(2, vec2(vOwn.z + vOwn.x, vOwn.y) / 2.3), .6) * mix(1., gritty(1, vec2(vOwn.z, vOwn.y) / 6.), .5); if (uKind == ${WALL} && vOwn.y < 1.2) base *= .9; }
        else if (made == ${OF.PLANKS}) { vec2 q = vLeaf.xy, i = vec2(floor(q.x / .30), 0.); i.y = floor(q.y / 2.7 + dice(vec2(i.x, 7.))); float along = abs(fract(q.y / 2.7 + dice(vec2(i.x, 7.)) + .5) - .5) * 2.7; base *= (.82 + .30 * dice(i)) * mix(1., gritty(2, q / 1.9), .6) * (1. - .6 * max(thread(q.x, .30, .012, w), clamp((.006 - along) / w + .5, 0., 1.))); float lamp_ = abs(fract(q.y / 5.) - .5) * 5.; glow = base * vec3(1.5, 1.05, .62) * night * (.16 + .22 * exp(-lamp_ * lamp_ * .55)); }
        else if (made == ${OF.SOIL}) { vec2 q = vWhere.xz; float moss = smoothstep(.35, .65, cloudy(q * 1.3) * .6 + cloudy(q * 5.) * .4); base = mix(base * (.5 + .7 * cloudy(q * 7.)), vec3(.050, .078, .024) * (.5 + .9 * cloudy(q * 9.)), moss); base = mix(base, mix(vec3(.085, .125, .040), vec3(.21, .17, .085), smoothstep(.4, .7, cloudy(q * .35))) * (.55 + .9 * cloudy(q * 2.2)), smoothstep(110., 200., length(vViewPosition))); }
        else if (made == ${OF.TURF}) { vec2 q = vWhere.xz; float near = 1. - smoothstep(.01, .06, w); base *= (.45 + .55 * cloudy(q * .55) + .55 * cloudy(q * 2.3)) * mix(1., .55 + .9 * cloudy(q * 31.), near); base = mix(base, base * vec3(1.25, 1.05, .8), smoothstep(.45, .7, cloudy(q * .31 + 9.))); }
        else if (made == ${OF.SLAB}) { vec2 q = vWhere.xz + vOwn.y * vec2(.7, .7); float near = 1. - smoothstep(.01, .06, w); base *= (.86 + .28 * cloudy(q * .9)) * mix(1., gritty(2, q / 2.3), .6 * near); }
        else if (made == ${OF.ROCK}) base *= mix(1., gritty(1, vWhere.xz * .5 + vOwn.y), .8) * (.75 + .5 * cloudy(vWhere.xz * 1.9)) * mix(.55, 1., clamp(vOwn.y * 3., 0., 1.));
        else if (made == ${OF.LIGHT}) { base *= .8; glow = vec3(1.35, 1.05, .66) * night; }
        if (uKind >= ${BUSH} && uKind < ${BOULDER} && made != ${OF.PETALS} || uKind == ${HEDGE}) base = mix(vec3(dot(base, vec3(.3, .59, .11))), base, .88) * .66; if (solid < .06) discard; diffuseColor.rgb = base * mix(vec3(.17, .20, .28), vec3(1.), uDay); diffuseColor.a = solid;`)
      .replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>\nif (${SOFT}) normal = normalize(normalize(vNormal) + ruffle);`)
      .replace('#include <opaque_fragment>', `if (made == ${OF.METAL} || made == ${OF.PAINT} || made == ${OF.PAINT2}) { vec3 v = normalize((vec4(-vViewPosition, 0.) * viewMatrix).xyz), n = normalize((vec4(normal, 0.) * viewMatrix).xyz), r = reflect(v, n); outgoingLight += uDay * .09 * smoothstep(-.1, .9, r.y) * (1. - outgoingLight); }
        glow += base * vec3(1., .66, .34) * night * .05; outgoingLight += glow;\n#include <opaque_fragment>`);
  }; return m;
}

// --- a patch repeated round the camera ------------------------------------------------------------------------------------
const PLANTED = `uniform sampler2D uPlan; uniform vec3 uPlanAt; attribute vec2 patch_; varying vec3 vColour; varying vec3 vWorld;
  /** What the ground is at a place: the numbers of lawn-shapes.js and 1, or those at the top of lawns.js. */
  int ground(vec2 xz) { vec2 u = (xz - uPlanAt.xy) / ${PLAN}. + .5; if (min(u.x, u.y) < 0. || max(u.x, u.y) > 1.) return 0; return int(texelFetch(uPlan, ivec2(vec2(u.x, 1. - u.y) * ${FINE}.), 0).r * 255. + .5); }`;
const shaded = { vertex: '\n#include <common>\n#include <shadowmap_pars_vertex>\n', world: 'vec3 transformedNormal = normalize(mat3(viewMatrix) * vec3(0., 1., 0.)); vec4 worldPosition = vec4(at, 1.);\n#include <shadowmap_vertex>\n', fragment: '\n#include <common>\n#include <packing>\n#include <bsdfs>\n#include <lights_pars_begin>\n#include <shadowmap_pars_fragment>\n#include <shadowmask_pars_fragment>\n' + `${FINISH} ${SKYLIGHT} uniform vec3 uSunPart; uniform float uAmount;
  /** The light on level ground, the same as groundShade() in light.js gives the lawn around. */
  vec3 light(float sun) { sun *= cloudSun(vWorld); vec3 k = pow((1. - uSunPart) * openAt(vWorld) + uSunPart * sun, vec3(.71 + .13 * uFilm.x)); return mix(vec3(1. - uDark * (1. - sun)), mix(k, vec3(dot(k, vec3(.3, .59, .11))), .72), uAmount); }` };

/** Blades of grass: four to a tuft. They take their colour from lawn(), so they melt into the ground. */
function blades(step, side) {
  const P = [], K = [], n = side / step; let seed = 1; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { const x = (i + rnd()) * step, z = (j + rnd()) * step, own = rnd(); for (let b = 0; b < 4; b++) { const a = rnd() * 6.283, r = .05 * rnd(), bx = x + r * Math.cos(a), bz = z + r * Math.sin(a), t = rnd() * 6.283, lean = .25 + .6 * rnd(), high = .6 + .55 * rnd(); for (const [s, h] of [[-1, 0], [1, 0], [0, 1]]) { P.push(x, z, own); K.push(bx - x + s * .0065 * Math.cos(t), h * high, bz - z + s * .0065 * Math.sin(t), h ? Math.cos(a) * lean : 0); } } }
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('blade', new THREE.Float32BufferAttribute(K, 4)); return g;
}
const bladeVertex = `${PHOTO} ${NOISE} ${PLANTED} attribute vec4 blade; uniform float uLawn, uWind, uReach; varying float vUp; ${shaded.vertex}
  void main() {
    vec3 at = vec3(patch_.x + position.x, 0., patch_.y + position.y); float own = position.z, far = distance(at, cameraPosition), tall = 0.; vec2 map = vec2(at.x, -at.z); int k = far < uReach ? ground(at.xz) : 0;
    if (k == ${PARKLAND + 1}) k = ${PARK}; if (k == ${FIELD + 1}) tall = .055; else if (k == ${GRASS + 1} || k == ${GRAVES + 1}) tall = .115; else if (k == ${ROUGH + 1}) tall = .24 + .22 * own; else if (k == ${WOODS + 1}) tall = own < .3 ? .13 : 0.; else if (k == ${GARDEN + 1}) tall = own < .35 ? .12 : 0.; else if (k == ${OPEN} || k == ${PARK}) tall = .115;
    vec3 seen = vec3(0.); if (tall > 0.) { seen = photo(at.xz, vec2(1.3, 0.), vec2(0., 1.3)); if (k == ${OPEN} || k == ${PARK}) { float g = greenness(seen), L = dot(seen, vec3(.3, .59, .11)); if (k == ${PARK}) g = max(g, .75 * (1. - smoothstep(.16, .30, L))); tall *= step(.42, g + (own - .5) * .3) * (k == ${OPEN} ? 1.5 : 1.); } tall *= .55 + .9 * cloudy(map * .8); }
    tall *= uLawn * (1. - smoothstep(uReach * .45, uReach, far + own * uReach * .3)); vUp = blade.y; vColour = lawn(seen, map) * (.72 + .55 * own); if (k == ${ROUGH + 1}) vColour = mix(vColour, vec3(.20, .17, .075), .4);
    if (tall > .004) { float thick = 1. + far * .16; at.xz += vec2(blade.x, blade.z) * thick; float sway = .25 * sin(uWind * 1.6 + map.x * .35 + map.y * .21); at.y += blade.y * tall; at.xz += (vec2(blade.w, blade.w * fract(own * 9.)) + sway) * tall * blade.y; } vWorld = at; gl_Position = tall > .004 ? projectionMatrix * viewMatrix * vec4(at, 1.) : vec4(2., 2., 2., 1.); ${shaded.world}
  }`;
const bladeFragment = `uniform float uDay, uDark; varying vec3 vColour, vWorld; varying float vUp; ${shaded.fragment}
  void main() { gl_FragColor = vec4(finish(vColour * mix(.55, 1.75, vUp), vWorld - cameraPosition, light(getShadowMask())), 1.);
    #include <colorspace_fragment>
  }`;

/** Headstones in cemeteries: solid little shapes, with their middle in `foot`. */
function stones(side) {
  const P = [], N = [], F = [], I = [], box = (x, z, w, h, d, own) => { const o = P.length / 3; for (const [n, ps] of [[[0, 0, 1], [[-1, 0, 1], [1, 0, 1], [1, 1, 1], [-1, 1, 1]]], [[0, 0, -1], [[1, 0, -1], [-1, 0, -1], [-1, 1, -1], [1, 1, -1]]], [[1, 0, 0], [[1, 0, 1], [1, 0, -1], [1, 1, -1], [1, 1, 1]]], [[-1, 0, 0], [[-1, 0, -1], [-1, 0, 1], [-1, 1, 1], [-1, 1, -1]]], [[0, 1, 0], [[-1, 1, 1], [1, 1, 1], [1, 1, -1], [-1, 1, -1]]]]) { const q = P.length / 3; for (const [a, b, c] of ps) { P.push(a * w, b * h, c * d); N.push(...n); F.push(x, z, own); } I.push(q, q + 1, q + 2, q, q + 2, q + 3); } };
  // a piece that narrows upward, from half sizes w, d at height a to u, v at height b, around (px, pz) of the stone at x, z
  const taper = (x, z, px, pz, w, d, a, u, v, b, own) => { const at = (i, j, top) => [px + i * (top ? u : w), top ? b : a, pz + j * (top ? v : d)], lean = Math.hypot(b - a, w - u) || 1, quad = (n, ps) => { const q = P.length / 3; for (const c of ps) { P.push(...c); N.push(...n); F.push(x, z, own); } I.push(q, q + 1, q + 2, q, q + 2, q + 3); };
    quad([0, (w - u) / lean, (b - a) / lean], [at(-1, 1), at(1, 1), at(1, 1, 1), at(-1, 1, 1)]); quad([0, (w - u) / lean, -(b - a) / lean], [at(1, -1), at(-1, -1), at(-1, -1, 1), at(1, -1, 1)]); quad([(b - a) / lean, (w - u) / lean, 0], [at(1, 1), at(1, -1), at(1, -1, 1), at(1, 1, 1)]); quad([-(b - a) / lean, (w - u) / lean, 0], [at(-1, -1), at(-1, 1), at(-1, 1, 1), at(-1, -1, 1)]); if (u > .01) quad([0, 1, 0], [at(-1, 1, 1), at(1, 1, 1), at(1, -1, 1), at(-1, -1, 1)]); };
  // most are slabs; of the tall ones a third each are obelisks on a plinth, crosses, and tall slabs (made up: which grave has what)
  let s = 7; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647; for (let tile = 0; tile + 13 <= side + .01; tile += 13) for (let x = 1; x < 13; x += 1.5) for (let z = 1.3; z < side; z += 2.6) { const own = rnd(); if (own < .16) continue; const big = rnd(), X = tile + x + (rnd() - .5) * .3, Z = z + (rnd() - .5) * .12, high = rnd();
    if (own > .975) { const h = 2.3 + 1.6 * high, w = .2 + .06 * big; taper(X, Z, 0, 0, w + .16, w + .16, 0, w + .16, w + .16, .42, own); taper(X, Z, 0, 0, w, w, .42, w * .62, w * .62, h, own); taper(X, Z, 0, 0, w * .62, w * .62, h, 0, 0, h + w * 1.3, own); }
    else if (own > .955) { const h = 1.5 + .7 * high; taper(X, Z, 0, 0, .3, .2, 0, .26, .16, .3, own); taper(X, Z, 0, 0, .085, .07, .3, .085, .07, h, own); taper(X, Z, 0, 0, .34 + .1 * big, .07, h * .68, .34 + .1 * big, .07, h * .68 + .17, own); }
    else { box(X, Z, .24 + .2 * big, own > .93 ? 1.5 : .55 + .5 * high, .07 + .05 * big, own); if (big > .5) box(tile + x, z, .34 + .2 * big, .16, .17, own); } }
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('foot', new THREE.Float32BufferAttribute(F, 3)); g.setIndex(I); return g;
}
const stoneVertex = `${NOISE} ${PLANTED} attribute vec3 foot; uniform float uLawn, uReach; varying vec3 vN, vOwn; varying float vSeed; ${shaded.vertex}
  void main() { float c = .8727, s = .4883; vec2 mid = patch_ + foot.xy; float far = distance(vec3(mid.x, 0., mid.y), cameraPosition), up = far < uReach && ground(mid) == ${GRAVES + 1} ? uLawn * (1. - smoothstep(uReach * .8, uReach, far)) : 0.; vec3 at = vec3(mid.x, 0., mid.y) + vec3(position.x, position.y * up, position.z); vN = normal; vOwn = position; vSeed = foot.z; vWorld = at; gl_Position = up > .01 ? projectionMatrix * viewMatrix * vec4(at, 1.) : vec4(2., 2., 2., 1.); ${shaded.world} }`;
const stoneFragment = `precision highp sampler2DArray; uniform sampler2DArray uGround; uniform float uDay, uDark; uniform vec3 uSunAt; varying vec3 vWorld, vN, vOwn; varying float vSeed; ${shaded.fragment}
  void main() { vec3 c = vSeed < .45 ? vec3(.40, .39, .37) : vSeed < .70 ? vec3(.25, .245, .24) : vSeed < .84 ? vec3(.34, .24, .21) : vec3(.10, .10, .105); c *= .5 + texture(uGround, vec3((vOwn.xy + vOwn.zy) * .8 + vSeed * 9., 1.)).r; float sunny = max(dot(vN, uSunAt), 0.) * getShadowMask(); c *= 1.25 * mix(.6, 1., smoothstep(0., .25, vOwn.y));
    gl_FragColor = vec4(finish(c, vWorld - cameraPosition, light(min(1., 1.2 * sunny))), 1.);
    #include <colorspace_fragment>
  }`;

/** Shrubs for yards: where the photo is green, mostly within 3 m of something that is not, such as a wall or a path, and never where it is green for 13 m on all four sides, as in a park. */
function shrubs(side, fine) {
  const b = shape(BUSH, fine), N = b.position.count, P = [], n = [], F = [], L = [], I = []; let s = 11; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647;
  for (let q = 0; q < side * side / 9; q++) { const x = rnd() * side, z = rnd() * side, own = rnd(), k = .55 + 1.0 * rnd(), high = k * (.75 + .5 * rnd()), a = rnd() * 6.283, c = Math.cos(a), d = Math.sin(a), o = P.length / 3; for (let i = 0; i < N; i++) { const [X, Y, Z] = b.position.array.subarray(i * 3, i * 3 + 3), [u, v, w] = b.normal.array.subarray(i * 3, i * 3 + 3); P.push((X * c + Z * d) * k, Y * high, (Z * c - X * d) * k); n.push((u * c + w * d) / 127, v / 127, (w * c - u * d) / 127); F.push(x, z, own); L.push(...b.leaf.array.subarray(i * 3, i * 3 + 3)); } for (const i of b.index.array) I.push(o + i); }
  const g = new THREE.InstancedBufferGeometry(); for (const [name, list] of [['position', P], ['normal', n], ['foot', F], ['leaf', L]]) g.setAttribute(name, new THREE.Float32BufferAttribute(list, 3)); g.setIndex(I); return g;
}
const shrubVertex = `${PHOTO} ${NOISE} ${PLANTED} attribute vec3 foot, leaf; uniform float uLawn, uReach, uFrom, uWind; varying vec3 vN, vLeaf; varying float vUp; ${shaded.vertex}
  void main() { vec2 mid = patch_ + foot.xy; float far = distance(vec3(mid.x, 0., mid.y), cameraPosition), up = 0.; vec3 seen = vec3(0.); if (far < uReach && far >= uFrom && foot.z < .25 + .7 * cloudy(mid / 9.) && ground(mid) == ${OPEN} && ground(mid + .8) == ${OPEN} && ground(mid - .8) == ${OPEN}) { seen = photo(mid, vec2(1.3, 0.), vec2(0., 1.3)); float wide_ = 1., off = fract(foot.z * 29.) < .92 ? 3. : 13.; for (int k = 0; k < 4; k++) { float t = 1.5708 * float(k) + .49; wide_ *= step(.42, greenness(photo(mid + off * vec2(cos(t), sin(t)), vec2(1.3, 0.), vec2(0., 1.3)))); } up = step(.42, greenness(seen)) * (1. - wide_) * uLawn * (uFrom > 0. ? 1. - smoothstep(uReach * .75, uReach, far + foot.z * uReach * .2) : 1.); }
    vec3 at = vec3(mid.x, 0., mid.y) + position * up; at.xz += vec2(.04, .03) * position.y * sin(uWind * 1.7 + mid.x); vN = normal; vLeaf = leaf; vUp = position.y; vWorld = at; vColour = mix(vec3(.068, .118, .034), vec3(.112, .148, .046), foot.z) * (.8 + .5 * fract(foot.z * 17.)); gl_Position = up > .01 ? projectionMatrix * viewMatrix * vec4(at, 1.) : vec4(2., 2., 2., 1.); ${shaded.world} }`;
const shrubFragment = `precision highp sampler2DArray; uniform lowp sampler2DArray uLeaves; uniform float uDay, uDark; uniform vec3 uSunAt; varying vec3 vWorld, vN, vLeaf, vColour; varying float vUp; ${READ} ${shaded.fragment}
  void main() { vec4 t = texture(uLeaves, vLeaf, -.5); bool body = vLeaf.z > ${LITTER - .5}; vec3 l = readLeaf(t.rgb); if (body ? abs(dot(normalize(vN), normalize(cameraPosition - vWorld))) < .42 * (1. - l.y) : t.a < .42) discard; vec3 n = normalize(normalize(vN) + (body ? .9 * (vec3(l.y, fract(l.y * 7.3), fract(l.y * 3.7)) - .5) : vec3(0.))); float sunny = max(dot(n, uSunAt), 0.) * getShadowMask(), deep = smoothstep(-.05, .75, vUp);
    vec3 c = vColour * l.x * (body ? mix(.30, 1.25, smoothstep(.15, .85, l.y)) : .62 + .7 * l.y) * mix(.30, 1., deep);
    gl_FragColor = vec4(finish(c, vWorld - cameraPosition, light(min(1., 1.15 * sunny)) * mix(.55, 1., deep)), 1.);
    #include <colorspace_fragment>
  }`;

/** Triangles sorted by square kilometre: the new list, and for each square where its own begin, how many, and the box round them. */
function pieces(place, index) {
  const n = index.length / 3, own = new Uint32Array(n), all = new Map(); let k0, p; for (let t = 0; t < n; t++) { const i = index[t * 3] * 3, k = Math.floor(place[i] / 1000) * 1000 + Math.floor(place[i + 2] / 1000); if (k !== k0) { p = all.get(k0 = k); if (!p) all.set(k, p = { start: 0, count: 0, materialIndex: 0, box: [1e9, 1e9, -1e9, -1e9], id: all.size }); } own[t] = p.id; p.count += 3; }
  const parts = [...all.values()], out = new Uint32Array(n * 3), next = []; let at = 0; for (const p of parts) { p.start = next[p.id] = at; at += p.count; }
  for (let t = 0; t < n; t++) { const { box: b } = parts[own[t]]; for (let q = 0; q < 3; q++) { const i = index[t * 3 + q], x = place[i * 3], z = place[i * 3 + 2]; out[next[own[t]]++] = i; if (x < b[0]) b[0] = x; if (z < b[1]) b[1] = z; if (x > b[2]) b[2] = x; if (z > b[3]) b[3] = z; } }
  return [out, parts];
}

const cover = { depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };

export class Lawns {
  /** @param ask loads and builds a square in the worker; @param real the photo's uniforms; @param near the near trees, for their pictures of leaves and their wind; @param lanes the streets; @param dark the shadow's material */
  constructor(base, small, ask, real, near, lanes, dark, renderer) {
    Object.assign(this, { base, small, ask, lanes, renderer, near }); this.object = new THREE.Group(); this.object.visible = false; this.cells = new Map(); this.kinds = []; this.land = []; this.changed = false; this.most = 1; this.fit = 1; this.budget = small ? 60000 : 130000; const up = new THREE.Vector3(0, 1, 0), sky = near.wind;
    this.paved = []; this.yards = []; this.close = { value: 0 }; this.beyond = { value: 0 }; this.plan = new THREE.WebGLRenderTarget(FINE, FINE, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, stencilBuffer: false }); this.rough = new THREE.WebGLRenderTarget(PLAN, PLAN, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, stencilBuffer: false }); this.grows = null; this.turn = 0; this.planAt = { value: new THREE.Vector3(1e9, 0, 0) };
    const u = this.uniforms = { ...real, ...shared, ...dark.own, uGround: lanes.ground, uLawn: this.close, uWind: sky, uLeaves: near.sheet, uPlan: { value: this.plan.texture }, uPlanAt: this.planAt, uSunAt: { get value() { return sky.sun || up; } }, uDark: { get value() { return dark.opacity; } }, uPaints: { value: BRIGHT.map(c => new THREE.Color(c)) }, uBlooms: { value: BLOOM.map(c => new THREE.Color(c)) } };
    this.flat = floored(new THREE.ShaderMaterial({ vertexShader: flatVertex, fragmentShader: flatFragment, uniforms: u, ...cover })); this.paint = floored(new THREE.ShaderMaterial({ vertexShader: markVertex, fragmentShader: markFragment, uniforms: u, ...cover, side: THREE.DoubleSide })); this.edge = floored(new THREE.ShaderMaterial({ vertexShader: edgeVertex, fragmentShader: edgeFragment, uniforms: u, ...cover }));
    // The plan: one number for each spot of ground.
    const say = (code, vertex = '') => new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, side: THREE.DoubleSide, vertexShader: `${vertex} varying float vSay; void main() { vSay = ${code}; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`, fragmentShader: 'varying float vSay; void main() { gl_FragColor = vec4(floor(vSay + .5) / 255., 0., 0., 1.); }' });
    this.says = { [YARD]: say(OPEN + '.'), [GREEN]: say(PARK + '.'), [DECK]: say(PIER + '.'), own: say('about.x + 1.', 'attribute vec4 about;'), street: say(STREET + '.') }; this.above = new THREE.OrthographicCamera(-PLAN / 2, PLAN / 2, PLAN / 2, -PLAN / 2, 1, 100); this.above.rotation.x = -Math.PI / 2; this.table = new THREE.Scene();
    const lit = { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights) }, patch = (g, vertexShader, fragmentShader, side, reach, much, from = 0) => {
      const a = new THREE.InstancedBufferAttribute(new Float32Array(much * 2), 2); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('patch_', a); g.instanceCount = 0; const uniforms = { ...lit, ...u, uReach: { value: reach }, uFrom: { value: from } }, m = new THREE.Mesh(g, new THREE.ShaderMaterial({ vertexShader, fragmentShader, uniforms, lights: true, side: THREE.DoubleSide })); m.frustumCulled = false; m.receiveShadow = true; m.visible = false; this.object.add(m); return { m, a, side, reach, much };
    };
    this.patches = []; this.sow = () => { this.patches = [patch(blades(small ? .30 : .165, 6), bladeVertex, bladeFragment, 6, small ? 13 : 21, 90), patch(stones(39), stoneVertex, stoneFragment, 39, small ? 60 : 110, 330), patch(shrubs(12, false), shrubVertex, shrubFragment, 12, small ? 45 : 85, 230, small ? 10 : 20), patch(shrubs(12, true), shrubVertex, shrubFragment, 12, small ? 10 : 20, 24)]; };
    this.high = new HighLine(small, (kind, lift, depth) => material(kind ?? TABLE, u, depth, lift)); this.island = new Island(small, base, (kind, own, depth) => material(kind ?? TABLE, u, depth, own ? EACH : 0)); this.glow(u); this.eye = null; this.was = { x: 1e9, y: 0, z: 0, way: new THREE.Vector3() }; const move = this.object.updateMatrixWorld; this.object.updateMatrixWorld = force => { if (this.eye && this.object.visible) this.place(); move.call(this.object, force); };
  }
  /** Tell it which meshes are land, so that the plan can show them: `kind` is one of TELL. */
  under(group, kind) { for (const m of group.children) this.land.push([m, kind]); }

  /** Light of the park lamps at night. */
  glow(u) {
    const g = this.gleam = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([0, 1].flatMap(k => [-1, -1, k, 1, -1, k, 1, 1, k, -1, 1, k]), 3)); g.setIndex([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]);
    this.gleams = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: u,
      vertexShader: `attribute vec2 lamp; uniform float uDay, uLawn; varying vec2 vAt; varying float vStrong; void main() { vec3 at = (modelMatrix * vec4(lamp.x, 0., lamp.y, 1.)).xyz; float far = distance(at, cameraPosition), pool = 1. - position.z, big = pool > .5 ? 8.5 : max(.8, far * .007); vAt = position.xy; vStrong = uLawn * (1. - uDay) * (1. - smoothstep(700., 1100., far)) * (pool > .5 ? .26 : .55);
        vec3 p = at + vec3(0., .06, 0.); if (pool > .5) p.xz += position.xy * big; else { p.y = 3.5; vec3 to = normalize(cameraPosition - p), side = normalize(cross(vec3(0., 1., 0.), to)); p += to * .4 + (side * position.x + cross(to, side) * position.y) * big; } gl_Position = vStrong > .002 ? projectionMatrix * viewMatrix * vec4(p, 1.) : vec4(2., 2., 2., 1.); }`,
      fragmentShader: 'varying vec2 vAt; varying float vStrong; void main() { float d = length(vAt); if (d > 1.) discard; gl_FragColor = vec4(vec3(1., .76, .46) * vStrong * (1. - d) * (1. - d), 1.); }' });
  }
  /** The two shapes of a kind, made when the first of them comes into view. */
  kind(q) {
    if (this.kinds[q]) return this.kinds[q]; const look = material(q, this.uniforms), cast = material(q, this.uniforms, true), make = (fine, most) => {
      const s = shape(q, fine), g = new THREE.InstancedBufferGeometry(); for (const a of ['position', 'normal', 'tint', 'leaf']) g.setAttribute(a, s[a]); g.attributes.tint.normalized = true; g.setIndex(s.index); const a = new THREE.InstancedBufferAttribute(new Float32Array(most * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('spot', a); g.instanceCount = 0;
      const m = new THREE.Mesh(g, look); m.frustumCulled = m.visible = false; m.receiveShadow = !this.small; m.castShadow = q !== FLOWERS && q !== FERN; m.customDepthMaterial = cast; this.object.add(m); if (!this.small && m.castShadow) { const p = s.position.array; let top = 0; for (let i = 1; i < p.length; i += 3) top = Math.max(top, p[i]); few.add(m, ['spot', 0, 1], top < 2.2); } return Object.assign(m, { faces: s.index.count / 3, n: 0, most });
    }; return this.kinds[q] = { near: make(true, NEARBY), far: make(false, FURTHER) };
  }

  /** The piers that the map's own land lacks. @param group called with their mesh data; returns what is drawn */
  async start() {
    const piers = extra => this.ask('piers', 'piers.json', extra), whole = async () => { this.begin(); this.high.load(this.base + 'highline.json').then(() => { this.changed = true; }).catch(e => console.warn('The High Line did not load', e)); const v = await piers({ land: this.base + 'base.json', rim: !this.small }); this.edges(v).catch(e => console.warn('The edges of the shore did not load', e)); return v; };
    if (!this.small) { const v = await whole(); this.rims = v.rims; return v.land; }
    this.rims = []; new Promise(r => { this.low = r; }).then(whole).catch(e => console.warn('The shore did not load', e)); return (await piers({ bare: true })).land;   // phones get the piers at once, or the houses on them would float, and the rest once the camera is low
  }
  async edges(v) {
    const add = (e, order) => {
      const g = new THREE.BufferGeometry(), [index, parts] = pieces(e.position, e.index); g.setAttribute('position', new THREE.BufferAttribute(e.position, 3)); g.setAttribute('about', new THREE.BufferAttribute(e.about, 4)); g.setIndex(new THREE.BufferAttribute(index, 1)); const m = new THREE.Mesh(lean(g), [this.edge]); m.renderOrder = order; m.userData.parts = parts; m.visible = false; this.quays.add(m);
    };
    this.quays = new THREE.Group(); add(v.edge, -21); for (const b of v.banks) { await breath(); add(b, -17.5); } this.object.add(this.quays); this.shoreAt = null; this.changed = true;
  }
  /** Only the pieces of the shore round (x, z): further off its shader shows nothing. */
  shore(x, z) {
    if (!this.quays || this.shoreAt && Math.hypot(this.shoreAt[0] - x, this.shoreAt[1] - z) < 60) return; this.shoreAt = [x, z];
    for (const m of this.quays.children) { m.geometry.groups = m.userData.parts.filter(({ box: b }) => Math.hypot(Math.max(b[0] - x, 0, x - b[2]), Math.max(b[1] - z, 0, z - b[3])) < 920); m.visible = m.geometry.groups.length > 0; }
  }

  begin() { this.begun = true; this.sow(); this.changed = true; }
  /** On a phone, seen from high up: give everything back but the piers' edges. It is made again on the way down. */
  letGo() {
    this.begun = false; for (const [k, c] of this.cells) this.drop(k, c); this.high.letGo(); this.plan.dispose(); this.rough.dispose(); this.turn++; this.grows = this.spare = null; this.parts = -1; this.planAt.value.x = this.was.x = 1e9; const gone = m => { this.object.remove(m); m.geometry.dispose(); m.material.dispose(); m.customDepthMaterial?.dispose(); };
    for (const t of this.patches) gone(t.m); this.patches = []; for (const k of this.kinds) if (k) { gone(k.near); gone(k.far); } this.kinds = []; forget();
  }
  /** The front yards of a square's small houses, as small-houses.js laid them out: `c` is the square in fronts.js, which lets go of them. */
  yard(c, v) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(v.yards, 3)); g.setAttribute('about', new THREE.BufferAttribute(v.yardKinds, 4)); g.setIndex(new THREE.BufferAttribute(v.yardIndex, 1)); g.computeBoundingSphere(); const m = new THREE.Mesh(g, this.flat); m.position.set(c.i * CELL, 0, -c.j * CELL); m.renderOrder = -18; m.updateMatrixWorld(); this.object.add(m); this.yards.push(m); this.changed = true;
    c.yard = () => { this.object.remove(m); this.yards.splice(this.yards.indexOf(m), 1); g.dispose(); };
  }
  drop(k, c) { c.dead = true; this.cells.delete(k); for (const m of c.meshes) { const g = m.geometry; this.object.remove(m); if (m.material === this.gleams) { g.deleteAttribute('position'); g.setIndex(null); } g.dispose(); } }

  /** Load the squares round the camera at (x, y), h metres up, and draw them if `on`; `amount` is how far the realistic look has faded in. */
  update(x, y, h, on, amount, all = true) {
    if (this.island.update(x, -y, h, on)) this.changed = true; on &&= all;   // `all`: not the island alone
    if (this.small) { if (h < LOW && on) { if (this.low) { this.low(); this.low = null; } else if (!this.begun && this.quays) this.begin(); } else if (h > HIGH && this.begun && this.quays) this.letGo(); if (!this.begun) { this.object.visible = this.high.object.visible = false; this.close.value = 0; return; } }
    if (this.high.update(x, -y, h, on)) this.changed = true; this.close.value = Math.max(0, amount) * (1 - THREE.MathUtils.smoothstep(h, 330, 520)); this.beyond.value = this.close.value && outside(x, -y) ? 1 : 0; this.object.visible = on && this.close.value > 0; if (!this.object.visible) { this.close.value = 0; return; } this.shore(x, -y); if (!this.have) return; this.lanes.pictures(); const now = performance.now(), reach = 560;
    for (let i = Math.floor((x - reach) / CELL); i <= Math.floor((x + reach) / CELL); i++) for (let j = Math.floor((y - reach) / CELL); j <= Math.floor((y + reach) / CELL); j++) {
      const k = i + '_' + j; if (!this.have.has(k) || Math.hypot(Math.max(i * CELL - x, 0, x - (i + 1) * CELL), Math.max(j * CELL - y, 0, y - (j + 1) * CELL)) > reach) continue; let c = this.cells.get(k); if (!c) this.cells.set(k, c = this.load(k, i, j)); c.used = now; for (const m of c.meshes) m.visible = m.material !== this.gleams || shared.uDay.value < .7;
    }
    for (const [k, c] of this.cells) if (c.used < now) { for (const m of c.meshes) m.visible = false; if (this.cells.size > (this.small ? 2 : 9)) this.drop(k, c); }
    const there = this.streetsThere(x, y, now); if (there !== this.there) { this.there = there; this.changed = true; this.was.x = 1e9; } if (!there) { this.object.visible = false; this.beyond.value = -this.close.value; this.close.value = 0; return; }
    const low = h < 60, far = Math.hypot(this.planAt.value.x - x, this.planAt.value.y + y), streets = this.lanes.cells, parts = [...streets.values()].reduce((a, c) => a + c.meshes.length, 0) + this.land.length * 1000 + [...this.cells.values()].reduce((a, c) => a + c.meshes.length, 0) * 1e6 + [...this.paved, ...this.yards].reduce((a, m) => a + m.id, 0) * 1e-3;
    if (low && (far > 34 || parts !== this.parts)) { this.parts = parts; this.look(x, y); }
  }
  /** Are the streets round (x, y) there? Near the eye the ground itself is drawn as grass (NEAR, for yards and verges), and only the streets on top of it make it a street: someone who pressed Street level just after opening stood on a lawn with parked cars, for as long as the streets of the square took to come. What ready.js has not looked at yet, or still held back in the last picture, has not come either. A square that never comes stops counting after five minutes (one minute was too short for a slow computer). */
  streetsThere(x, y, now) {
    const l = this.lanes; if (!l.have) return false; const since = this.since ||= new Map(); let all = true;
    for (const [k, c] of l.cells) { if (c.come && late.turn > c.come && !c.meshes.some(m => m.late === late.turn && m.material === l.material)) { since.delete(k); continue; } const [i, j] = k.split('_').map(v => parseInt(v)); if (Math.hypot(Math.max(i * CELL - x, 0, x - (i + 1) * CELL), Math.max(j * CELL - y, 0, y - (j + 1) * CELL)) > 230) continue; if (!since.has(k)) since.set(k, now); if (now - since.get(k) < 300000) all = false; }
    for (const k of since.keys()) if (!l.cells.has(k)) since.delete(k); return all;
  }
  /** Draw the plan round (x, y). */
  look(x, y) {
    const { table, above, renderer } = this, gx = Math.round(x / 8) * 8, gz = -Math.round(y / 8) * 8, add = (m, mat, order) => { const t = new THREE.Mesh(m.geometry, mat); t.matrixAutoUpdate = false; t.matrix.copy(m.matrixWorld); t.matrix.setPosition(m.position); t.renderOrder = order; table.add(t); }, close = (b, m) => !b || Math.hypot(b.center.x + m.position.x - gx, b.center.z + m.position.z - gz) < b.radius + PLAN * .71; table.clear();
    for (const [m, kind] of this.land) if (close(m.geometry.boundingSphere, m)) add(m, this.says[kind], kind === YARD ? 0 : 1); for (const c of this.cells.values()) if (c.ground) add(c.ground, this.says.own, 2); for (const m of this.yards) if (close(m.geometry.boundingSphere, m)) add(m, this.says.own, 2); for (const c of this.lanes.cells.values()) for (const m of c.meshes) if (m.material === this.lanes.material && close(m.geometry.boundingSphere, m)) add(m, this.says.street, 3); for (const m of this.paved) if (close(m.geometry.boundingSphere, m)) add(m, this.says.street, 3);
    above.position.set(gx, 50, gz); above.updateMatrixWorld(); const was = renderer.getRenderTarget(), auto = renderer.shadowMap.autoUpdate, need = renderer.shadowMap.needsUpdate, alpha = renderer.getClearAlpha(), clear = renderer.getClearColor(new THREE.Color()), info = renderer.info.autoReset; renderer.shadowMap.autoUpdate = renderer.shadowMap.needsUpdate = renderer.info.autoReset = false;
    renderer.setRenderTarget(this.plan); renderer.setClearColor(0, 0); renderer.clear(); renderer.render(table, above); renderer.setRenderTarget(this.rough); renderer.clear(); renderer.render(table, above); renderer.setRenderTarget(was); renderer.setClearColor(clear, alpha); renderer.shadowMap.autoUpdate = auto; renderer.shadowMap.needsUpdate = need; renderer.info.autoReset = info; this.planAt.value.set(gx, gz, 0); table.clear(); this.learn(gx, gz);
  }
  /** Have the plan come back from the graphics card, a pixel to the metre, to know where a patch of plants has anything to stand on. That takes a few pictures; the plan from before, or none, does until then. */
  async learn(x, z) {
    const turn = ++this.turn, had = this.spare || new Uint8Array(PLAN * PLAN * 4); this.spare = null; const got = await this.renderer.readRenderTargetPixelsAsync(this.rough, 0, 0, PLAN, PLAN, had).catch(() => null); this.spare = had; if (!got || turn !== this.turn) return;
    const n = PLAN / BED, bits = new Uint8Array(n * n); for (let r = 0, q = 0; r < PLAN; r++) for (let c = 0; c < PLAN; c++, q += 4) if (had[q]) bits[Math.floor((PLAN - 1 - r) / BED) * n + Math.floor(c / BED)] |= SOIL[had[q]];
    this.grows = { x: x - PLAN / 2, z: z - PLAN / 2, bits, parts: this.parts }; this.was.x = 1e9; this.changed = true;
  }
  /** Can plants of one sort (a bit of SOIL) stand in the square of side S from (x, z)? */
  fertile(sort, x, z, S) {
    const g = this.grows; if (!g || g.parts !== this.parts) return true; const n = PLAN / BED, a = Math.max(0, Math.floor((x - 1 - g.x) / BED)), b = Math.min(n - 1, Math.floor((x + S + 1 - g.x) / BED)), c = Math.max(0, Math.floor((z - 1 - g.z) / BED)), d = Math.min(n - 1, Math.floor((z + S + 1 - g.z) / BED));
    for (let j = c; j <= d; j++) for (let i = a; i <= b; i++) if (g.bits[j * n + i] & sort) return true; return false;
  }
  load(k, i, j) {
    const c = { used: 0, i, j, n: 0, meshes: [] }, add = (g, mat, order) => { const m = new THREE.Mesh(g, mat); m.position.set(i * CELL, 0, -j * CELL); m.renderOrder = order; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(CELL / 2, 0, -CELL / 2), CELL * .75); m.updateMatrixWorld(); c.meshes.push(m); this.object.add(m); return m; };
    Promise.all([this.ask('lawns', `l/${Math.floor(i / 3)}_${Math.floor(j / 3)}.json`, { cell: k }), this.real?.()]).then(([v, real]) => {
      if (c.dead) return; if (real?.[k]) v.things = v.things.filter((_, q) => v.things[q - q % 5] !== FOUNTAIN);   /* the city's real drinking fountains stand there (things.js), so no made-up ones */
      const flat = (position, about, index, mat, order) => { if (!index.length) return; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(position, 3)); g.setAttribute('about', new THREE.BufferAttribute(about, 4)); g.setIndex(new THREE.BufferAttribute(index, 1)); if (this.small) lean(g); return add(g, mat, order); };
      c.ground = flat(v.position, v.about, v.index, this.flat, -18); flat(v.edgePosition, v.edgeAbout, v.edgeIndex, this.edge, -21);
      if (v.place.length) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-.5, -.5, 0, .5, -.5, 0, .5, .5, 0, -.5, .5, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('place', new THREE.InstancedBufferAttribute(v.place, 4)); g.setAttribute('sort', new THREE.InstancedBufferAttribute(v.sort, 3)); g.instanceCount = v.place.length / 4; add(g, this.paint, -17); }
      this.fill(c, v.things); const lamps = []; for (let q = 0; q < c.n; q++) if (c.kind[q] === LAMP) lamps.push(c.spot[q * 3], c.spot[q * 3 + 1]);
      if (lamps.length) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', this.gleam.attributes.position); g.setIndex(this.gleam.index); g.setAttribute('lamp', new THREE.InstancedBufferAttribute(new Float32Array(lamps), 2)); g.instanceCount = lamps.length / 2; add(g, this.gleams, 3).visible = false; }
      this.changed = true;
    }).catch(e => { console.warn('Parks did not load', e); this.cells.delete(k); }); return c;
  }
  /** The open cuts are known now: squares that came before them lose what would stand in the openings (`holes`: their shapes). */
  opened(holes) { this.paved.push(...holes); for (const c of this.cells.values()) if (c.early) this.fill(c, c.early); }
  /** Sort a square's things by patch, so that those near the camera are found at once. */
  fill(c, t) {
    if (opening.has) { const keep = []; for (let q = 0; q < t.length; q += 5) if (!opening.has(c.i * CELL + t[q + 1], c.j * CELL + t[q + 2])) keep.push(t[q], t[q + 1], t[q + 2], t[q + 3], t[q + 4]); t = keep; } c.early = opening.has ? null : t;   // bushes, benches and fences on the old flat ground would hang in the air over a cut
    const n = c.n = t.length / 5, patch = new Uint16Array(n), start = c.start = new Uint32Array(SIDE * SIDE + 1), side = v => Math.min(SIDE - 1, Math.max(0, Math.floor(v / PATCH))); c.spot = new Float32Array(n * 3); c.kind = new Uint8Array(n); c.own = new Float32Array(n);
    for (let q = 0; q < n; q++) { patch[q] = side(t[q * 5 + 1]) * SIDE + side(t[q * 5 + 2]); start[patch[q] + 1]++; } for (let q = 0; q < SIDE * SIDE; q++) start[q + 1] += start[q]; const next = start.slice();
    for (let q = 0; q < n; q++) { const a = next[patch[q]]++, kind = t[q * 5]; c.spot.set([t[q * 5 + 1], -t[q * 5 + 2], t[q * 5 + 3]], a * 3); c.kind[a] = kind; c.own[a] = kind >= MESH && kind <= GUARD ? Math.min(511, Math.round(t[q * 5 + 4] * 64)) : Math.min(511, t[q * 5 + 4]); } this.was.x = 1e9;
  }

  /** Write the lists of what the camera sees, if it has moved or turned enough to matter. */
  place() {
    const e = this.eye, p = e.position, w = this.was, way = this.way ||= new THREE.Vector3(); e.getWorldDirection(way); if (Math.abs(p.x - w.x) + Math.abs(p.y - w.y) + Math.abs(p.z - w.z) < (this.cover?.on ? 1 : 2) && way.dot(w.way) > .9997 && w.lens === e.projectionMatrix.elements[0]) return;
    Object.assign(w, { x: p.x, y: p.y, z: p.z, lens: e.projectionMatrix.elements[0] }); w.way.copy(way); this.seen ||= new THREE.Frustum(); this.seen.setFromProjectionMatrix((this.mix ||= new THREE.Matrix4()).multiplyMatrices(e.projectionMatrix, e.matrixWorldInverse)); const ox = Math.round(p.x / 50) * 50, oz = Math.round(p.z / 50) * 50;
    for (let tries = 0; tries < 4; tries++) { const faces = this.faces = this.list(p, ox, oz); if (faces > this.budget) this.fit = Math.max(.3, this.fit * Math.min(.92, Math.sqrt(this.budget / faces))); else { if (faces < this.budget * .7) this.fit = Math.min(1, this.fit * 1.06); break; } }
    const send = (a, n) => { a.clearUpdateRanges(); a.addUpdateRange(0, n * a.itemSize); a.needsUpdate = true; };
    for (const k of this.kinds) if (k) for (const m of [k.near, k.far]) { m.visible = m.n > 0; m.position.set(ox, 0, oz); m.geometry.instanceCount = m.n; if (m.n) send(m.geometry.attributes.spot, m.n); }
    const graves = [...this.cells.values()].some(c => c.ground); for (const [i, t] of this.patches.entries()) {
      let n = 0; const R = t.reach * (i ? 1 : 1 - .4 * (1 - this.fit)), S = t.side; if (p.y < (i ? 60 : 16) && (i !== 1 || graves)) for (let a = Math.floor((p.x - R) / S); a <= Math.floor((p.x + R) / S); a++) for (let b = Math.floor((p.z - R) / S); b <= Math.floor((p.z + R) / S); b++) { const x = a * S, z = b * S; if (n >= t.much || Math.hypot(Math.max(x - p.x, 0, p.x - x - S), Math.max(z - p.z, 0, p.z - z - S), p.y) > R || !this.sees(this.seen.planes, x + S / 2, z + S / 2, S * .8, 0) || !this.fertile([1, 2, 4, 4][i], x, z, S) || this.cover?.box(x, -z - S, x + S, -z, 2.5)) continue; t.a.array[n * 2] = x; t.a.array[n * 2 + 1] = z; n++; }
      t.m.visible = n > 0; t.m.geometry.instanceCount = n; if (n) send(t.a, n);
    }
  }
  list(p, ox, oz) {
    const planes = this.seen.planes, scale = this.fit * this.most * (this.small ? .7 : 1), most = 420 * scale, high = p.y * p.y; let faces = 0; for (const k of this.kinds) if (k) k.near.n = k.far.n = 0; if (p.y > most) return 0;
    for (const c of this.cells.values()) {
      if (!c.n) continue; const cx = c.i * CELL, cz = -c.j * CELL, x = p.x - cx, y = cz - p.z; if (x < -most || y < -most || x > CELL + most || y > CELL + most) continue; const lo = v => Math.max(0, Math.floor((v - most) / PATCH)), hi = v => Math.min(SIDE - 1, Math.floor((v + most) / PATCH));
      for (let a = lo(x); a <= hi(x); a++) for (let b = lo(y); b <= hi(y); b++) {
        const from = c.start[a * SIDE + b], to = c.start[a * SIDE + b + 1]; if (from === to) continue; const mx = cx + (a + .5) * PATCH, mz = cz - (b + .5) * PATCH, gap = Math.hypot(mx - p.x, mz - p.z); if (gap > most + 71 || !this.sees(planes, mx, mz, 80)) continue;
        for (let q = from; q < to; q++) {
          const kind = c.kind[q], far = REACH[kind] * scale; if (gap - 71 > far) continue; const X = cx + c.spot[q * 3], Z = cz + c.spot[q * 3 + 1], d = Math.sqrt((X - p.x) ** 2 + (Z - p.z) ** 2 + high); if (d > far || !this.sees(planes, X, Z, 7)) continue;
          if (kind >= BUSH && kind < BASKET && d > far * (.5 + .5 * (c.own[q] * .37 % 1))) continue;   // plants thin out instead of ending at a line
          const k = this.kinds[kind] || this.kind(kind), m = d < CLOSE[kind] * scale ? k.near : k.far; if (m.n >= m.most) continue; const s = m.geometry.attributes.spot.array, o = m.n++ * 4; s[o] = X - ox; s[o + 1] = Z - oz; s[o + 2] = c.spot[q * 3 + 2]; s[o + 3] = c.own[q];
        }
      }
    }
    for (const k of this.kinds) if (k) faces += k.near.n * k.near.faces + k.far.n * k.far.faces; return faces;
  }
  sees(planes, x, z, r, y = 1.5) { for (let i = 0; i < 4; i++) { const { normal: n, constant } = planes[i]; if (n.x * x + n.y * y + n.z * z + constant < -r) return false; } return true; }
}
