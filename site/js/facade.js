// How walls look close up, by kind of building. The kinds are those of tools/photo/looks.py.
//
// Nothing here is a photo of the real wall. In the city its colour was read from slanted aerial photos where they show it (tools/walls), and shops are only drawn on buildings that have some; windows, doors, ornament and what is in the shop windows are drawn to fit the kind.
//
// The graphics card carries the whole program for each pixel, used or not, so city.js makes four of it: CLOSE is for walls within its reach, without it closeUp() is left out, but the roofs of roof.js are in, and OWN draws only the drawn buildings of icons.js, again with or without what is in their windows. On a laptop that halves the time for a view from above.
// Windows first writes every function out at each place that calls it, and the time that takes grows much faster than the length: a small function called a hundred times costs seconds on a first visit. So: results are kept rather than asked for twice, loops are avoided, edges are straight ramps.
// Three ways to draw a wall, by how much of it a pixel covers: over about a metre an even colour; from there on, windows as simple panes; under about 15 cm closeUp(), with materials, sashes, rooms, doors and shadows. Shops close by are real shapes, see shops.js.
import * as THREE from 'three';
import { MASONRY } from './masonry.js';
import { WEAR } from './wall-wear.js';
import { WINDOWS } from './windows.js';
import { FIRST_OF } from './wall-styles.js';
import { handOver, opened } from './unpack.js';

const SIDE = 512, LAYERS = 9;
/** What the shader needs besides the wall itself: the materials in data/walls.webp (tools/walls/surfaces.py), and where the sun is. `sky` is an object whose `sun` is a direction. `after`: a promise the materials wait for, because from far away nobody sees them. */
export function surfaces(base, sky, after) {
  const flat = new Uint8Array(LAYERS * 4).map((_, i) => i % 4 === 3 ? 200 : 128), make = (data, side) => { const t = new THREE.DataArrayTexture(data, side, side, LAYERS); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; return handOver(t); };
  const uSurface = { value: make(flat, 1) }, up = new THREE.Vector3(0, 1, 0); Promise.resolve(after).then(() => read(base + 'walls.webp')).then(v => { uSurface.value.dispose(); uSurface.value = make(v, SIDE); }).catch(() => {});   // until then, and without it, walls are smooth
  return { uSurface, uSunAt: { get value() { return sky.sun || up; } } };
}
/** Each material's grain in red, the slope of its relief in green and blue, its height in alpha. */
const read = url => opened(url, SIDE * 2, SIDE, async (image, g) => {
  const out = new Uint8Array(SIDE * SIDE * 4 * LAYERS), last = SIDE - 1;
  for (let l = 0; l < LAYERS; l++) {
    g.drawImage(image, 0, -l * SIDE); const p = g.getImageData(0, 0, SIDE * 2, SIDE).data, high = (x, y) => p[((y & last) * SIDE * 2 + SIDE + (x & last)) * 4]; let at = l * SIDE * SIDE * 4;
    for (let y = 0; y < SIDE; y++) for (let x = 0; x < SIDE; x++) { out[at++] = p[(y * SIDE * 2 + x) * 4]; out[at++] = 128 - (high(x + 1, y) - high(x - 1, y)) * .5; out[at++] = 128 - (high(x, y + 1) - high(x, y - 1)) * .5; out[at++] = high(x, y); }
    await new Promise(ok => setTimeout(ok));   // a little at a time, so that the map keeps moving
  }
  return out;
});

/** Shader code. Needs vPaint, vKind, vSeed, vFront (0 not on a street, 1 high up over one, 2 on a street, 2.5 the same without a door, 4 with shops, .5 a side wall between neighbours), vWall, vTop, vWay (1 where a wall starts to 7 where it ends, 0 if unknown), uDay, uHaze, hash(), glow and shine. */
export const FACADE = `
  uniform float uLate;   // 0 in the evening, 1 in the small hours: fewer windows are lit (main.js sets it)
  uniform highp sampler2DArray uSurface; uniform highp sampler2D uStyle; uniform vec3 uSunAt; uniform float uIron;   // uIron: how near fire escapes are real ones, hung by fronts.js
  // What closeUp() leaves for the lights: a tilt of the surface, how much of the sun is kept off, the colour of lamps, unevenness of glass, and how near it is (0 to 1).
  vec3 bend = vec3(0.), lampTone = vec3(1., .74, .40), warp = vec3(0.), facing = vec3(0., 0., 1.); float veil = 0., near = 0., lamp = 0., lampOn = 0.; vec2 tilt = vec2(0.); vec4 slope = vec4(0.);
  vec3 framed; vec4 hung = vec4(0.); vec2 hungTurn = vec2(0.); float hungShade = 0.;   // the paint of window frames; balconies, see porches()
  // Kinds of wall: 0 brick 1 row house 2 stone 3 glass 4 post-war slab 5 house 6 works 7 cast iron 8 panels (9: no windows). wall-styles.js has several styles of each; here is where those of a kind begin.
  const int START[9] = int[9](${FIRST_OF.join(', ')});
  const vec2 SIZE[9] = vec2[9](vec2(1.68, 1.608), vec2(2.6), vec2(2.2), vec2(3.6), vec2(2.4), vec2(2.), vec2(1.1), vec2(7., 9.), vec2(3.7, 2.56));   // metres to one square of the materials: 0 brick 1 limestone 2 brownstone 3 concrete 4 stucco 5 painted metal 6 granite 7 grime 8 rough blocks
  /** How much of a stretch w wide around x lies between a and b of every whole number: what a pixel sees of a pattern, however small it gets. */
  float share(float x, float a, float b, float w) { vec2 e = x + vec2(-.5, .5) * w, f = floor(e) * (b - a) + clamp(fract(e) - a, 0., b - a); return mix(clamp((f.y - f.x) / w, 0., 1.), b - a, smoothstep(.7, 1.6, w)); }
  float inside(float a, float b, float x, float w) { float k = .5 / w; return clamp((x - a) * k + .5, 0., 1.) - clamp((x - b) * k + .5, 0., 1.); }   // straight ramps: called a hundred times, curved ones cost Windows seconds of translating
  float line(float x, float half_, float w) { return clamp((half_ - abs(x)) * .5 / w + .5, 0., 1.); }
  /** Finds where along its wall a place is: metres from one end, and the wall's length, or 0 if unknown. Corners are on whole tenths of a metre, which gives the wall's exact direction back: without that, bricks close by would tremble. */
  vec2 measure(inout vec3 fn, vec3 dx, vec3 dy) {
    vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6), d = vec2(dFdx(vWay), dFdy(vWay)) / 6., a = vec2(dot(dx.xz, t), dot(dy.xz, t)), run = vec2(0.); float k = dot(a, d), share = (vWay - 1.) / 6.;
    if (vWay > .9 && abs(k) > 1e-12 && abs(fn.y) < .02) { float l = dot(a, a) / abs(k);
      if (vFrom.z < 1e-4 && min(abs(share), abs(1. - share)) > 2e-4) { vec2 u = (vBy.xz - vFrom.xy) / share - vFrom.xy / (1. - share); l = length(u); t = u * (dot(u, t) < 0. ? -1. : 1.) / l; }   // from both ends themselves: between two pixels a millimetre apart the digits run out
      vec2 v = floor(t * l * 10. + .5) / 10.; l = length(v); if (l > .3 && l < 400.) { t = v / l; fn = vec3(t.y, 0., -t.x); run = vec2((k < 0. ? 1. - share : share) * l, l); } }
    slope = vec4(dot(dx.xz, t), dx.y, dot(dy.xz, t), dy.y); facing = fn; return run;
  }
  vec4 surface(vec2 q, int m) { return textureGrad(uSurface, vec3(q / SIZE[m], float(m)), slope.xy / SIZE[m], slope.zw / SIZE[m]); }
  /** The sun itself in a pane, where nothing stands between them. */
  vec3 sunOn(vec3 r) { float s = max(dot(r, uSunAt), 0.); return uDay * uReal * (pow(s, 700.) * 2.4 + pow(s, 40.) * .16) * vec3(1., .86, .62); }
  /** A fire escape hanging a metre in front of the wall: platforms, railings and stairs. g counts windows and floors, cell is the size of one. */
  float escape(vec2 g, vec2 cell, vec2 aa) {
    float bay = mod(floor(g.x), 5.), x = (g.x - 5. * floor(g.x / 5.) - 1.) / 2.; if (bay < 1. || bay > 2. || g.y < 0.) return 0.;
    float y = fract(g.y), w = max(aa.y, .012), floorLine = inside(.10, .15, y, w), rail = inside(.40, .425, y, w), bars = inside(.15, .40, y, w) * mix(.22, 1. - smoothstep(.14, .2, abs(fract(g.x * cell.x / .16) - .5)), 1. - smoothstep(.2, .6, aa.x * cell.x / .16));
    float way = mod(floor(g.y), 2.) < 1. ? x : 1. - x, stair = 1. - smoothstep(.035, .035 + w * 1.5, abs(way * .9 + .1 - fract(y - .12)));
    return clamp(max(max(floorLine, rail), max(bars * .8, stair * .85)), 0., 1.);
  }

  // ---- From close by. Directions: x along the wall, y up. "slip" is how far the view moves along the wall for each metre into it, "ray" the same for the sun's light, w half the width of a pixel.
  /** Something that sticks out of the wall by "far" metres, from lo to hi: how much of the pixel it covers. "turn" is the way the side one sees faces, "spot" the place on it. */
  float jut(vec2 at, vec2 slip, vec2 lo, vec2 hi, float far, vec2 w, out vec2 turn, out vec2 spot) {
    vec2 size = (hi - lo) * .5, d = at - (lo + hi) * .5, s = slip * far, gap = size + abs(s) * .5 - abs(d - s * .5), late = (abs(d - s) - size) / max(abs(slip), 1e-4), e = clamp(gap * .5 / w + .5, 0., 1.); float back = max(max(late.x, late.y), 0.);
    turn = sign(d - s) * (back > 0. ? 5. : 0.) * (late.x > late.y ? vec2(1., 0.) : vec2(0., 1.)); spot = at - slip * (far - back); return back > far ? 0. : e.x * e.y;
  }
  /** The shadow such a thing throws on the wall. */
  float shade(vec2 at, vec2 ray, vec2 lo, vec2 hi, float far, vec2 w) { vec2 s = -ray * far, gap = (hi - lo) * .5 + abs(s) * .5 - abs(at - (lo + hi) * .5 - s * .5), e = clamp(gap * .5 / (w + .008) + .5, 0., 1.); return e.x * e.y; }

  /** What is behind a pane: a room, worked out from the direction one looks in. q is a place on glass that goes from 0 to box. Its brightness by lamplight is in w. */
  vec4 room(vec2 q, vec2 box, vec2 slip, vec3 id, float deep, float low) {
    vec2 lo = vec2(-.6, -low), hi = box + vec2(.6, .35), d2 = mix(q - lo, hi - q, step(0., slip)) / max(abs(slip), 1e-3); float d = min(min(d2.x, d2.y), deep), a = hash(id), b = hash(id + 3.7); vec2 h = q + slip * d, mid = (lo + hi) * .5;
    vec3 paint = a < .5 ? vec3(.66, .60, .49) : a < .8 ? vec3(.62, .62, .60) : vec3(.40, .47, .50), c; float glare = 0.;
    if (d >= deep) { float x = h.x - mid.x - (b - .5) * 1.2; c = paint * (1. - .55 * line(x, .42, .03) * step(h.y, 1.3)) ; c = mix(c, vec3(b, .4, .5 - .4 * b) * .5, line(x + (b < .5 ? 1.2 : -1.2), .35, .02) * inside(.5, 1.1, h.y, .02)); }   // a door and a picture
    else if (d2.x < d2.y) c = paint * .78; else if (slip.y > 0.) { c = vec3(.74); glare = exp(-6. * dot(vec2(h.x - mid.x, d - deep * .45), vec2(h.x - mid.x, d - deep * .45))); } else c = vec3(.30, .21, .14);
    return vec4(c, .55 / (1. + .16 * d) + 1.4 * glare);
  }
  /** Sets how a lit window shines: its lamp, seen on "c". Bulbs are warm, strip lights and screens are not. */
  void light(vec3 c, float strength, float a, bool work) { lampTone = (a < .5 ? vec3(1., .54, .17) : a < .8 ? vec3(1., .68, .33) : a < .95 ? vec3(1., .87, .66) : vec3(.62, .78, 1.)); if (work) lampTone = mix(lampTone, vec3(1., .93, .78), .6); lampTone *= .16 + 1.25 * c; lamp = strength; }

  ${MASONRY}
  ${WEAR}
  ${WINDOWS}
  /** Rolling shutters. */
  vec3 shutter(vec2 u, vec2 w, float a) { float f = u.y / .085, fine = 1. - smoothstep(.007, .022, w.y); tilt.y += cos(f * 6.2832) * .8 * fine; vec4 s = surface(u, 7); return mix(vec3(.36, .37, .37), vec3(.24, .27, .30), step(.6, a)) * (.8 + .5 * s.r) * (1. - .3 * fine * step(.85, fract(f))); }
  const vec3 CLOTH[8] = vec3[8](vec3(.03, .10, .06), vec3(.20, .02, .03), vec3(.02, .035, .10), vec3(.025, .025, .028), vec3(.36, .03, .02), vec3(.03, .12, .09), vec3(.16, .07, .03), vec3(.30, .28, .24));

  /** A door in an opening from 0 to size. Kinds: 0 a panelled house door with a light above, 1 a glazed lobby door. */
  vec3 doorway(vec2 u, vec2 size, vec2 w, vec2 slip, int kind, float a) {
    float leaf = kind == 0 ? size.x : size.x * .5, x = mod(u.x, leaf), rim = max(1. - inside(.07, leaf - .07, x, w.x), 1. - inside(-1., size.y - .07, u.y, w.y)), head = size.y - (kind == 0 ? .52 : .45); vec3 paint = kind == 1 ? (a < .5 ? vec3(.05, .045, .04) : vec3(.36, .25, .10)) : a < .25 ? vec3(.03, .035, .035) : a < .45 ? vec3(.03, .08, .05) : a < .6 ? vec3(.17, .03, .025) : a < .8 ? vec3(.16, .075, .035) : vec3(.05, .08, .14), c = paint;
    vec4 r = room(u, size, slip, vec3(a, 3., 9.), 6., 0.); float pane = (1. - rim) * inside(head + .05, size.y - .07, u.y, w.y);
    if (kind == 1) pane = max(pane, (1. - rim) * inside(.24, head - .05, u.y, w.y) * (1. - line(u.y - 1.05, .03, w.y)));
    else { vec2 v = abs(vec2(x - leaf * .5, 0.)); float in1 = inside(.16, leaf - .16, x, w.x), low = in1 * inside(.22, .85, u.y, w.y), high = in1 * inside(1.02, head - .16, u.y, w.y), inner = inside(.20, leaf - .20, x, w.x) * max(inside(.26, .81, u.y, w.y), inside(1.06, head - .20, u.y, w.y)); if (a > .5) pane = max(pane, inner * step(1., u.y)); c *= 1. - .35 * (max(low, high) - inner); }
    light(r.rgb, pane * r.w * 1.3, a * .7, false); shine = .5 * pane; return mix(c, r.rgb * .22, pane);
  }

  /** Balconies: slabs that stick out, with bars, panels or glass around them. Returns their colour, and how much of the pixel they cover. "last" is the number of floors. */
  vec4 porches(vec2 at, vec2 run, vec2 g, vec2 cell, float n, float foot, float last, vec2 slip, vec2 ray, vec2 w, vec3 wall, inout float shadow, out vec2 turn) {
    float FAR = 1.4, s = fract(vSeed * 71.3); vec2 b = g - slip * FAR / cell, spot, t2; turn = vec2(0.); float two = cell.x < 2.2 ? 2. : 1., x = floor(b.x / two), y = floor(b.y + .08); n = floor(n / two); if (!balcony(x, n) || x < 0. || x > n - .5) x = floor(g.x / two); if (slip.y > 0. && b.y - y > .42) y += 1.; bool here = balcony(x, n) && x > -.5 && x < n - .5 && y > .5 && y < last - .5; vec4 c = vec4(0.); if (!here) return c;
    vec2 q = vec2(g.x * cell.x, at.y); float l = (x * two + .06) * cell.x, r = (x * two + two - .06) * cell.x, up = foot + y * cell.y; vec3 slab = mix(vec3(dot(wall, vec3(.33))), vec3(.50, .49, .46), .7), rail = s < .45 ? vec3(.035) : s < .72 ? mix(wall, vec3(.45), .35) : vec3(.22, .30, .32);
    float a = jut(q, slip, vec2(l, up - .16), vec2(r, up + .04), FAR, w, turn, spot), fence = jut(q, slip, vec2(l, up + .04), vec2(r, up + 1.08), FAR, w, t2, spot), bars = s < .45 ? mix(.34, max(line(fract((abs(t2.x) > 1. ? slip.x * 0. + spot.y * 0. + q.x : spot.x) / .12) - .5, .10, w.x / .12), step(up + 1.02, spot.y)), 1. - smoothstep(.02, .05, w.x)) : s < .72 ? 1. : .45;
    shadow = max(shadow, max(shade(q, ray, vec2(l, up - .16), vec2(r, up + .04), FAR, w), .6 * shade(q, ray, vec2(l, up), vec2(r, up + 1.), FAR, w)));
    c = vec4(rail * (t2.y < 0. ? .5 : 1.), fence * bars); c.rgb = mix(c.rgb, slab * (turn.y < 0. ? .45 : 1.), a); c.a = max(c.a, a); turn = a > .5 ? turn : t2; return c;
  }
  /** How far an arch comes down at x, -1 to 1 across the window; high: from its foot to its top. */
  float bow(float x, float high) { x = min(abs(x), 1.); return sC.z > 1.5 ? high * 1.25 * (1. - sqrt(1. - x * .96)) : high * (1. - sqrt(max(0., 1. - x * x))); }
  /** How high the arch over a window on this floor is, 0 for none. */
  float arched(int k, float y, float last, float foot, float wide_) {
    if (sC.z <= 0.) return 0.; bool top = y > last - 1.5, yes = sC.w < .5 || (sC.w < 2.5 ? top || sC.w > 1.5 && y < .5 && (k != 1 || foot > 0.) : tall > 17. && (top || storeys.x > .5 && abs(y - storeys.x + 1.) < .1)); if (!yes) return 0.; return sC.z < .9 ? sC.z : min(wide_ * .5, 1.15);
  }

  /** With hills: how high the ground lies (0: at the ground floor) under the point that many metres back along the wall. */
  float footAt(vec2 at, float off) { float lean = dFdx(vFoot.y), way = dFdx(at.x); if (abs(dFdy(at.x)) > abs(way)) { lean = dFdy(vFoot.y); way = dFdy(at.x); } return vFoot.y - (abs(way) > 1e-6 ? clamp(lean / way, -1., 1.) : 0.) * off; }
  /** Can the lobby door in the middle of this wall be reached? Up to 2.7 m of steps lead up to it, on a wall that stands higher over the street the door is in the base, on the sidewalk, for both see cellar(); where the wall is half in the ground the windows go on and the door is in another wall. */
  bool entered(vec2 at, vec2 run) { float low = footAt(at, run.x - run.y * .5); return low > -2.7 && low < .5; }
  /** The wall from close by. n: how many windows fit between its ends, 0 if unknown. */
  vec3 closeUp(int k, vec2 at, vec2 wide, vec2 run, vec2 g, vec2 cell, vec4 p, float n, float start, bool holes, float last, float face, vec3 fn, float high, float foot, vec3 wall, vec3 trim, vec3 board, float unit) {
    vec3 v = normalize(vWall - cameraPosition); vec2 t = vec2(-fn.z, fn.x), w = max(wide * .6, .002), turn, spot; float sun = dot(uSunAt, fn); vec2 slip = vec2(dot(v.xz, t), v.y) / max(abs(dot(v, fn)), .14), ray = clamp(vec2(dot(uSunAt.xz, t), uSunAt.y) / max(sun, .1), -4., 4.);
    float below = high - at.y, own = vSeed, own2 = fract(vSeed * 7.31), own3 = fract(vSeed * 29.3), fine = 1. - smoothstep(.03, .07, max(wide.x * .4, wide.y)); bool street = vFront > 1.5, over = vFront > .9, shops = vFront > 3.5; tilt = vec2(0.); veil = 0.; lamp = 0.;
    float warmth = vPaint.g / max(vPaint.r, .001), bright = dot(vPaint, vec3(.3, .59, .11));
    int m = k == 0 ? 0 : k == 1 ? (bright > .24 ? (own2 < .5 ? 1 : 0) : warmth > .33 && bright < .19 ? 2 : warmth < .6 ? 0 : 4) : k == 2 ? (bright < .29 ? 6 : 1) : k == 4 ? (warmth < .64 || bright > .36 ? 0 : 3) : k == 5 ? (warmth < .6 ? 0 : 7) : k == 6 ? (warmth < .5 || own2 < .3 ? 0 : own2 < .65 ? 3 : 4) : 5; if (vFront < .9 && (k == 2 || k == 1 || k == 7)) m = 0;
    if (faced > 1.5) m = 2; else if (faced > .5) m = at.y < foot + storeys.x * cell.y && fract(vSeed * 11.3) < (k == 2 ? .18 : .40) + sG.z ? 8 : k == 2 ? m : 1; vec3 c = wall; bool base = (k == 2 || k == 0 && faced > .5) && street && at.y < foot + max(storeys.x, 1.) * cell.y + .1 && !shops;
    if (m == 7) { float lap = own2 < .5 ? .115 : .19, y = fract(at.y / lap); c = wall * (.97 + .06 * hash(vec3(floor(at.y / lap), floor(at.x / 3.6 + hash(vec3(floor(at.y / lap), 1., face))), face))) * (1. - .42 * (1. - smoothstep(.02, .05, wide.y)) * inside(-.2, .10, y, w.y / lap)); tilt.y -= .10 * fine; c *= .96 + .08 * surface(at, 5).r; }
    else if (k != 3) { bool rough = sG.z > .5 && k == 1 && faced < .5 && at.y < foot + cell.y * .96 && over; c = skin(wall, rough ? 8 : m, at, wide, face, rough ? 0. : m == 1 || m == 6 ? (base ? .045 : k == 1 ? .005 : .010) : m == 2 && own3 > .4 ? .006 : 0.); }
    // A painted ground floor: about one brick walk-up in three has its first floor under a coat of grey, cream, oxblood, black or slate (job 205, after the tax photographs; which houses is by chance).
    if (k == 0 && faced < .5 && street && !shops && tall > 9. && tall < 26. && fract(vSeed * 13.7) < .36 && at.y < foot + cell.y - .12) { float q = fract(vSeed * 41.3); vec3 coat = q < .3 ? vec3(.20, .20, .19) : q < .5 ? vec3(.42, .38, .30) : q < .7 ? vec3(.06, .035, .028) : q < .85 ? vec3(.03, .03, .032) : vec3(.10, .13, .16); c = mix(coat * (.9 + .2 * min(2., dot(c, vec3(.333)) / max(dot(wall, vec3(.333)), .01))), c, .08); }
    if (k == 8 && m == 5) { vec2 d = vec2(line(abs(fract(g.x + .5) - .5) * cell.x, .008, w.x), line(abs(fract(g.y + .5) - .5) * cell.y, .008, w.y)) * min(vec2(1.), .02 / wide); c *= 1. - .55 * max(d.x, d.y); }
    float dirt; vec3 worn = weather(at, wide, face, m, below, dirt); c *= mix(vec3(1.), worn, k == 3 || k == 8 ? .25 : k == 7 ? .5 : m == 1 ? .75 : 1.); if (k != 3) c = aged(c, m, at, wide, face, below, street, dirt);
    vec3 plain = c;

    vec2 id = floor(g), q = (g - id) * cell, lo = p.xz * cell, hi = p.yw * cell; float D = sA.z, arch = 0.; bool ribbon = p.y - p.x > .985; if (ribbon) { lo.x = -9.; hi.x = cell.x + 9.; } int what = holes && at.y > foot && id.y < last ? 1 : 0;   // 0 nothing 1 a window 2 a house door 3 a lobby 4 a low window with bars 5 a gate
    float topY = foot + hi.y + id.y * cell.y; if (what == 1 && (topY < 1.4 || foot + lo.y + id.y * cell.y < .3)) what = 0;
    if (k == 5 && hash(vec3(id, face)) < (street ? .06 : .32)) what = 0;
    float doorBay = vFront > 2.2 && vFront < 3.5 ? -9. : own2 < .5 ? 0. : n - 1.;
    if (what == 1) {
      if (k == 1 && foot > 0. && id.y < .5) lo.y = .10 * cell.y;                                             // tall parlour windows
      if (k == 1 && foot > 0. && last > 2.5 && id.y > last - 1.5) hi.y -= .07 * cell.y;                       // and lower ones under the cornice (rowhouses.js has the same sum)
      arch = arched(k, id.y, last, foot, hi.x - lo.x);
    }
    if (street && !shops && n > .5) {
      if (k == 1 && foot > 0.) {   // a stoop leads up to the parlour floor; below it is a low floor with bars
        if (at.y < foot) { what = id.x == doorBay ? 0 : 4; q.y = at.y; lo.y = .55; hi.y = min(foot - .45, 1.95); arch = 0.; }
        if (id.x == doorBay && at.y >= foot && id.y < .5) { what = 2; lo.y = 0.; lo.x = cell.x * .5 - .62; hi.x = cell.x * .5 + .62; hi.y = min(2.75, cell.y * .84); }
      } else if (k == 5 || k == 1) { if (id.x == doorBay && id.y < .5) { what = 2; ribbon = false; lo = vec2(cell.x * .5 - .47, .3); hi = vec2(cell.x * .5 + .47, 2.62); arch = 0.; } }
      else if (k == 6 && id.y < .5) { if (hash(vec3(id.x, face, 9.)) < .4) { what = 5; lo = vec2(.10 * cell.x, 0.); hi = vec2(.90 * cell.x, 3.3); } }
      else if (run.y > 8. && k != 3 && k != 7 && k != 6 && at.y < min(cell.y, 4.) && entered(at, run)) { float x = run.x - run.y * .5; vec2 mid = (vec2(id.x, id.x + 1.) * cell.x) - run.y * .5; if (abs(x) < 2.) { what = 3; ribbon = false; arch = 0.; q = vec2(x + 2., at.y); lo = vec2(.9, 0.); hi = vec2(3.1, 2.65); } else if (mid.x < 2. && mid.y > -2.) what = 0; }
    }

    // Ornament of the wall itself: courses of stone, corners, a plinth, columns.
    float sillDepth = sD.y;
    if (over && k != 3 && sD.w > .5 && tall > 6.) {   // courses of stone: over the lowest floors, under the top one, at the sills, or the edge of every floor
      // Only the nearest one: a loop over them is written out three times in the finished program.
      bool slabs = sD.w > 7.5; vec3 at3 = foot + vec3(storeys.x > 0. ? storeys.x * cell.y : shops ? .12 : cell.y * (k == 1 && foot > 0. ? .02 : 1.02), (last - max(storeys.y, 1.)) * cell.y, slabs ? floor(g.y + .5) * cell.y : (floor(g.y - p.z + .5) + p.z) * cell.y - .06), off = abs(at.y - at3) + vec3(has(sD.w, 1.) ? 0. : 99., has(sD.w, 2.) && last > 3.49 ? 0. : 99., has(sD.w, slabs ? 8. : 4.) && at3.z > foot + .1 && at3.z < foot + last * cell.y + .2 ? 0. : 99.);
      bool minor = off.z < min(off.x, off.y); float y = minor ? at3.z : off.x < off.y ? at3.x : at3.y, h = !minor ? .13 : slabs ? .11 : .075, far = !minor ? .09 : slabs ? .02 : .05;
      if (min(off.x, min(off.y, off.z)) < 1.1) { vec3 stone = slabs && minor ? mix(wall, vec3(.46, .45, .42), .8) : trim; float b = jut(at, slip, vec2(-1e4, y - h), vec2(1e4, y + h), far, w, turn, spot); c = mix(c, stone * (1. + dirt * .3), b); tilt = mix(tilt, turn + vec2(0., (spot.y - y) * 5.), b); veil = max(veil, shade(at, ray, vec2(-1e4, y - h), vec2(1e4, y + h), far, w) * (1. - b)); c *= 1. - .30 * (1. - b) * under(y - h - at.y, .30) * step(.05, far); }
    }
    if (over && run.y > 5. && own2 < sD.z && tall > 6. && at.y > foot && below > .9) { float row = floor(at.y / .42), long_ = mod(row, 2.) < 1. ? .62 : .40, d = min(run.x, run.y - run.x), f = fract(at.y / .42) * .42; float b = 1. - smoothstep(long_ - w.x, long_ + w.x, d); c = mix(c, trim * (1. - .4 * (1. - inside(.012, .408, f, w.y))) * (1. + dirt * .3), b); tilt *= 1. - b; }   // corner stones
    if (street && !shops && k != 3 && k != 5 && k != 7 && foot < .1 && at.y < 1.1) { float b = jut(at, slip, vec2(-1e4, -1.), vec2(1e4, .82), .05, w, turn, spot); vec3 stone = k == 0 || k == 4 ? mix(trim, vec3(.33, .32, .30), .6) : trim * .82; c = mix(c, stone * (.8 + .4 * surface(at, 6).r), b); tilt = mix(tilt, turn, b); }   // the plinth
    if (k == 7 && over) {   // columns between the windows, a ledge over every floor
      float x = (abs(fract(g.x + .5) - .5)) * cell.x * sign(fract(g.x + .5) - .5), r = min(p.x * cell.x * .62, .22), y = q.y, shaft = line(x, r, w.x), cap = max(inside(hi.y - .05, hi.y + .22, y, w.y), inside(lo.y - .42, lo.y - .05, y, w.y)) * line(x, r * 1.3, w.x); if (at.y > foot) { tilt = mix(tilt, vec2(x / r * 1.6, 0.), shaft * step(lo.y - .4, y) * step(y, hi.y + .2)); c *= 1. - .35 * smoothstep(.55, 1., abs(x) / r) * shaft - .4 * inside(r, r * 1.35, abs(x), w.x); tilt = mix(tilt, vec2(0., (fract(y / .11) - .5) * 1.4 * fine), cap); }
      float e = foot + floor((at.y - foot) / cell.y + .5) * cell.y, b = jut(at, slip, vec2(-1e4, e - .11), vec2(1e4, e + .10), .28, w, turn, spot) * step(foot - .1, e); c = mix(c, wall * (1. + dirt * .3), b); tilt = mix(tilt, turn + vec2(0., (fract((spot.y - e) / .1) - .5) * 1.2 * fine), b); veil = max(veil, shade(at, ray, vec2(-1e4, e - .11), vec2(1e4, e + .10), .28, w) * (1. - b));
    }

    if (k == 3) {   // a curtain wall: thin posts, a panel in front of each floor slab, glass, and offices with strip lights
      bool hall = street && at.y < 5.; vec2 key = id + vec2(start, 0.); float who = hash(vec3(key, face + vSeed * 91.)), area = hash(vec3(floor(key / vec2(4., 3.)), face)), y = hall ? at.y : q.y, slab = hall ? line(at.y - 4.85, .28, w.y) : 1. - smoothstep(lo.y - w.y, lo.y + w.y, y), post = jut(vec2(q.x < cell.x * .5 ? q.x : q.x - cell.x, 0.), vec2(slip.x, 0.), vec2(-.035, -9.), vec2(.035, 9.), ribbon ? .01 : .06 + sE.z, w, turn, spot) * (ribbon ? step(lo.y, y) : 1.), rail = max(line(y - (hall ? 2.7 : lo.y), .03, w.y), hall ? line(y - .06, .08, w.y) : line(y, .02, w.y)); post *= min(1., .16 / wide.x); rail *= min(1., .08 / wide.y);
      vec3 tint = clamp(vPaint * 1.25, 0., 1.), pan = vPaint * (1. + sG.y) * (.34 + .46 * (.25 + .35 * who + .3 * area)); float drop = who < .4 ? .15 + .7 * fract(who * 17.) : 0., on = hall ? 1. : max(step(.84, hash(vec3(key + .5, face))), step(.93, area));
      vec2 u = vec2(q.x, hall ? at.y : q.y - lo.y); vec2 far = u + slip * .1; float d = (slip.y > 0. ? (hall ? 4.6 : hi.y - lo.y + .25) - u.y : u.y + (hall ? 0. : .5)) / max(abs(slip.y), .02), deep = min(d, hall ? 9. : 8.); vec2 h = at + slip * deep; vec3 in_ = deep < d ? vec3(.55, .54, .50) * (.8 + .2 * step(.5, fract(h.x / 5.))) : slip.y > 0. ? vec3(.62) : vec3(.24, .23, .22); float strips = slip.y > 0. && deep >= d ? line(fract(deep / 2.4) - .5, .06, .02) * step(.2, fract(h.x / 1.5)) : 0.;
      float blind = hall ? 0. : smoothstep(-w.y, w.y, u.y - (hi.y - lo.y) * (1. - drop)); in_ = mix(in_, vec3(.7), blind); light(in_, on * (1. - slab) * (mix(.50 / (1. + .06 * deep) + strips, .5, blind)), .85, true); lampTone = mix(lampTone, lampTone * tint * 1.6, .35);
      c = mix(pan, in_ * tint * .30, hall ? .7 : .30 + .3 * blind); c = mix(c, vPaint * .50 * sE.y * (1. + dirt * .2), slab); if (has(sD.w, 8.) && !hall) c = mix(c, vec3(.55, .55, .53), line(q.y - step(.5, g.y - id.y) * cell.y, .13, w.y)); c = mix(c, sE.z > .1 ? framed : vPaint * .55 + .03, max(rail, post)); tilt = mix(vec2(0.), turn, post); shine = mix(.85, .45, slab) * (1. - .8 * max(rail, post)); lamp *= 1. - max(rail, post); warp = (vec3(who, area, fract(who * 13.)) - .5) * .03; c = mix(c, hung.rgb, hung.a); veil = max(veil, hungShade); shine *= 1. - hung.a; lamp *= 1. - hung.a; bend = vec3(t.x * tilt.x, tilt.y, t.y * tilt.x); return c;
    }

    if (sE.y != 1. && holes && at.y > foot + max(storeys.x * cell.y, lo.y) && id.y < last && k != 3) {   // panels between a window and the one above it
      float x = inside(lo.x - .01, hi.x + .01, q.x, w.x) * (1. - inside(lo.y - .02, hi.y + .02, q.y, w.y)); c = mix(c, plain * sE.y, x); float d = q.y < lo.y ? lo.y - q.y : q.y - hi.y, e = min(d - .10, min(q.x - lo.x, hi.x - q.x) - .10); c *= 1. - .25 * x * line(e, .012, w.y) * min(1., .02 / w.y); c *= 1. - .3 * x * exp(-max(min(q.x - lo.x, hi.x - q.x), 0.) / .08) * step(.05, sE.z);
    }
    if (what > 0) {
      vec2 mid = (lo + hi) * .5, half_ = (hi - lo) * .5; float over_ = arch > 0. ? bow((q.x - mid.x) / half_.x, arch) : 0., open = inside(lo.x, hi.x, q.x, w.x) * inside(lo.y, hi.y - over_, q.y, w.y); vec2 h = q + slip * D; bool door = what == 2 || what == 3 || what == 5;
      if (open < 1.) {   // what frames the opening
        if (!door && sillDepth > 0. && q.y < lo.y + .35) {
          vec2 a = vec2(lo.x - .07, lo.y - .13), b = vec2(hi.x + .07, lo.y); if (sD.x < .5) { a.x = lo.x; b.x = hi.x; } if (sD.x > 6.5 && sD.x < 7.5) a.y -= .05; float s = jut(q, slip, a, b, sillDepth, w, turn, spot); c = mix(c, k == 5 ? vec3(.60) : trim * (1.04 + dirt * .3), s); tilt = mix(tilt, turn, s); veil = max(veil, shade(q, ray, a, b, sillDepth, w) * (1. - s)); c *= 1. - .30 * step(q.y, lo.y - .13) * smoothstep(1.3, .0, lo.y - .13 - q.y) * inside(lo.x, hi.x, q.x, .10) * max(0., .15 - dirt * 1.6); { float some = hash(vec3(id, face + 5.)); if (some > .35) c *= sillRun(min(q.x - lo.x + .07, hi.x + .07 - q.x), lo.y - .13 - q.y, max(wide.x, wide.y), m, some); }   // the sill, and where the rain runs off it
        }
        float rise = q.y - hi.y + over_, along = q.x - mid.x;
        float kind = what == 2 && k != 5 ? 2. : sD.x; if (rise < -1.4 && kind < 4.5) {}
        else if (kind > .5 && kind < 1.5) { float band = inside(lo.x - .10, hi.x + .10, q.x, w.x) * inside(0., .20, rise, w.y); c = mix(c, trim * (1. + dirt * .3), band); tilt *= 1. - band; }   // a flat stone
        else if (kind > 1.5 && kind < 2.5 || kind > 6.5 && kind < 7.5) {   // a lintel that sticks out like a small roof, or a hood on two brackets
          bool hood = kind > 3.; float far = hood ? .26 : k == 1 ? .15 : .10, e = hood ? .19 : .12; vec2 a = vec2(lo.x - e, hi.y + (hood ? .24 : .14)), b = vec2(hi.x + e, hi.y + (hood ? .38 : .28));
          if (arch < .3) { c = mix(c, trim * (1. + dirt * .3) * .96, inside(lo.x - e * .6, hi.x + e * .6, q.x, w.x) * inside(0., a.y - hi.y, rise, w.y)); if (hood) { float side = along < 0. ? lo.x - .10 : hi.x + .10; vec2 a2 = vec2(side - .07, hi.y - .24), b2 = vec2(side + .07, hi.y + .24); float s = jut(q, slip, a2, b2, .16, w, turn, spot); c = mix(c, trim * (1. + dirt * .3), s); tilt = mix(tilt, turn, s); veil = max(veil, shade(q, ray, a2, b2, .16, w) * (1. - s)); }
            float s = jut(q, slip, a, b, far, w, turn, spot); c = mix(c, trim * (1. + dirt * .3), s); tilt = mix(tilt, turn, s); veil = max(veil, shade(q, ray, a, b, far, w) * (1. - s)); }
          else { float ring = smoothstep(-w.x, w.x, .16 - abs(length(vec2(along, q.y - hi.y + half_.x)) - half_.x - .08)) * step(hi.y - half_.x, q.y); c = mix(c, trim, ring); }
        } else if (kind > 2.5 && kind < 3.5) {   // a wedge of bricks or stones with a keystone
          float lean = abs(along) - half_.x - max(rise, 0.) * .36, band = (1. - smoothstep(-w.x, w.x, lean)) * inside(0., .27, rise, w.y), key = (1. - smoothstep(-w.x, w.x, abs(along) - .075 - max(rise, 0.) * .16)) * inside(-.01, .35, rise, w.y), j = fract(along / .075 - along * rise * 1.4); c = mix(c, wall * mix(.90, 1.05, step(.1, j) * fine), band); vec2 a = vec2(mid.x - .10, hi.y), b = vec2(mid.x + .10, hi.y + .35); c = mix(c, trim * (1.04 + dirt * .3), arch > .3 ? 0. : key); if (own2 > .5) c = mix(c, trim * (1. + dirt * .3) * mix(.86, 1., step(.06, j)), band * (1. - key)); veil = max(veil, shade(q, ray, a, b, .05, w) * (1. - key) * (1. - open)); if (arch > .3) { float ring = smoothstep(-w.x, w.x, .20 - abs(length(vec2(along, q.y - hi.y + half_.x)) - half_.x - .10)) * step(hi.y - half_.x, q.y); c = mix(c, trim, max(ring, key)); }
        } else if (kind > 3.5 && kind < 4.5) { float band = inside(lo.x - .10, hi.x + .10, q.x, w.x) * inside(0., .21, rise, w.y), t = (q.x - lo.x) / .067 - along * rise * 1.2; c = mix(c, wall * (.82 + .24 * hash(vec3(floor(t), id.y, face))) * (1. - .3 * fine * (1. - inside(.08, .92, fract(t), w.x / .067))), band * step(.5, fine + .5)); tilt *= 1. - band; }   // bricks on end
        else if (kind > 7.5 && kind < 8.5) {   // stone all round, on the best floors with a small ledge above
          float e = .17, s = inside(lo.x - e, hi.x + e, q.x, w.x) * (arch > .3 ? step(q.y, hi.y - half_.x) * step(lo.y, q.y) : inside(lo.y - .02, hi.y + e, q.y, w.y)); if (arch > .3) s = max(s, smoothstep(-w.x, w.x, e - max(length(vec2(along, q.y - hi.y + half_.x)) - half_.x, 0.)) * step(hi.y - half_.x, q.y)); c = mix(c, trim * (1.03 + dirt * .3), s); tilt *= 1. - s; c *= 1. - .18 * s * line(max(abs(along) - half_.x, rise) - .11, .012, w.x) * min(1., .02 / w.x);
          if (id.y < storeys.x + 1.5 && arch < .3) { vec2 a = vec2(lo.x - .24, hi.y + e + .08), b = vec2(hi.x + .24, hi.y + e + .20); float j = jut(q, slip, a, b, .18, w, turn, spot); c = mix(c, trim * (1.05 + dirt * .3), j); tilt = mix(tilt, turn, j); veil = max(veil, shade(q, ray, a, b, .18, w) * (1. - j)); }
        } else if (kind > 8.5) {   // rough stone, and a band where the arches spring
          float s = inside(lo.x - .22, hi.x + .22, q.x, w.x) * inside(-.02, .40, rise, w.y); if (arch > .3) s = smoothstep(-w.x, w.x, .17 - abs(length(vec2(along, q.y - hi.y + half_.x)) - half_.x - .17)) * step(hi.y - half_.x, q.y); vec4 t = surface(q + id * 1.7, 8); c = mix(c, trim * (.62 + .62 * t.a) * (1. + dirt * .3), s); tilt = mix(tilt, (t.gb - .5) * 3., s);
        } else if (kind > 4.5 && k == 5) {   // white boards around it, shutters on some
          float s = inside(lo.x - .10, hi.x + .10, q.x, w.x) * inside(lo.y - .02, hi.y + .12, q.y, w.y); c = mix(c, vec3(.60), s); tilt *= 1. - s; if (what == 1 && kind > 5.5) { float x = abs(along) - half_.x - .10, b = inside(0., .34, x, w.x) * inside(lo.y, hi.y, q.y, w.y); vec3 paint = own2 < .3 ? vec3(.03, .035, .04) : own2 < .6 ? vec3(.03, .09, .06) : own2 < .8 ? vec3(.04, .07, .15) : vec3(.20, .03, .03); c = mix(c, paint * (1. - .5 * fine * step(.6, fract(q.y / .05)) * inside(.05, .29, x, w.x)), b); tilt = mix(tilt, vec2(0., -.3 * fine), b); }
        }
      }
      if (open > 0.) {
        vec2 lift = tilt; tilt = vec2(0.); float over2 = arch > 0. ? bow((h.x - mid.x) / half_.x, arch) : 0., seen = inside(lo.x, hi.x, h.x, w.x) * inside(what == 1 || what == 4 ? lo.y : -9., hi.y - over2, h.y, w.y); vec2 u = h - lo, size = hi - lo; vec2 pid = id; if (ribbon) { u.x = h.x; size.x = cell.x; if (u.x < 0. || u.x > cell.x) { pid.x += u.x < 0. ? -1. : 1.; u.x -= (pid.x - id.x) * cell.x; } } vec3 s; float a = hash(vec3(id, face + 41.));
        if (what == 1 || what == 4) s = window(k, u, size, size.y - over2, w, slip, pid + (what == 4 ? 60. : 0.), face); else if (what == 5) s = shutter(u, w, a); else s = doorway(u, size, w, slip, what - 2, what == 3 ? fract(face * .37) : k == 1 || k == 5 ? fract(face * .37 + own) : a);
        if (what > 1 && at.y + slip.y * D < 0.) s = vec3(.22);
        // The sides of the opening, and the shadow of its edge on what lies back in it.
        vec2 lit = h + ray * D; veil = 1. - inside(lo.x, hi.x, lit.x, w.x + .01) * (1. - smoothstep(-.01 - w.y, .01 + w.y, lit.y - hi.y + over2));
        if (seen < 1.) { vec2 away = max(lo - h, h - hi); vec3 side = (h.y < lo.y ? trim : plain) * .82; s = mix(side, s, seen); shine *= seen; lamp *= seen; tilt = mix(away.x > away.y ? vec2(h.x < mid.x ? 4. : -4., 0.) : vec2(0., h.y < mid.y ? 4. : -4.), tilt, seen); veil *= seen; }
        s *= .72 + .28 * smoothstep(0., .22, min(min(h.x - lo.x, hi.x - h.x), hi.y - over2 - h.y) + .06);   // less light gets into corners
        if ((k == 0 && sF.z < 1. || k == 4 && own2 > .4 && sF.z < 1.) && what == 1 && a < .11 && hi.x - lo.x > .8 && !ribbon) { vec2 lo2 = vec2(mid.x - .31, lo.y + .02), hi2 = vec2(mid.x + .31, lo.y + .43); float b = jut(q, slip, lo2, hi2, .24, w, turn, spot); vec2 e = spot - lo2; s = mix(s, vec3(.40, .40, .37) * (turn == vec2(0.) ? 1. - .45 * fine * step(.5, fract(e.y / .035)) * inside(.05, .57, e.x, w.x) : 1.), b); tilt = mix(tilt, turn, b); shine *= 1. - b; lamp *= 1. - b; veil *= 1. - b; }   // air conditioner
        if (what == 4) { float b = max(line(fract(q.x / .13) - .5, .010 / .13, w.x / .13) * min(1., .04 / wide.x), line(fract((q.y - lo.y) / .6) - .5, .02, w.y / .6)); s = mix(s, vec3(.02), b); shine *= 1. - b; lamp *= 1. - b; }
        c = mix(c, s, open); tilt = mix(lift, tilt, open); shine *= open; lamp *= open;
      }
    }
    if (sE.z > 0. && n > .5 && (over || k == 6) && k != 3 && at.y > foot + storeys.x * cell.y && !ribbon) {   // piers run up between the windows, or between groups of three, and the panels under these lie back a little
      float each = threes() ? 3. : 1., nth = floor(g.x / each + .5); vec2 lane = vec2((g.x / each - nth) * each * cell.x, at.y); if (sC.x > 6.5 && (nth < .5 || nth > n - .5)) lane.x = 99.; float wide_ = (sB.x + (each > 2. ? sC.y : 0.)) * cell.x - .03, far = sE.z, b = jut(lane, slip, vec2(-wide_, -9.), vec2(wide_, 1e4), far, w, turn, spot), s = shade(lane, ray, vec2(-wide_, -9.), vec2(wide_, 1e4), far, w) * (1. - b);
      c *= 1. - .35 * (1. - b) * exp(-max(abs(lane.x) - wide_, 0.) / .10); c = mix(c, plain * (1. - .22 * (1. - smoothstep(.0, .05, wide_ - abs(spot.x)))), b); tilt = mix(tilt, turn, b); shine *= 1. - b; lamp *= 1. - b; veil = max(veil * (1. - b), s);
    }
    if (sF.z > .5 && sF.z < 1.5 && over && what == 1 && (id.y == max(storeys.x, 1.) || last > 6. && id.y == last - 2.) && mod(id.x + floor(own3 * 3.), n > 4. ? 2. : 1.) < .5) {   // an iron railing before the best windows
      vec2 a = vec2(lo.x - .12, lo.y - .10), b = vec2(hi.x + .12, lo.y + .86); float s = jut(q, slip, a, vec2(b.x, lo.y - .02), .34, w, turn, spot); c = mix(c, trim * .95, s); shine *= 1. - s; float e = jut(q, slip, a, b, .32, w, turn, spot) * max(line(fract(spot.x / .11) - .5, .10, w.x / .11) * min(1., .05 / w.x), line(b.y - spot.y - .03, .025, w.y)); c = mix(c, vec3(.02), e); shine *= 1. - e; lamp *= 1. - e; veil = max(veil, .4 * shade(q, ray, a, b, .32, w) * (1. - s));
    }
    if (k == 1 && street && !shops && foot > 0. && n > .5 && at.y < foot) {   // the stoop, seen from the front: steps between two low walls
      float x = run.x - (doorBay + .5) * cell.x, step_ = foot / 11., y = fract(at.y / step_), b = line(x, .95, w.x), wing = b - line(x, .72, w.x); vec3 stone = wall * (m == 0 ? vec3(.8) : vec3(1.)) * (.85 + .3 * surface(at, 2).r); stone = mix(stone, vec3(dot(stone, vec3(.33))), m == 0 ? .7 : 0.);
      c = mix(c, mix(stone * (1. - .45 * (1. - smoothstep(.0, .35, y))) * (1. + .35 * smoothstep(.8, .95, y)), stone * .92, wing), b); tilt = mix(tilt, vec2(0., (1. - wing) * .5 * smoothstep(.75, .95, y)), b); shine *= 1. - b; lamp *= 1. - b; veil = mix(veil, 0., b); c *= 1. - .35 * inside(.95, 1.2, abs(x), .06) * step(sun, 10.);
    }
    if (what == 3 || street && !shops && run.y > 8. && k != 3 && k != 1 && k < 5 && entered(at, run)) {   // the lobby's surround, two lamps, and on some a canopy
      float x = run.x - run.y * .5, frame = line(x, 1.42, w.x) * (1. - smoothstep(-w.y, w.y, at.y - 3.05)) * (1. - line(x, 1.1, w.x) * (1. - smoothstep(-w.y, w.y, at.y - 2.65))); c = mix(c, trim * (1.02 + dirt * .3), frame); tilt *= 1. - frame; vec2 l = vec2(abs(x) - 1.75, at.y - 2.15); float bulb = 1. - smoothstep(.10 - w.x, .10 + w.x, length(l * vec2(1., .62))); c = mix(c, vec3(.30, .28, .23) * (.6 + .8 * smoothstep(.1, -.1, l.x + l.y)), bulb); shine *= 1. - bulb; float gleam = bulb + .22 * exp(-dot(l, l) * 2.2) * (1. - lamp); if (gleam > lamp) { lampTone = vec3(1., .76, .46); lamp = gleam; }
      if (hash(vec3(face, 3., 77.)) < .5) { vec2 a = vec2(-1.25, 2.72), b = vec2(1.25, 3.05); float s = jut(vec2(x, at.y), slip, a, b, 2.4, w, turn, spot); vec3 cloth = CLOTH[int(fract(face * .173) * 6.)]; c = mix(c, cloth, s); tilt = mix(tilt, turn, s); shine *= 1. - s; lamp *= 1. - s; veil = max(veil * (1. - s), shade(vec2(x, at.y), ray, a, b, 2.4, w) * (1. - s)); }
    }

    c = mix(c, hung.rgb * (1. + dirt * .3), hung.a); tilt = mix(tilt, hungTurn, hung.a); shine *= 1. - hung.a; lamp *= 1. - hung.a; veil = max(veil, hungShade) * (1. - hung.a);

    // The top: a cornice on brackets, or a plain coping. On brick the cornice is painted dark nearly always (green, brown, oxblood, black), and its face is darker towards the slab that hangs over it: job 205, after the tax photographs.
    if (k != 8 && (k != 5 || sE.w > .5) && tall > 5. && below < 3.) {
      bool stone = sE.w > 1.5 && sE.w < 2.5, wooden = sE.w > 3.5 && sE.w < 4.5, grand = over && (sE.w > .5 && sE.w < 2.5 || wooden) && below > -.5, edge = sE.w > 4.5; vec3 paint = k == 0 && !stone && own2 > .22 ? (own3 < .3 ? vec3(.030, .045, .032) : own3 < .55 ? vec3(.050, .034, .022) : own3 < .8 ? vec3(.045, .016, .012) : vec3(.016, .016, .018)) : trim; paint *= 1. + dirt * .3; vec2 a = vec2(-1e4, high - .24), b = vec2(1e4, high + 9.);
      if (sE.w > 2.5 && sE.w < 3.5 && over && tall > 6. && at.y > high - 1.15) {   // a parapet: a pattern of bricks between two courses, and here and there a raised stone
        float x = (run.y > 0. ? run.x : at.x) / cell.x, f = abs(fract(x) - .5) * cell.x, y = high - .66 - at.y, d = own3 < .4 ? f + abs(y) : own3 < .7 ? max(f, abs(y) * 1.6) : 9., mark = 1. - smoothstep(.26 - w.x, .26 + w.x, d); c = mix(c, trim * (1. + dirt * .3), max(mark * .85, line(at.y - high + 1.10, .05, w.y))); if (own3 >= .7) c *= 1. - .16 * fine * step(.5, fract(at.x / .134 + .5 * mod(floor(at.y / .067), 2.))) * step(abs(y), .3);
      }
      if (!grand) { a.y = high - (edge ? .14 : .24); float s = jut(at, slip, a, b, edge ? .02 : .05, w, turn, spot); c = mix(c, (edge ? mix(framed, vec3(.30), .4) : trim) * (1. + dirt * .3), s); tilt = mix(tilt, turn, s); veil = max(veil, shade(at, ray, a, b, .05, w) * (1. - s)); }
      else {
        float out_ = stone ? .62 : wooden ? .24 : .60, each = stone ? .42 : wooden ? .30 : own < .5 ? .82 : cell.x * .5, step_ = run.y > 0. ? run.y / max(1., floor(run.y / each + .5)) : .8, thick = stone ? .20 : wooden ? .12 : .16, tall = stone ? .22 : wooden ? .12 : .50, i, f; a.y = high - .36; float low = wooden ? .62 : stone ? 1.02 : 1.18, frieze = inside(high - low, high + 9., at.y, w.y); c = mix(c, paint * (.58 + .42 * smoothstep(.0, .75, high - .36 - at.y)), frieze); tilt = mix(tilt, vec2(0.), frieze); shine *= 1. - frieze; lamp *= 1. - frieze; float dark = shade(at, ray, a, b, out_, w); c *= 1. - .38 * under(high - low - at.y, .55) * (1. - frieze);
        vec2 e = vec2((run.y > 0. ? run.x : at.x), at.y); float back = e.x - slip.x * out_ * .8; i = floor(back / step_); e.x -= (i + .5) * step_; vec2 lo2 = vec2(-thick * .5, high - .36 - tall), hi2 = vec2(thick * .5, high - .34); float s = jut(e, slip, lo2, hi2, out_ * .8, w, turn, spot); c = mix(c, paint * 1.03, s); tilt = mix(tilt, turn == vec2(0.) ? vec2(0., (spot.y - high + .36 + tall * .5) / tall * 2.2) : turn, s); dark = max(dark, shade(e, ray, lo2, hi2, out_ * .8, w)) * (1. - s);   // brackets, or small teeth of stone
        s = jut(at, slip, a, b, out_, w, turn, spot); f = spot.y - high + .36; c = mix(c, paint * (turn.y < 0. ? .5 : 1.05), s); tilt = mix(tilt, turn == vec2(0.) ? vec2(0., mix(-.9, .7, step(.5, fract(f / .24))) * (.4 + .6 * fine)) : turn, s); veil = max(veil * (1. - frieze), dark * (1. - s));
      }
    }
    c *= 1. - (street ? .22 * exp(-max(at.y - vFoot.y, 0.) * 6.) : 0.);   // where wall and ground meet
    veil = max(veil, 1. - smoothstep(.0, .06, sun));   // on a wall that faces away from the sun, the sides of its windows get none either
    bend = vec3(t.x * tilt.x, tilt.y, t.y * tilt.x); return c;
  }

  /** The colour of the base of a wall: that of the wall above it, as facade() has it. Walls of glass and sheds stand on concrete. */
  vec3 footOf(vec2 at, vec3 fn) {
    if (vKind > 5.5 || abs(vKind - 3.) < .5) return vec3(.27, .265, .25); int k = int(clamp(vKind, 0., 8.)); style(k); vec3 wall = ownShade(vPaint, k);
    if (vFront < .9 && k != 5) { wall = common_(wall, k, .1); if (k != 4) wall = party(wall, sideOf(fn), 0., vFront > .4 ? .25 : .12, at); } return wall;
  }
  /** What shows below the ground floor where the ground falls away (hills.js): the wall goes on as a plain base in courses, with a ledge at its top, and where a whole storey is free of the ground, with small cellar windows; under a lobby door steps go down to the sidewalk, or the door itself is down here. All made up. */
  vec3 cellar(vec2 at, vec2 wide, vec2 run, vec3 paint) {
    paint = mix(paint, vec3(dot(paint, vec3(.34))) * vec3(1.05, 1., .92), .45);   // cement and dirt, less of the wall's own colour
    float down = -at.y, free_ = at.y - vFoot.y, fine = 1. - smoothstep(.05, .16, max(wide.y, wide.x * .4)), row = floor((down - .5) / 3.2), course = abs(fract(down / .62) - .5) * .62; vec3 c = paint * vec3(.84, .83, .82) * (.95 + .10 * hash(vec3(floor(at / vec2(1.24, .62)), 3.)) * fine);
    c *= 1. - .30 * (1. - smoothstep(.01, .02 + wide.y, .31 - course)) * fine; c *= 1. + .16 * inside(-.02, .22, down, max(wide.y, .01)) - .26 * inside(.22, .42, down, max(wide.y, .01));
    float n = run.y > 0. ? max(1., floor(run.y / 3.1 + .5)) : 0., bay = n > 0. ? run.y / n : 3.1, x = (n > 0. ? run.x : at.x) / bay, y = down - .5 - row * 3.2, id = floor(x), off = (fract(x) - .5) * bay;
    float mid = run.x - run.y * .5, near_ = 1. - smoothstep(.075, .12, max(wide.y, wide.x * .4)), low = footAt(at, mid); bool lobby = run.y > 8. && vFront > 1.5 && vFront < 3.5 && (vKind < .5 || abs(vKind - 2.) < .5 || abs(vKind - 4.) < .5 || vKind > 7.5), under = lobby && low <= -2.7;   // under: the lobby door is down here, on the sidewalk
    float ground = footAt(at, off), sill = -(.5 + row * 3.2 + 2.5); if (row >= 0. && !(under && abs(mid - off) < 1.9) && sill > ground + .5 && hash(vec3(id, row, vSeed * 91.)) > .12) {
      vec2 w = max(wide * .6, .004); float pane = inside(-.52, .52, off, w.x) * inside(1.05, 2.42, y, w.y), rim = inside(-.62, .62, off, w.x) * inside(.95, 2.56, y, w.y); vec3 glass_ = mix(vec3(.05, .055, .06), vec3(.16, .18, .20), hash(vec3(id, row, 5.)) * step(.55, hash(vec3(row, id, 8.)))); float bar = max(1. - smoothstep(.02, .02 + w.x, abs(off)), 1. - smoothstep(.02, .02 + w.y, abs(y - 1.72))) * fine;
      c = mix(c, paint * 1.08, rim * .7); c = mix(c, mix(glass_, vec3(.30, .30, .29), bar * .7), pane); shine = .45 * pane * (1. - bar); }
    // Steps up to a lobby door that stands higher than the sidewalk before it, see closeUp(): as they look from in front, with as much of each tread as the eye sees from its height.
    if (near_ > 0. && lobby && !under && low < -.12 && abs(mid) < 1.7) {
      float up_ = .30 * max(cameraPosition.y - (at.y - low), 0.) / max(distance(vWall.xz, cameraPosition.xz), .5), rise = .165, tread = up_ / (up_ + rise), e = clamp(wide.y / rise, .02, 1.), q = fract(down / rise), on = share(down / rise, 1. - tread, 1., e); vec3 stone = mix(paint, vec3(.40, .39, .365), .65);
      stone *= mix(.70 - .22 * (1. - smoothstep(0., .22 + e, q)), 1.12, on); float cheek = inside(1.32, 1.62, abs(mid), max(wide.x * .6, .004)); stone = mix(stone, mix(paint, vec3(.40, .39, .365), .5) * (1. - .35 * (1. - smoothstep(0., .05, abs(mid) - 1.32))), cheek); c = mix(c, stone, near_ * inside(-1.62, 1.62, mid, max(wide.x * .6, .004))); shine *= 1. - near_ * step(abs(mid), 1.62);
    }
    if (under && abs(mid) < 1.5) {
      vec2 w = max(wide * .6, .004), u = vec2(mid + .95, at.y - low - .05); float shine0 = shine, open = inside(0., 1.9, u.x, w.x) * inside(0., 2.3, u.y, w.y); c = mix(c, mix(paint, vec3(.40, .39, .365), .5) * 1.1, inside(-1.2, 1.2, mid, w.x) * inside(-9., 2.55, u.y, w.y)); vec3 d = doorway(u, vec2(1.9, 2.3), w, vec2(0.), 1, hash(vec3(vSeed * 37., 7., vHouse * 91.))); c = mix(c, mix(vec3(.06, .058, .055), d, near_), open); shine = mix(shine0, shine * near_, open);
    }
    return c * (1. - .24 * exp(-max(free_, 0.) * 5.)) * mix(.80, 1., smoothstep(0., 6., free_));
  }

  /** The colour of a wall. "run" is what measure() found. */
  vec3 facade(vec2 at, vec2 wide, float face, vec3 fn, vec2 run) {
    if (vKind > 8.5) return vPaint * (vPaint.r > vPaint.b * 1.2 ? 1. : .86 + .14 * smoothstep(.1, .3, fract(at.x / .9)) * (1. - smoothstep(.2, .6, wide.x)));   // machine rooms and tanks; ribs on the metal ones
    int k = int(clamp(vKind, 0., 8.)); style(k); framed = framePaint(); vec2 cell = sA.xy * vec2(.92 + .16 * fract(vSeed * 3.7), .95 + .10 * vSeed); vec4 p = sB;
    float high = vWallAt.y / max(vTop, .002), below = high - vWall.y, half_ = floor(high * 2. + .46) * .5;   // to the half metre, for decisions: the exact height trembles from pixel to pixel. Not + .5: many heights are whole quarters of a metre, and those would tremble all the same
    tall = half_ + .13; float shop = step(3.5, vFront), roofline = k == 3 || k == 8 ? .4 : .9, foot = shop > 0. ? max(2.6, min(4.6, high - .1)) : k == 1 && vFront > 1.5 && tall > 8. && sG.w < .5 ? 2.2 : 0., n = 0.;   // height of the building; metres down from its top; where its floors start
    // Whole bays fill the wall and whole floors its height, if both are known.
    if (run.y > 0.) { n = max(floor(run.y / cell.x + .5), step(k == 3 || k == 8 ? 0. : .42 * cell.x, run.y)); if (n > 2.5 && threes()) n = max(1., floor(n / 3. + .5)) * 3.; cell.x = run.y / max(n, 1.); } float room_ = high - foot - roofline; if (tall < 40. && room_ > cell.y * .6) cell.y = room_ / max(1., floor((half_ - foot - roofline) / cell.y + .5)); bool holes = run.y <= 0. || n > .5;
    vec2 g = vec2((run.y > 0. ? run.x : at.x) / cell.x, (at.y - foot) / cell.y), f = fract(g), aa = wide / cell; float fine = max(aa.x, aa.y), last = floor((tall < 40. ? room_ : half_ - foot - roofline) / cell.y + .02), start = run.y > 0. ? floor((at.x - run.x) / cell.x + .37) : 0.; vec2 key = floor(g) + vec2(start, 0.);   // key tells windows apart on neighbouring walls too
    float sharp = 1. - smoothstep(.30, .85, fine), all = (p.y - p.x) * (p.w - p.z); p = pane(floor(g.x), n, floor(g.y), last);
    vec3 wall = ownShade(vPaint, k); float sooted = k == 3 ? 0. : sooty(at + face * vec2(1.7, 2.3)); if (vFront < .9 && k != 3 && k != 5 && k != 8) { wall = common_(wall, k, at.y / high); if (k != 4) wall = party(wall, sideOf(fn), sooted, vFront > .4 ? .25 : .12, at); } float grain = hash(vec3(floor(at / vec2(.9, .45)), face)) - .5, blotch = hash(vec3(floor(at / vec2(7., 9.)), face + 3.)) - .5;
    wall *= 1. + (grain * .10 * (1. - smoothstep(.2, .9, wide.y)) * smoothstep(.02, .10, wide.y) + blotch * .09 * smoothstep(.02, .2, wide.y)) * (k == 3 ? .3 : 1.);
    float base = shop * (1. - step(foot, vWall.y)), own2 = fract(vSeed * 7.31), own3 = fract(vSeed * 29.3);
    if (n > 2.5 && half_ > 62. && (k == 3 || k == 4 || k == 8) && abs(floor(g.y) - last + (own3 < .3 ? 1. : own3 < .8 ? 2. : 9.)) < .5) { holes = false; wall = mix(wall * .22, vec3(.055, .058, .062), .6); }   // a floor for machines near the top of tall ones: louvres
    float body = step(floor(g.y) + .5, last) * step(k == 5 ? .6 : 1., vWall.y) * (holes ? 1. : 0.); if (below > high * .999) body = 0.;
    float who = hash(vec3(key, face + vHouse * 91.)); vec3 pan = mix(vec3(.022, .028, .034), vec3(.17, .20, .23), who * who * who);   // dark rooms, a few with the sky in them
    float area = hash(vec3(floor(key / vec2(4., 3.)), face)); if (k == 3) { float calm_ = calm(); pan = mix(vPaint * .24, vPaint * .92, mix(.10 + .42 * who * who + .42 * area, .28 + .10 * who * who + .16 * area, calm_)); } pan = afar(pan, key, at, face, k == 3 ? 0. : 1.);
    vec3 trim = trimOf(k, wall), brick = wall; faced = 0.; storeys = foundation(tall, last, shop);
    if (vFront > .9 && at.y < foot + storeys.x * cell.y && at.y >= foot * shop || at.y > foot + (last - storeys.y) * cell.y && storeys.y > 0.) { faced = 1.; wall = trimmed(wall, trim); }   // the lowest floors, and on some the top ones, are of stone
    if (k == 1 && foot > 0. && shop < 1. && at.y < foot && fract(vSeed * 7.31) < .66 && vPaint.g / max(vPaint.r, .001) < .6 && !brownstone(k)) { faced = 2.; wall = fract(vSeed * 23.9) < .72 ? vec3(.215, .135, .098) : vec3(.42, .385, .33); }   // the low floor of a brick row house
    bool bare = k != 3 && k != 5 && k != 8 && vFront < .9 && half_ < 80. && hash(vec3(floor(g.x), face, vHouse)) > (vFront < .4 ? .86 : tall < 32. ? .16 : .24); if (bare) holes = false;   // side walls between neighbours have few windows, one above the other, and backs a blank stretch here and there
    if (vFront > .9 && half_ > 19. && (k == 0 || k == 2)) { float q = fract(vHouse * 57.3 + vSeed); if (sE.y == 1. && q < .55) sE.y = q < .3 ? .42 : .68; if (sE.z == 0. && q > .16 && q < .66) sE.z = .08; }   // dark panels between the floors, piers that run up the front: on some houses both, on some one
    if (vFront > .9 && half_ > 21. && k != 1 && k != 3 && own2 > .4 && g.y > last - (half_ > 44. ? 3. : 2.) + p.z && g.y < last - 1. + p.w) sE.y = min(sE.y, .36);   // the top floors drawn together to tall windows between piers
    float unit = 5.2, nr = 0.; vec3 tone = vec3(0.); if (base > 0.) { if (run.y > 0.) unit = run.y / max(1., floor(run.y / 5.6 + .5)); float X = (run.y > 0. ? run.x : at.x) / unit; nr = floor(X); tone = mix(wall * .6, (vec3(hash(vec3(nr, face, 1.)), hash(vec3(nr, face, 2.)), hash(vec3(nr, face, 3.))) * .6 + .25) * vec3(.42, .30, .26), .5); }
    float px = max(wide.y, wide.x * .4), close = 1. - smoothstep(.075, .12, px), iron = 0., ironShade = 0., dim = mix(.86, 1., smoothstep(0., min(14., high * .6 + 1.), vWall.y - min(vFoot.y, 0.))); vec3 c;   // less sky reaches the foot of a wall
    if (sharp > 0. && !bare && (k == 0 || k == 1) && tall > 12.5 && tall < 25. && vFront > 1.5 && hash(vec3(face, vHouse, 7.)) < sF.w && vWall.y > 4.6 && below > 1.4) { vec3 v = normalize(vWall - cameraPosition); vec2 slip = vec2(dot(v.xz, vec2(-fn.z, fn.x)), v.y) / max(abs(dot(v, fn)), .22); iron = escape(g - slip * .9 / cell, cell, aa) * smoothstep(uIron * .93, uIron + .01, distance(vWall, cameraPosition)); ironShade = escape(g - vec2(.45, -.6) / cell, cell, aa * 2.); }
    #ifndef CLOSE
    close = 0.;   // this program stands in for the one that has it, while that is being made
    #endif
    close *= step(base, .5);   // shops close by are real shapes, see shops.js
    if (sF.z > 1.5 && vFront > .4 && n > .5 && aa.y < 1.2) { vec3 v = normalize(vWall - cameraPosition); vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6); hung = porches(at, run, g, cell, n, foot, last, vec2(dot(v.xz, t), v.y) / max(abs(dot(v, fn)), .18), clamp(vec2(dot(uSunAt.xz, t), uSunAt.y) / max(dot(uSunAt, fn), .1), -4., 4.), max(wide * .6, .002), wall, hungShade, hungTurn); }
    if (close < 1.) {
      // How much of the pixel is glass, frame, panel, pier or stone, worked out exactly rather than sampled: so the rhythm of a front holds as far away as there are pixels for it, and beyond that its tone.
      float w = clamp(fine * .6, .012, .25), far_ = smoothstep(.5, 1.1, aa.x), arch = arched(k, floor(g.y), last, foot, (p.y - p.x) * cell.x); vec2 e = aa * 1.15 + .004; p = mix(p, vec4(sB.xy, p.zw), far_); if (arch > 0.) p.w -= bow((f.x - (p.x + p.y) * .5) / (p.y - p.x) * 2., arch) / cell.y * (1. - .4 * far_);
      float X = share(g.x, p.x, p.y, e.x), Y = share(g.y, p.z, p.w, e.y), floors = step(0., g.y) * step(floor(g.y) + .5, last) * step(below, high * .999), pane = X * Y * body, soft = max(w, .02);
      if (k == 5 && hash(vec3(floor(g), face)) < (vFront > 1.5 ? .06 : .32) || bare) { pane = 0.; X = 0.; }                       // not every bay of a house has a window
      float up = sD.x < .5 ? 0. : sD.x < 1.5 ? .20 : sD.x < 2.5 ? .28 : sD.x < 4.5 ? .24 : sD.x < 6.5 ? .10 : sD.x < 7.5 ? .38 : sD.x < 8.5 ? .18 : .42, round_ = sD.x > 4.5 && sD.x < 6.5 || sD.x > 7.5 && sD.x < 8.5 ? up : 0.;
      float wider = share(g.x, p.x - (round_ + .06) / cell.x, p.y + (round_ + .06) / cell.x, e.x), frame = wider * (share(g.y, p.w, min(p.w + up / cell.y, 1.4), e.y) + share(g.y, p.z - (round_ + .12) / cell.y, p.z, e.y) * step(.01, sD.y)) + round_ / max(up, .01) * (wider - X) * Y; frame = clamp(frame, 0., 1.) * body * step(.001, X + far_);
      if (k == 5) wall *= 1. - .10 * step(.8, fract(vWall.y / .28)) * (1. - smoothstep(.05, .2, wide.y));     // siding
      vec3 shut = wall; if (k == 5 && sD.x > 5.5 && !bare) { float b = (share(g.x, p.x - .46 / cell.x, p.x - .10 / cell.x, e.x) + share(g.x, p.y + .10 / cell.x, p.y + .46 / cell.x, e.x)) * Y * body * step(.001, X + far_); shut = mix(wall, own2 < .3 ? vec3(.03, .035, .04) : own2 < .6 ? vec3(.03, .09, .06) : own2 < .8 ? vec3(.04, .07, .15) : vec3(.20, .03, .03), b); }
      float dim_ = .60 + .28 * fract(vHouse * 7.7); vec3 even = k == 3 ? mix(vPaint * .34, vPaint * .80, .40 + .3 * area) * (1. + sG.y) : mix(wall, vec3(.05, .06, .075), dim_);
      if (sharp > 0. && !bare) {   // what depth does: the sides of the opening show, and the pane moves behind them
        vec3 v = normalize(vWall - cameraPosition); vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6); float into = max(abs(dot(v, fn)), .22); vec2 slip = vec2(dot(v.xz, t), v.y) / into, h = f + slip * sA.z / cell; bool ribbon = p.y - p.x > .985;
        float seen = (ribbon ? 1. : inside(p.x, p.y, h.x, w)) * inside(p.z, p.w, h.y, w); vec3 side = wall * (h.y < p.z ? .95 : h.y > p.w ? .34 : .55);
        if (k == 0 && sF.z < 1. && hash(vec3(floor(g), face + 5.)) < .10) pan = mix(pan, vec3(.34, .34, .33), inside(p.z, p.z + .13, h.y, w) * inside(p.x + .05, p.y - .05, h.x, w));     // air conditioner
        if (k != 3) {
          vec2 size = vec2(p.y - p.x, p.w - p.z) * cell, u = (h - p.xz) * cell; float part = drawn(floor(g), face), bar = 1. - smoothstep(.26, .40, wide.y); veil = clamp((u.y / size.y - 1. + part) * cell.y * .5 / wide.y + .5, 0., 1.) * step(.01, part) * (k == 6 ? 0. : 1.) * mix(1., .35, smoothstep(.45, .72, (p.y - p.x) * (p.w - p.z))); pan = mix(pan, blindPaint(floor(g), face) * .52, veil);
          if (bar > 0.) { vec2 parts; float units, split; bool two; sashes(size, units, split, two, parts); float post = split > 0. ? line(abs(u.x - size.x * .5) - size.x * (.5 - split), .045, wide.x * .6) : units > 1.5 ? line((fract(u.x / size.x * units + .5) - .5) * size.x / units, .045, wide.x * .6) : 0., meet = two ? line(u.y - size.y * .5, .04, wide.y * .6) : 0., rim_ = 1. - smoothstep(.05, .05 + wide.y, min(min(u.x, size.x - u.x) + (ribbon ? 9. : 0.), min(u.y, size.y - u.y)));
          vec2 bars = parts * vec2(split > 0. ? 1. : units, two ? 2. : 1.); float fill = clamp(dot(bars - 1., vec2(.028) / size), 0., .35) * (sA.w > 4.5 && sA.w < 5.5 ? 1.5 : 1.); pan = mix(pan, framed, bar * max(max(post * min(1., .10 / wide.x), max(meet, rim_) * min(1., .10 / wide.y)) * .85, fill)); }
          pan = mix(pan, framed, .11 * (1. - bar));   // further away frames only make a window a little paler
        }
        pan *= mix(.55, 1., smoothstep(0., .13, p.w - h.y)); { float sunIn = dot(uSunAt, fn); if (uDay > .3 && sunIn > .06 && k != 3) { float sunUp = smoothstep(.35, .8, uDay) * smoothstep(.02, .12, uSunAt.y), along = clamp(dot(uSunAt.xz, t) / max(sunIn, .25), -4., 4.) * sA.z / cell.x; pan *= mix(1., mix(.55, 1., smoothstep(-.06, .10, (p.w - h.y) * cell.y - sA.z * min(uSunAt.y / max(sunIn, .25), 4.)) * (ribbon ? 1. : inside(p.x, p.y, h.x + along, w))), sunUp); } }   // the head of the opening and its side towards the sun keep the sun off the pane, more of it the higher or the more from the side the sun stands (job 252)
        pan = mix(side, pan, seen);
      }
      pan = mix(even, pan, sharp); bool streetish = vFront > .9 || k == 6;
      // The wall between the windows: panels, courses of stone, corner stones, piers.
      float band = 0., shaded = 0.; if (streetish && sD.w > .5 && tall > 6.) {
        float far1 = wide.y * .5; vec2 y = vec2(storeys.x > 0. ? foot + storeys.x * cell.y : shop > 0. ? foot + .12 : foot + cell.y * (k == 1 && foot > 0. ? .02 : 1.02), foot + (last - max(storeys.y, 1.)) * cell.y); if (half_ > 30. && own3 > .45) y.x += clamp(floor((at.y - y.x) / cell.y / 5. + .5), 0., 9.) * 5. * cell.y;   // on tall ones the lower course comes back every five floors
        vec2 on = vec2(has(sD.w, 1.) ? 1. : 0., has(sD.w, 2.) && last > 3.5 ? 1. : 0.), d = y - at.y, b = clamp((.20 + far1 - abs(d)) / max(wide.y, .02), 0., 1.) * min(1., .40 / wide.y) * on, u = clamp((.55 + far1 - abs(d - .75)) / max(wide.y, .02), 0., 1.) * min(1., 1.1 / wide.y) * on; band = max(b.x, b.y); shaded = max(u.x, u.y);
        if (sD.w > 3.5) band = max(band, floors * (sD.w > 7.5 ? share(g.y + .11 / cell.y, 0., .22 / cell.y, e.y) : share(g.y, p.z - .13 / cell.y, p.z + .02, e.y)));
      }
      vec3 stone = sD.w > 7.5 ? mix(wall, vec3(.46, .45, .42), .8) : trim, mid = mix(shut, sD.x > 3.5 && sD.x < 4.5 ? wall * .84 : trim, frame * (k == 3 ? 0. : 1.)); if (sE.y != 1.) mid = mix(mid, (k == 3 ? vPaint * .50 : wall) * sE.y, X * (1. - Y) * (k == 3 ? 1. : floors)); mid = mix(mid, stone, band);
      if (streetish && run.y > 5. && own2 < sD.z && tall > 6. && at.y > foot) mid = mix(mid, trim, .8 * (1. - smoothstep(.5 - wide.x * .5, .5 + wide.x * .5, min(run.x, run.y - run.x))) * min(1., .52 / wide.x));
      float soot = sooted * (vFront < .9 ? .6 : .4); mid *= (1. + soot) * (1. - .30 * shaded) * (1. - .22 * max(1. - below * .1, 0.) * step(0., -soot));   // rain and soot, more so where nobody cleans
      c = mix(mid, pan, pane * (bare ? .3 : 1.)); shine = (k == 3 ? .85 : .15 + .9 * fract(who * 7.3)) * pane * mix(k == 3 ? 1. : .45, 1. - iron, sharp);
      veil = pane * (k == 3 ? .85 * aloft() : bare ? .2 : .70 - .50 * max(veil, .6 * who * who * who)) * uReal;   // the sun lights paint, but goes through a pane; on towers of glass only from the air, from the street they would look too dark
      // From 40 m on nothing stands out of the wall as a shape, so what would throw a shadow there darkens the paint instead (job 252; the depths are those of house-depth.js). Two parts: the soft dark that lies under a cornice (street fronts) and under a sill (back walls too) whatever the weather, because less of the sky reaches there; and on walls the sun shines on, its shadow, as long as the sun's height says.
      if (sharp > 0. && k != 3 && k != 8 && tall > 5.) { float soft = max(wide.y, .03), tucked = 0., thrown = 0., sunIn = dot(uSunAt, fn), steep = min(uSunAt.y / max(sunIn, .25), 4.); bool sunny = uDay > .3 && sunIn > .06; float sunUp = smoothstep(.35, .8, uDay) * smoothstep(.02, .12, uSunAt.y) * smoothstep(.06, .16, sunIn);   // the sun's shadows go as the sun goes, softly
        bool crowned = streetish && sE.w > .5 && sE.w < 4.5 && (sE.w < 2.5 || sE.w > 3.5) && tall > 6.; bool silled = sD.y > .01 && holes && at.y > foot && floor(g.y) < last && p.y - p.x < .985;
        if (crowned) { float reach = sE.w > 1.5 && sE.w < 2.5 ? .62 : sE.w > 3.5 ? .24 : .48, on = clamp((below - .30) / soft + .5, 0., 1.); tucked = .26 * on * exp(-max(below - .36, 0.) / (1.5 * reach)); if (sunny) thrown = clamp((.36 + reach * steep - below) / soft + .5, 0., 1.) * on; }
        if (silled) { float d = (p.z - f.y) * cell.y - .13, on = clamp(d / soft + .5, 0., 1.) * share(g.x, p.x - .07 / cell.x, p.y + .07 / cell.x, e.x), len = (sD.y + .02) * steep; tucked = max(tucked, .20 * on * exp(-max(d, 0.) / .22) * min(1., .30 / soft)); if (sunny) thrown = max(thrown, on * clamp((len - d) / soft + .5, 0., 1.) * min(1., len / soft)); }
        float wallOnly = sharp * (1. - pane); thrown *= sunUp; c *= 1. - (tucked + .22 * thrown) * wallOnly; veil = max(veil, .85 * thrown * wallOnly * uReal); }
      if (sE.z > 0. && n > .5 && streetish && k != 3 && at.y > foot + storeys.x * cell.y && below > .9) {   // piers catch the light, and shade what lies beside them
        float each = threes() ? 3. : 1., lane = (sB.x + (each > 2. ? sC.y : 0.) - .02) / each, P = share(g.x / each + lane, 0., 2. * lane, e.x / each) * (sC.x > 6.5 ? inside(.5, n - .5, g.x, .01) : 1.); c = mix(c * (1. - .20 * min(1., sE.z * 5.)), wall * 1.05, P); shine *= 1. - P;
      }
      if (sF.z > 1.5 && vFront > .4 && n > .5) {   // balconies
        float l = 1. - smoothstep(.5, 1.2, aa.y), few = fract(vSeed * 83.1) < .4 ? .33 : .45;
        c = mix(mix(c, mix(c * .8, vec3(.42), .25), few * floors), mix(c * (1. - .5 * hungShade), hung.rgb * (hungTurn.x != 0. ? .7 : 1.), hung.a), l); shine *= 1. - hung.a * l;
      }
      if (base > 0.) { float bay = (run.y > 0. ? run.x : at.x) / unit - nr, glassy = inside(.06, .94, bay, .02) * inside(.5, foot - 1.3, vWall.y, .1), sign = inside(foot - 1.2, foot - .2, vWall.y, .08), s = 1. - smoothstep(.12, .5, wide.x / unit); c = mix(c, mix(mix(wall * .7, vec3(.05, .055, .06), glassy), tone, sign), s); shine = mix(shine, glassy * .4, s); lamp = glassy * .42 * s * step(.30, hash(vec3(nr, face, 13.))); lampOn = 1.; }
      else if (uDay < 1.) { vec2 id = k == 3 ? key : floor(g); float a = hash(vec3(id, face + 11.)), b = hash(vec3(id, face + 23.)); light(vec3(.62), pane * (k == 3 ? max(step(.84, hash(vec3(id + .5, face))), step(.93, area)) : step(.70, hash(vec3(id + .5, face)))) * (.30 + .75 * fract(b * 5.)), fract(a * 7. + b), k == 3); lampOn = sharp; }   // no two lamps alike, in the same colours as from close by, see window()
      if (k != 3 && k != 5 && high > 5.) {   // the top of the wall, and the shade under it if it sticks out
        float deep = vFront < .9 ? .24 : sE.w < .5 ? .24 : sE.w < 1.5 ? 1.0 : sE.w < 2.5 ? 1.25 : sE.w < 3.5 ? .5 : sE.w < 4.5 ? .62 : .16, out_ = vFront > .9 && (sE.w > .5 && sE.w < 2.5 || sE.w > 3.5 && sE.w < 4.5) ? 1. : 0.; vec3 paint = k == 0 && sE.w < 1.5 && own2 > .5 ? (own3 < .4 ? vec3(.17, .20, .16) : own3 < .7 ? vec3(.30, .26, .19) : vec3(.13, .08, .06)) : sE.w > 4.5 ? framed : trim;
        c = mix(c, paint, .85 * clamp((deep - below) / max(wide.y, .02) + .5, 0., 1.) * min(1., .3 + deep / max(wide.y, .02))); c *= 1. - .42 * out_ * inside(deep, deep + .55, below, .05 + wide.y * .5);
      }
    }
    #ifdef CLOSE
    if (close > 0.) {
      float shine0 = shine, lamp0 = lamp, veil0 = veil; near = close; shine = 0.; vec3 d = closeUp(k, at, wide, run, g, cell, p, n, start, holes, last, face, fn, high, foot, wall, trim, tone, unit); lampOn = mix(lampOn, 1., close); lamp = mix(lamp0, lamp, close); shine = mix(shine0, shine, close); veil = mix(veil0, veil, close); bend *= close;
      c = mix(c, d, close);
    }
    #endif
    c = mix(c * (1. - .3 * ironShade), vec3(.035, .036, .04), iron); shine *= 1. - iron; lamp *= 1. - .8 * iron; return c * dim;
  }
  /** Lit windows after dark. Where facade() drew them one by one it has already said which are lit. */
  void lights(vec2 at, vec2 wide, float face) {
    vec2 g = at / vec2(3.4, 3.7), f = fract(g), aa = wide / vec2(3.4, 3.7); float sharp = 1. - smoothstep(.35, .9, max(aa.x, aa.y)), pane = step(.22, f.x) * step(f.x, .78) * step(.28, f.y) * step(f.y, .8) * step(3., vWall.y);
    float on = step(.70 + .21 * uLate, hash(vec3(floor(g) + .5, face)));
    // Far off, single windows blur together, so light patches of them instead, always a little larger than a pixel, some brighter than others.
    float slim = mix(1., .55, uReal), l = max(log2(max(aa.x * slim, aa.y) * 1.6), 0.), l0 = floor(l), k = l - l0; vec2 G = g * vec2(slim, 1.), G0 = floor(G / exp2(l0)), G1 = floor(G / exp2(l0 + 1.)); float h0 = hash(vec3(G0 + 7.5, face + l0)), h1 = hash(vec3(G1 + 7.5, face + l0 + 1.)), busy = (.5 + .9 * hash(vec3(floor(g / vec2(9., 5.)), face + 3.))) * mix(1., .30 + 1.35 * fract(vSeed * 29.) * fract(vSeed * 29.), uReal);
    float patchOn = mix(smoothstep(.62 + .22 * uLate, .98 + .08 * uLate, h0), smoothstep(.62 + .22 * uLate, .98 + .08 * uLate, h1), k) * busy * mix(.85, .50 + 1.5 * fract(h0 * 97.), uReal) / (1. + .22 * l) * step(3., vWall.y); if (sharp < .5) lampTone = mix(mix(vec3(1., .66, .34), vec3(1., .88, .70), step(.55, fract(h0 * 41.))), mix(vec3(1., .56, .22), vec3(1., .84, .60), .75 * step(.6, fract(vSeed * 17.)) + .25 * fract(h0 * 41.)), uReal);   // homes warm, offices whiter, some houses busier than others: from afar that tells them apart
    float own = lampOn * uReal;
    glow = mix(mix(.012 + patchOn, on * pane, sharp * (1. - own)), lamp, own) * min((1. + .5 * uReal) * (1. - uDay), 1.);
  }`;
