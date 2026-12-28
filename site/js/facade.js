// How walls look close up, by kind of building. The kinds are those of tools/photo/looks.py.
//
// Nothing here is a photo of the real wall. In the city its colour was read from slanted aerial photos where they show it (tools/walls), and shops are only drawn on buildings that have some; windows, doors, ornament and what is in the shop windows are drawn to fit the kind.
//
// Three ways to draw a wall, by how much of it a pixel covers: over about a metre an even colour; from there on, windows as simple panes; under about 15 cm closeUp(), with materials, sashes, rooms, doors, shops and shadows.
import * as THREE from 'three';

const SIDE = 512, LAYERS = 8;
/** What the shader needs besides the wall itself: the materials in data/walls.webp (tools/walls/surfaces.py), and where the sun is. `sky` is an object whose `sun` is a direction. */
export function surfaces(base, sky) {
  const flat = new Uint8Array(LAYERS * 4).map((_, i) => i % 4 === 3 ? 200 : 128), make = (data, side) => { const t = new THREE.DataArrayTexture(data, side, side, LAYERS); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t; };
  const uSurface = { value: make(flat, 1) }, up = new THREE.Vector3(0, 1, 0); read(base + 'walls.webp').then(v => { uSurface.value.dispose(); uSurface.value = make(v, SIDE); }).catch(() => {});   // until then, and without it, walls are smooth
  return { uSurface, uSunAt: { get value() { return sky.sun || up; } } };
}
/** Each material's grain in red, the slope of its relief in green and blue, its height in alpha. */
async function read(url) {
  const r = await fetch(url); if (!r.ok) throw new Error('HTTP ' + r.status); const image = await createImageBitmap(await r.blob()), c = document.createElement('canvas'); c.width = SIDE * 2; c.height = SIDE; const g = c.getContext('2d', { willReadFrequently: true }), out = new Uint8Array(SIDE * SIDE * 4 * LAYERS), last = SIDE - 1;
  for (let l = 0; l < LAYERS; l++) {
    g.drawImage(image, 0, -l * SIDE); const p = g.getImageData(0, 0, SIDE * 2, SIDE).data, high = (x, y) => p[((y & last) * SIDE * 2 + SIDE + (x & last)) * 4]; let at = l * SIDE * SIDE * 4;
    for (let y = 0; y < SIDE; y++) for (let x = 0; x < SIDE; x++) { out[at++] = p[(y * SIDE * 2 + x) * 4]; out[at++] = 128 - (high(x + 1, y) - high(x - 1, y)) * .5; out[at++] = 128 - (high(x, y + 1) - high(x, y - 1)) * .5; out[at++] = high(x, y); }
    await new Promise(ok => setTimeout(ok));   // a little at a time, so that the map keeps moving
  }
  image.close(); return out;
}

/** Shader code. Needs vPaint, vKind, vSeed, vFront (0 not on a street, 1 high up over one, 2 on a street, 4 with shops, .5 a side wall between neighbours), vWall, vTop, vWay (1 where a wall starts to 7 where it ends, 0 if unknown), uDay, uHaze, hash(), glow and shine. */
export const FACADE = `
  uniform highp sampler2DArray uSurface; uniform vec3 uSunAt; uniform float uIron;   // uIron: how near fire escapes are real ones, hung by fronts.js
  // What closeUp() leaves for the lights: a tilt of the surface, how much of the sun is kept off, the colour of lamps, unevenness of glass, and how near it is (0 to 1).
  vec3 bend = vec3(0.), lampTone = vec3(1., .74, .40), warp = vec3(0.), facing = vec3(0., 0., 1.); float veil = 0., near = 0., lamp = 0., lampOn = 0.; vec2 tilt = vec2(0.); vec4 slope = vec4(0.);
  //                         bay, floor (m)    window: left, right          bottom, top              0 brick 1 row house 2 stone 3 glass 4 post-war slab 5 house 6 works 7 ray iron 8 panels (9: no windows)
  const vec2 GRID[9] = vec2[9](vec2(2.7, 3.1), vec2(2.05, 3.4), vec2(2.3, 3.7), vec2(1.6, 3.9), vec2(3.7, 2.85), vec2(3.3, 2.9), vec2(4.6, 4.4), vec2(1.75, 4.1), vec2(2.9, 3.2));
  const vec4 PANE[9] = vec4[9](vec4(.29, .71, .28, .80), vec4(.27, .73, .22, .82), vec4(.30, .70, .22, .82), vec4(.05, .95, .24, .97), vec4(.16, .84, .36, .84), vec4(.33, .66, .34, .78), vec4(.16, .84, .42, .84), vec4(.17, .83, .16, .86), vec4(.10, .90, .16, .90));
  const float DEEP[9] = float[9](.24, .24, .30, .05, .14, .10, .20, .34, .09);   // how far windows lie back in the wall, m
  const vec2 SIZE[8] = vec2[8](vec2(1.68, 1.608), vec2(2.6), vec2(2.2), vec2(3.6), vec2(2.4), vec2(2.), vec2(1.1), vec2(7., 9.));   // metres to one square of the materials: 0 brick 1 limestone 2 brownstone 3 concrete 4 stucco 5 painted metal 6 granite 7 grime
  float inside(float a, float b, float x, float w) { return smoothstep(a - w, a + w, x) - smoothstep(b - w, b + w, x); }
  float line(float x, float half_, float w) { return 1. - smoothstep(half_ - w, half_ + w, abs(x)); }
  /** Finds where along its wall a place is: metres from one end, and the wall's length, or 0 if unknown. Corners are on whole tenths of a metre, which gives the wall's exact direction back: without that, bricks close by would tremble. */
  vec2 measure(inout vec3 fn, vec3 dx, vec3 dy) {
    vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6), d = vec2(dFdx(vWay), dFdy(vWay)) / 6., a = vec2(dot(dx.xz, t), dot(dy.xz, t)), run = vec2(0.); float k = dot(a, d), share = (vWay - 1.) / 6.;
    if (vWay > .9 && abs(k) > 1e-12 && abs(fn.y) < .02) { float l = dot(a, a) / abs(k); vec2 v = floor(t * l * 10. + .5) / 10.; l = length(v); if (l > .3 && l < 400.) { t = v / l; fn = vec3(t.y, 0., -t.x); run = vec2((k < 0. ? 1. - share : share) * l, l); } }
    slope = vec4(dot(dx.xz, t), dx.y, dot(dy.xz, t), dy.y); facing = fn; return run;
  }
  vec4 surface(vec2 q, int m) { return textureGrad(uSurface, vec3(q / SIZE[m], float(m)), slope.xy / SIZE[m], slope.zw / SIZE[m]); }
  /** What glass and water reflect in a direction. */
  vec3 mirrored(vec3 r) {
    vec3 up = mix(uHaze, uSkyTop, 1. - exp(-max(r.y, 0.) * 2.4)), low = vec3(.10, .10, .097), c = mix(low, up, smoothstep(-.12, .06, r.y));
    if (near > 0.) {   // the houses across the street, 20 m away
      vec2 t = vec2(-facing.z, facing.x); float out_ = max(abs(dot(r, facing)), .1), x = dot(vBy.xz, t) + vSeed * 60. + dot(r.xz, t) / out_ * 20., y = vWall.y + r.y / out_ * 20., home = floor(x / 9.), a = hash(vec3(home, 3., 5.)), b = hash(vec3(home, 7., 2.));
      vec3 wall = mix(vec3(.24, .15, .11), vec3(.42, .38, .31), step(.45, b) * (.5 + .5 * a)) * (.42 + .58 * max(-dot(uSunAt, facing), 0.) + .02 * clamp(y, 0., 20.)); vec2 g = fract(vec2(x / 2.6, y / 3.4)); wall *= 1. - .62 * inside(.3, .7, g.x, .06) * inside(.25, .8, g.y, .05) * step(.8, y);
      c = mix(c, mix(mix(vec3(.11, .11, .11), wall, smoothstep(-.4, .1, y)), c, smoothstep(-.3, .3, y - 11. - 22. * a * a)), near * smoothstep(.03, .2, out_));
    }
    return mix(vec3(.01, .014, .024), c, uDay);
  }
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
    vec2 size = (hi - lo) * .5, mid = (lo + hi) * .5, s = slip * far, gap = size + abs(s) * .5 - abs(at - mid - s * .5), late = (abs(at - s - mid) - size) / max(abs(slip), 1e-4); float back = max(max(late.x, late.y), 0.);
    vec2 side = sign(at - s - mid); turn = back <= 0. ? vec2(0.) : late.x > late.y ? vec2(side.x * 5., 0.) : vec2(0., side.y * 5.); spot = at - slip * (far - back); return back > far ? 0. : smoothstep(-w.x, w.x, gap.x) * smoothstep(-w.y, w.y, gap.y);
  }
  /** The shadow such a thing throws on the wall. */
  float shade(vec2 at, vec2 ray, vec2 lo, vec2 hi, float far, vec2 w) { vec2 s = -ray * far, gap = (hi - lo) * .5 + abs(s) * .5 - abs(at - (lo + hi) * .5 - s * .5); w += .008; return smoothstep(-w.x, w.x, gap.x) * smoothstep(-w.y, w.y, gap.y); }

  /** The wall's own surface: grain, joints and relief of its material. "cut" is how deep the joints between blocks of stone are. */
  vec3 skin(vec3 wall, int m, vec2 at, vec2 wide, float face, float cut) {
    vec2 w = max(wide * .6, .002); float px = max(wide.x * .5, wide.y); vec4 s = surface(at, m); vec3 c = wall; vec2 rough = (s.gb - .5) * 2.;
    if (m == 0) {
      float row = floor(at.y / .067), id = floor(at.x / .21 - .5 * mod(row, 2.)), a = hash(vec3(id, row, face)), fine = 1. - smoothstep(.018, .045, px), age = fract(vSeed * 5.7); vec3 joint = age > .8 ? wall * .55 : mix(wall, vec3(.44, .41, .36), .6), brick = max((wall - .17 * joint) / .83, wall * .6);
      brick *= 1. + fine * ((a - .5) * .34 - .34 * step(.93, a)) + (s.r - .5) * .9; brick = mix(brick, brick * vec3(1.06, .97, .90), (fract(a * 17.) - .5) * fine);
      c = mix(brick, joint * (.75 + .5 * s.r), smoothstep(.62, .22, s.a)); tilt += rough * .75;
    } else {
      c *= 1. + (s.r - .5) * (m == 5 ? .5 : m == 1 ? .55 : .8); tilt += rough * (m == 5 ? .35 : .9);
      if (cut > 0.) {   // blocks in courses, their joints a little open
        vec2 size = m == 2 ? vec2(1.05, .52) : vec2(1.22, .61); float row = floor(at.y / size.y), x = at.x / size.x + .5 * mod(row, 2.), id = floor(x); vec2 d = (.5 - abs(vec2(fract(x), fract(at.y / size.y)) - .5)) * size; float a = hash(vec3(id, row, face + 2.)), fade = 1. - smoothstep(.15, .5, wide.y);
        c *= 1. + (a - .5) * .13 * fade; vec2 j = 1. - smoothstep(cut * .5 - w, cut * .5 + w, d); j *= min(vec2(1.), cut / max(wide, .001)); c *= 1. - .5 * max(j.x, j.y);
        vec2 lip = (1. - smoothstep(vec2(cut * .5), cut * 1.5 + w, d)) * step(.015, cut); tilt += (vec2(fract(x), fract(at.y / size.y)) - .5) * 4. * lip * (1. - j);
      }
    }
    return c;
  }
  /** What is behind a pane: a room, worked out from the direction one looks in. q is a place on glass that goes from 0 to box. Its brightness by lamplight is in w. */
  vec4 room(vec2 q, vec2 box, vec2 slip, vec3 id, float deep, float low) {
    vec2 lo = vec2(-.6, -low), hi = box + vec2(.6, .35), d2 = mix(q - lo, hi - q, step(0., slip)) / max(abs(slip), 1e-3); float d = min(min(d2.x, d2.y), deep), a = hash(id), b = hash(id + 3.7); vec2 h = q + slip * d, mid = (lo + hi) * .5;
    vec3 paint = a < .5 ? vec3(.66, .60, .49) : a < .8 ? vec3(.62, .62, .60) : vec3(.40, .47, .50), c; float glare = 0.;
    if (d >= deep) { float x = h.x - mid.x - (b - .5) * 1.2; c = paint * (1. - .55 * line(x, .42, .03) * step(h.y, 1.3)) ; c = mix(c, vec3(b, .4, .5 - .4 * b) * .5, line(x + (b < .5 ? 1.2 : -1.2), .35, .02) * inside(.5, 1.1, h.y, .02)); }   // a door and a picture
    else if (d2.x < d2.y) c = paint * .78; else if (slip.y > 0.) { c = vec3(.74); glare = exp(-6. * dot(vec2(h.x - mid.x, d - deep * .45), vec2(h.x - mid.x, d - deep * .45))); } else c = vec3(.30, .21, .14);
    return vec4(c, .55 / (1. + .16 * d) + 1.4 * glare);
  }
  /** Sets how a lit window shines: its lamp, seen on "c". Bulbs are warm, strip lights and screens are not. */
  void light(vec3 c, float strength, float a, bool work) { lampTone = (a < .5 ? vec3(1., .69, .36) : a < .8 ? vec3(1., .80, .54) : a < .95 ? vec3(1., .92, .78) : vec3(.62, .78, 1.)); if (work) lampTone = mix(lampTone, vec3(1., .93, .78), .6); lampTone *= .16 + 1.25 * c; lamp = strength; }

  /** A window: frame, sashes, blinds or curtains, and the room behind. u is a place on it, from 0 to size; "top" is its height right here, less under an arch. */
  vec3 window(int k, vec2 u, vec2 size, float top, vec2 w, vec2 slip, vec2 id, float face) {
    float own = fract(vSeed * 13.7), a = hash(vec3(id, face + 11.)), b = hash(vec3(id, face + 23.)), on = step(.70, hash(vec3(id + .5, face)));
    //                        panes across and up                 half a bar, frame (m)
    vec4 S = k == 0 ? vec4(own > .62 ? 2. : 1., 2., own > .62 ? .07 : .025, .055) : k == 1 ? vec4(1., 2., .025, .06) : k == 2 ? vec4(own > .6 ? 2. : 1., own > .3 ? 2. : 3., .022, .06) : k == 4 ? vec4(own < .5 ? 3. : 2., 1., .03, .05) : k == 5 ? vec4(1., 2., .022, .06) : k == 6 ? vec4(max(2., floor(size.x / .52 + .5)), max(2., floor(size.y / .42 + .5)), .017, .045) : k == 7 ? vec4(size.x > 1.5 ? 2. : 1., 2., .035, .08) : vec4(2., 1., .025, .045);
    vec3 paint = k == 6 ? vec3(.10, .13, .12) : k == 5 ? vec3(.80) : own < .34 ? vec3(.055, .05, .045) : own < .72 ? vec3(.66, .65, .61) : own < .86 ? vec3(.22, .19, .15) : vec3(.08, .13, .11); if (k == 8 || k == 4 && own < .7) paint = vec3(.40, .41, .42);
    vec2 cut = size / S.xy, e = abs(fract(u / cut + .5) - .5) * cut; float edge = 1. - inside(S.w, size.x - S.w, u.x, w.x) * inside(S.w, top - S.w, u.y, w.y), bars = max(1. - smoothstep(S.z - w.x, S.z + w.x, e.x), 1. - smoothstep(S.z - w.y, S.z + w.y, e.y)); bars *= min(1., S.z * 2.5 / max(w.x, w.y)); float frame = max(edge, bars);
    vec2 pane = floor(u / cut); vec3 c; float level;
    // Behind the glass: a blind drawn part of the way, curtains, or neither.
    float blind = b < .38 ? 0. : b < .92 ? .12 + .55 * fract(b * 9.) : 1., drawn = k == 6 ? 0. : smoothstep(-w.y, w.y, u.y - size.y * (1. - blind)), curtain = k == 6 || a > .42 ? 0. : 1. - inside(size.x * (.10 + .3 * fract(a * 31.)), size.x * (.90 - .3 * fract(a * 47.)), u.x + .03 * sin(u.y * 3.), w.x + .01);
    if (w.x < .05) { vec4 r = room(u, size, slip, vec3(id, face), k == 6 ? 7. : 4., .8); c = r.rgb; level = r.w; } else { c = vec3(.45, .40, .33); level = .5; }
    c = mix(c, vec3(.66, .62, .54) * (.86 + .14 * sin(u.x * 42.) * (1. - smoothstep(.01, .04, w.x))), curtain); c = mix(c, vec3(.74, .71, .63) * (1. - .10 * step(.5, fract(u.y / .05)) * (1. - smoothstep(.006, .02, w.y))), drawn); level = mix(mix(level, .42, curtain), .48, drawn);
    light(c, on * level * 1.5 * (1. - frame), fract(a * 7. + b), k == 2 && vTop > 0. && vWall.y > 25. || k == 8);
    float seen = mix(.04 + .07 * a, .30 + .14 * fract(a * 5.), max(curtain * .85, drawn)); seen *= 1. - .35 * smoothstep(.35, 0., size.y - u.y); c *= seen; if (S.y > 1.5 && S.y < 2.5) c *= 1. - .4 * inside(cut.y - .13, cut.y, u.y, w.y);   // the upper sash shades the lower one
    warp = (vec3(hash(vec3(id + pane * .37, face + 1.)), hash(vec3(id + pane * .53, face + 2.)), hash(vec3(id - pane * .71, face + 4.))) - .5) * (k == 6 ? .022 : .035); shine = .54 * (1. - frame); return mix(c, paint, frame);
  }
  /** Rolling shutters. */
  vec3 shutter(vec2 u, vec2 w, float a) { float f = u.y / .085, fine = 1. - smoothstep(.007, .022, w.y); tilt.y += cos(f * 6.2832) * .8 * fine; vec4 s = surface(u, 7); return mix(vec3(.36, .37, .37), vec3(.24, .27, .30), step(.6, a)) * (.8 + .5 * s.r) * (1. - .3 * fine * step(.85, fract(f))); }
  const vec3 CLOTH[8] = vec3[8](vec3(.03, .10, .06), vec3(.20, .02, .03), vec3(.02, .035, .10), vec3(.025, .025, .028), vec3(.36, .03, .02), vec3(.03, .12, .09), vec3(.16, .07, .03), vec3(.30, .28, .24));

  const vec3 GOODS[8] = vec3[8](vec3(.62, .55, .42), vec3(.05, .07, .14), vec3(.42, .08, .05), vec3(.52, .33, .08), vec3(.09, .18, .10), vec3(.74, .72, .66), vec3(.07, .065, .06), vec3(.36, .20, .11));

  /** A shop. q: metres from its left edge and up, wide_: its width, top: where the opening ends and the sign begins. */
  vec3 shopFront(vec3 c, vec3 tone, vec2 q, float wide_, float id, vec2 w, vec2 slip, vec2 ray, float top, float face) {
    float a = hash(vec3(id, face, 11.)), b = hash(vec3(id, face, 12.)), d = hash(vec3(id, face, 13.)), e = hash(vec3(id, face, 14.)), L = .24, R = wide_ - .24; vec2 turn, spot;
    vec3 metal = e < .42 ? vec3(.035, .035, .038) : e < .72 ? vec3(.42, .43, .44) : e < .86 ? vec3(.05, .09, .07) : vec3(.17, .08, .04);
    float band = inside(top, top + 1.14, q.y, w.y) * inside(.06, wide_ - .06, q.x, w.x); c = mix(c, tone * (1. - .25 * inside(top + .10, top + 1.02, q.y, w.y) * inside(.2, wide_ - .2, q.x, w.x)), band); tilt = mix(tilt, vec2(0.), band); float ledge = jut(q, slip, vec2(.02, top + 1.1), vec2(wide_ - .02, top + 1.22), .14, w, turn, spot); c = mix(c, tone * .8 + .06, ledge); tilt = mix(tilt, turn, ledge);
    veil = max(veil, shade(q, ray, vec2(.02, top + 1.1), vec2(wide_ - .02, top + 1.22), .14, w)); lamp = 0.;
    float open = inside(L, R, q.x, w.x) * (1. - smoothstep(top - w.y, top + w.y, q.y));
    if (open > 0.) {
      vec3 s; float gloss = 0., bright = 0.; vec2 h = q + slip * .15, bow = vec2(0.); bool shut = d < (uDay < .5 ? .30 : .07); float deep = .15; s = metal;
      if (shut) { bow = tilt; tilt = vec2(0.); s = shutter(h, w, b); vec2 z = tilt; tilt = bow; bow = z; s = mix(s, metal, 1. - inside(L + .06, R - .06, h.x, w.x)); }
      else {
        float dw = 1.05, dx = a < .4 ? L + .12 : a < .75 ? R - dw - .12 : wide_ * .5 - dw * .5, way = inside(dx - .08, dx + dw + .08, h.x, w.x), panes = max(1., floor((R - L) / 1.7 + .5)), pw = (R - L) / panes, sill = .28 + .34 * b; vec4 r; vec2 p = h; bool door = way > .5;
        if (door) { p = q + slip * .95; deep = .95; }
        float gap = door ? line(p.x - dx - dw * .5, dw * .5, w.x) : 1.;
        if (p.y < 0.) s = vec3(.26, .25, .24);
        else {
          // Goods stand right behind the glass, shelves with more along the walls further in.
          r = room(vec2(p.x - L, p.y), vec2(R - L, top - .2), slip, vec3(id, face, 5.), 4.5, 0.); vec2 in_ = p + slip * .4; float col = .34 + .5 * fract(b * 7.), n = floor(in_.x / col), g = hash(vec3(n, id, face + 31.)), x = (in_.x / col - n - .5) * col, tall = .25 + 1.05 * g * (.4 + .6 * step(.3, b)), y = in_.y - sill - .05;
          vec3 hue = GOODS[int(hash(vec3(n, id, face + 37.)) * 7.99)] * (.8 + .4 * fract(g * 13.)) * (.55 + .6 * smoothstep(-.1, 1.4, y));
          float body = b < .45 ? line(x, col * .40, w.x) * inside(0., tall, y, w.y) : max(line(x, col * .30 * (1. - .35 * smoothstep(tall * .5, tall * .8, y)), w.x) * inside(0., tall * .8, y, w.y), 1. - smoothstep(.085 - w.x, .085 + w.x, length(vec2(x, y - tall * .92))));
          vec2 back = p + slip * 2.6, sh = vec2(back.x / .22, back.y / .46), si = floor(sh), sf = fract(sh); float has = hash(vec3(si, face + id)); vec3 goods = GOODS[int(fract(has * 23.) * 7.99)]; vec3 shelves = mix(r.rgb * .8, goods, inside(.06, .94, sf.x, w.x * 4.) * inside(.08, .40 + .45 * has, sf.y, w.y * 2.)) * (.55 + .45 * smoothstep(1., .55, sf.y)) ; shelves *= 1. - .5 * inside(0., .07, sf.y, w.y * 2.);
          vec3 in3 = back.y > .1 && back.y < 2.4 && b < .75 ? mix(shelves, r.rgb, smoothstep(.10, .3, max(w.x, w.y) * 4.)) : r.rgb; in3 = mix(in3, hue, body * (door ? 0. : 1.)); in3 = mix(in3, vec3(.45, .38, .30), door ? 0. : inside(sill - .1, sill + .05, in_.y, w.y)); bright = mix(max(r.w, .5), .95, body);
          float rim = door ? max(1. - inside(dx + .07, dx + dw - .07, p.x, w.x), max(line(p.y - 2.2, .05, w.y), max(line(p.y - .12, .14, w.y), line(p.y - 1.02, .025, w.y)))) : max(max(1. - inside(L + .05, R - .05, h.x, w.x), line(abs(fract((h.x - L) / pw + .5) - .5) * pw, .025, w.x)), max(line(h.y - sill, .035, w.y), max(line(h.y - top + .03, .06, w.y), top > 2.9 ? line(h.y - 2.6, .03, w.y) : 0.)));
          float poster = door || a > .55 ? 0. : inside(.25, .75, h.x - L - floor(a * 9.) * .3, w.x) * inside(sill + .5, sill + 1.2, h.y, w.y); in3 = mix(in3, mix(vec3(.75, .72, .62), hue * 1.2, step(.3, a)) , poster);
          float low = door ? 0. : 1. - smoothstep(sill - w.y, sill + w.y, h.y); s = in3 * vec3(1.12, .97, .76) * (.16 + .46 * bright); gloss = .34 * (1. - rim) * (1. - low) * (1. - .7 * poster); s = mix(s, metal, rim); s = mix(s, mix(metal, tone, step(.5, fract(e * 9.))) * (.75 + .25 * inside(.06, .94, fract((h.x - L) / pw), .02)), low);
          if (door && gap < .5) { s = mix(metal, r.rgb * .3, .6 * step(sill, p.y)); gloss = .35; }
          bright *= (1. - rim) * (1. - low); light(in3, bright * (d < .30 ? 0. : 1.15), fract(e * 5. + a) * .94, b > .7);
        }
      }
      // The sides of the opening, and the shadow of its upper edge.
      float seen = inside(L, R, h.x, w.x) * (1. - smoothstep(top - w.y, top + w.y, h.y)); if (seen < 1.) { s = mix(c * .75, s, seen); gloss *= seen; lamp *= seen; bow = mix(h.y > top ? vec2(0., -4.) : vec2(h.x < L ? 4. : -4., 0.), bow, seen); }
      vec2 sun = h + ray * deep; c = mix(c, s, open); tilt = mix(tilt, bow, open); shine = mix(shine, gloss, open); lamp *= open; veil = mix(veil, 1. - inside(L, R, sun.x, w.x + .01) * (1. - smoothstep(top - .01 - w.y, top + .01 + w.y, sun.y)), open);
    }
    float fold = hash(vec3(id, face, 17.));
    if (fold < .34 && top > 2.7) {   // an awning, a metre out
      const float OUT = 1.05; float hi = top + .06, lo = top - .52, fall = (hi - lo) / OUT, far = (q.y - hi) / (slip.y - fall); vec2 f = q - slip * OUT, u = q - slip * far; vec3 cloth = CLOTH[int(fold * 23.5)]; float side = inside(.1, wide_ - .1, f.x, w.x), flap = side * inside(lo - .22 - .03 * abs(sin(f.x * 12.)), lo, f.y, w.y), roof = far > 0. && far < OUT ? inside(.1, wide_ - .1, u.x, w.x) : 0., cover = max(flap, roof);
      if (fract(fold * 97.) < .4) cloth = mix(cloth, vec3(.62, .60, .54), step(.5, fract((roof > flap ? u.x : f.x) / .5))); veil = max(veil, shade(q, ray, vec2(.1, lo - .1), vec2(wide_ - .1, hi - .1), OUT, w));
      bool under = roof > flap && slip.y > fall; c = mix(c, cloth * (under ? .5 : 1.) * (.94 + .06 * sin(u.x * 9.)), cover); tilt = mix(tilt, roof > flap ? vec2(0., under ? -1.6 : 1.6) : vec2(0., .1), cover); shine *= 1. - cover; veil *= 1. - cover; lamp *= 1. - cover * (under ? .5 : .85);
    }
    return c;
  }
  /** A door in an opening from 0 to size. Kinds: 0 a panelled house door with a light above, 1 a glazed lobby door. */
  vec3 doorway(vec2 u, vec2 size, vec2 w, vec2 slip, int kind, float a) {
    float leaf = kind == 0 ? size.x : size.x * .5, x = mod(u.x, leaf), rim = max(1. - inside(.07, leaf - .07, x, w.x), 1. - inside(-1., size.y - .07, u.y, w.y)), head = size.y - (kind == 0 ? .52 : .45); vec3 paint = kind == 1 ? (a < .5 ? vec3(.05, .045, .04) : vec3(.36, .25, .10)) : a < .25 ? vec3(.03, .035, .035) : a < .45 ? vec3(.03, .08, .05) : a < .6 ? vec3(.17, .03, .025) : a < .8 ? vec3(.16, .075, .035) : vec3(.05, .08, .14), c = paint;
    vec4 r = room(u, size, slip, vec3(a, 3., 9.), 6., 0.); float pane = (1. - rim) * inside(head + .05, size.y - .07, u.y, w.y);
    if (kind == 1) pane = max(pane, (1. - rim) * inside(.24, head - .05, u.y, w.y) * (1. - line(u.y - 1.05, .03, w.y)));
    else { vec2 v = abs(vec2(x - leaf * .5, 0.)); float in1 = inside(.16, leaf - .16, x, w.x), low = in1 * inside(.22, .85, u.y, w.y), high = in1 * inside(1.02, head - .16, u.y, w.y), inner = inside(.20, leaf - .20, x, w.x) * max(inside(.26, .81, u.y, w.y), inside(1.06, head - .20, u.y, w.y)); if (a > .5) pane = max(pane, inner * step(1., u.y)); c *= 1. - .35 * (max(low, high) - inner); }
    light(r.rgb, pane * r.w * 1.3, a * .7, false); shine = .5 * pane; return mix(c, r.rgb * .22, pane);
  }

  /** The wall from close by. n: how many windows fit between its ends, 0 if unknown. */
  vec3 closeUp(int k, vec2 at, vec2 wide, vec2 run, vec2 g, vec2 cell, vec4 p, float n, float start, bool holes, float last, float face, vec3 fn, float high, float foot, vec3 wall, vec3 trim, vec3 board, float unit) {
    vec3 v = normalize(vWall - cameraPosition); vec2 t = vec2(-fn.z, fn.x), w = max(wide * .6, .002), turn, spot; float sun = dot(uSunAt, fn); vec2 slip = vec2(dot(v.xz, t), v.y) / max(abs(dot(v, fn)), .14), ray = clamp(vec2(dot(uSunAt.xz, t), uSunAt.y) / max(sun, .1), -4., 4.);
    float below = high - at.y, own = vSeed, own2 = fract(vSeed * 7.31), own3 = fract(vSeed * 29.3), fine = 1. - smoothstep(.03, .07, max(wide.x * .4, wide.y)); bool street = vFront > 1.5, over = vFront > .9, shops = vFront > 3.5; tilt = vec2(0.); veil = 0.; lamp = 0.;
    float warmth = vPaint.g / max(vPaint.r, .001), bright = dot(vPaint, vec3(.3, .59, .11));
    int m = k == 0 ? 0 : k == 1 ? (bright > .3 ? (own2 < .5 ? 1 : 0) : warmth > .33 && bright < .2 ? 2 : warmth < .6 ? 0 : 4) : k == 2 ? (bright < .42 ? 6 : 1) : k == 4 ? (warmth < .64 || bright > .5 ? 0 : 3) : k == 5 ? (warmth < .6 ? 0 : 7) : k == 6 ? (warmth < .5 || own2 < .3 ? 0 : own2 < .65 ? 3 : 4) : 5;
    vec3 c = wall; bool base = k == 2 && street && at.y < cell.y + .1 && !shops;
    if (m == 7) { float lap = own2 < .5 ? .115 : .19, y = fract(at.y / lap); c = wall * (.97 + .06 * hash(vec3(floor(at.y / lap), floor(at.x / 3.6 + hash(vec3(floor(at.y / lap), 1., face))), face))) * (1. - .42 * (1. - smoothstep(.02, .05, wide.y)) * inside(-.2, .10, y, w.y / lap)); tilt.y -= .10 * fine; c *= .96 + .08 * surface(at, 5).r; }
    else if (k == 3) c = wall; else c = skin(wall, m, at, wide, face, m == 1 || m == 6 ? (base ? .045 : k == 1 ? .005 : .010) : m == 2 && own3 > .4 ? .006 : 0.);
    if (k == 8 && m == 5) { vec2 d = vec2(line(abs(fract(g.x + .5) - .5) * cell.x, .008, w.x), line(abs(fract(g.y + .5) - .5) * cell.y, .008, w.y)) * min(vec2(1.), .02 / wide); c *= 1. - .55 * max(d.x, d.y); }
    float dirt = surface(at + face * 3.1, 7).r - .5; c *= 1. + dirt * (k == 3 || k == 8 ? .10 : k == 7 || m == 3 || m == 1 ? .20 : .32);
    vec3 plain = c;

    vec2 id = floor(g), q = (g - id) * cell, lo = p.xz * cell, hi = p.yw * cell; float D = DEEP[k], arch = 0.; int what = holes && at.y > foot && id.y < last ? 1 : 0;   // 0 nothing 1 a window 2 a house door 3 a lobby 4 a low window with bars 5 a gate
    float topY = foot + hi.y + id.y * cell.y; if (what == 1 && (topY < 1.4 || foot + lo.y + id.y * cell.y < .3)) what = 0;
    if (k == 5 && hash(vec3(id, face)) < .25) what = 0;
    float doorBay = own2 < .5 ? 0. : n - 1.;
    if (what == 1) {
      if (k == 1 && foot > 0. && id.y < .5) lo.y = .10 * cell.y;                                             // tall parlour windows
      if ((k == 0 || k == 1) && own3 > .55) arch = own3 > .85 && id.y > last - 1.5 ? (hi.x - lo.x) * .5 : .13; if (k == 7 && own3 > .5) arch = (hi.x - lo.x) * (own3 > .75 ? .5 : .2);
    }
    if (street && !shops && n > .5) {
      if (k == 1 && foot > 0.) {   // a stoop leads up to the parlour floor; below it is a low floor with bars
        if (at.y < foot) { what = id.x == doorBay ? 0 : 4; q.y = at.y; lo.y = .55; hi.y = min(foot - .45, 1.95); arch = 0.; }
        if (id.x == doorBay && at.y >= foot && id.y < .5) { what = 2; lo.y = 0.; lo.x = cell.x * .5 - .62; hi.x = cell.x * .5 + .62; hi.y = min(2.75, cell.y * .84); }
      } else if (k == 5 || k == 1) { if (id.x == doorBay && id.y < .5) { what = 2; lo = vec2(cell.x * .5 - .47, .3); hi = vec2(cell.x * .5 + .47, 2.62); arch = 0.; } }
      else if (k == 6 && id.y < .5) { if (hash(vec3(id.x, face, 9.)) < .4) { what = 5; lo = vec2(.10 * cell.x, 0.); hi = vec2(.90 * cell.x, 3.3); } }
      else if (run.y > 8. && k != 3 && k != 7 && at.y < min(cell.y, 4.)) { float x = run.x - run.y * .5; vec2 mid = (vec2(id.x, id.x + 1.) * cell.x) - run.y * .5; if (abs(x) < 2.) { what = 3; arch = 0.; q = vec2(x + 2., at.y); lo = vec2(.9, 0.); hi = vec2(3.1, 2.65); } else if (mid.x < 2. && mid.y > -2.) what = 0; }
    }

    // Ornament of the wall itself: courses of stone, corners, a plinth, columns.
    bool dressed = over && k != 3 && k != 5 && k != 6 && k != 8; float sillDepth = k == 1 ? .10 : .07;
    if (dressed && k != 4 && k != 7 && high > 9. && own3 < .75) {   // a course of stone over the ground floor, another under the top one
      for (int i = 0; i < 2; i++) { float y = i == 0 ? (shops ? foot + .12 : foot + cell.y * (k == 1 && foot > 0. ? .02 : 1.02)) : foot + (last - 1.) * cell.y; if (i == 1 && (last < 3.5 || k == 1)) break; float b = jut(at, slip, vec2(-1e4, y - .13), vec2(1e4, y + .13), .09, w, turn, spot); c = mix(c, trim * (1. + dirt * .3), b); tilt = mix(tilt, turn + vec2(0., (spot.y - y) * 5.), b); veil = max(veil, shade(at, ray, vec2(-1e4, y - .13), vec2(1e4, y + .13), .09, w) * (1. - b)); }
    }
    if (k == 0 && over && run.y > 5. && own2 > .62 && high > 8. && at.y > foot && below > .9) { float row = floor(at.y / .42), long_ = mod(row, 2.) < 1. ? .62 : .40, d = min(run.x, run.y - run.x), f = fract(at.y / .42) * .42; float b = 1. - smoothstep(long_ - w.x, long_ + w.x, d); c = mix(c, trim * (1. - .4 * (1. - inside(.012, .408, f, w.y))) * (1. + dirt * .3), b); tilt *= 1. - b; }   // corner stones
    if (street && !shops && k != 3 && k != 5 && k != 7 && foot < .1) { float b = jut(at, slip, vec2(-1e4, -1.), vec2(1e4, .82), .05, w, turn, spot); vec3 stone = k == 0 || k == 4 ? mix(trim, vec3(.33, .32, .30), .6) : trim * .82; c = mix(c, stone * (.8 + .4 * surface(at, 6).r), b); tilt = mix(tilt, turn, b); }   // the plinth
    if (k == 7 && over) {   // columns between the windows, a ledge over every floor
      float x = (abs(fract(g.x + .5) - .5)) * cell.x * sign(fract(g.x + .5) - .5), r = min(p.x * cell.x * .62, .22), y = q.y, shaft = line(x, r, w.x), cap = max(inside(hi.y - .05, hi.y + .22, y, w.y), inside(lo.y - .42, lo.y - .05, y, w.y)) * line(x, r * 1.3, w.x); if (at.y > foot) { tilt = mix(tilt, vec2(x / r * 1.6, 0.), shaft * step(lo.y - .4, y) * step(y, hi.y + .2)); c *= 1. - .35 * smoothstep(.55, 1., abs(x) / r) * shaft - .4 * inside(r, r * 1.35, abs(x), w.x); tilt = mix(tilt, vec2(0., (fract(y / .11) - .5) * 1.4 * fine), cap); }
      float e = foot + floor((at.y - foot) / cell.y + .5) * cell.y, b = jut(at, slip, vec2(-1e4, e - .11), vec2(1e4, e + .10), .28, w, turn, spot) * step(foot - .1, e); c = mix(c, wall * (1. + dirt * .3), b); tilt = mix(tilt, turn + vec2(0., (fract((spot.y - e) / .1) - .5) * 1.2 * fine), b); veil = max(veil, shade(at, ray, vec2(-1e4, e - .11), vec2(1e4, e + .10), .28, w) * (1. - b));
    }

    if (k == 3) {   // a curtain wall: thin posts, a panel in front of each floor slab, glass, and offices with strip lights
      bool hall = street && at.y < 5.; vec2 key = id + vec2(start, 0.); float who = hash(vec3(key, face + vSeed * 91.)), area = hash(vec3(floor(key / vec2(4., 3.)), face)), y = hall ? at.y : q.y, slab = hall ? line(at.y - 4.85, .28, w.y) : 1. - smoothstep(lo.y - w.y, lo.y + w.y, y), post = jut(vec2(q.x < cell.x * .5 ? q.x : q.x - cell.x, 0.), vec2(slip.x, 0.), vec2(-.035, -9.), vec2(.035, 9.), .10, w, turn, spot), rail = max(line(y - (hall ? 2.7 : lo.y), .03, w.y), hall ? line(y - .06, .08, w.y) : line(y, .02, w.y)); post *= min(1., .16 / wide.x); rail *= min(1., .08 / wide.y);
      vec3 tint = clamp(vPaint * 1.25, 0., 1.), pan = vPaint * (.34 + .46 * (.25 + .35 * who + .3 * area)); float drop = who < .4 ? .15 + .7 * fract(who * 17.) : 0., on = hall ? 1. : max(step(.84, hash(vec3(key + .5, face))), step(.93, area));
      vec2 u = vec2(q.x, hall ? at.y : q.y - lo.y); vec2 far = u + slip * .1; float d = (slip.y > 0. ? (hall ? 4.6 : hi.y - lo.y + .25) - u.y : u.y + (hall ? 0. : .5)) / max(abs(slip.y), .02), deep = min(d, hall ? 9. : 8.); vec2 h = at + slip * deep; vec3 in_ = deep < d ? vec3(.55, .54, .50) * (.8 + .2 * step(.5, fract(h.x / 5.))) : slip.y > 0. ? vec3(.62) : vec3(.24, .23, .22); float strips = slip.y > 0. && deep >= d ? line(fract(deep / 2.4) - .5, .06, .02) * step(.2, fract(h.x / 1.5)) : 0.;
      float blind = hall ? 0. : smoothstep(-w.y, w.y, u.y - (hi.y - lo.y) * (1. - drop)); in_ = mix(in_, vec3(.7), blind); light(in_, on * (1. - slab) * (mix(.50 / (1. + .06 * deep) + strips, .5, blind)), .85, true); lampTone = mix(lampTone, lampTone * tint * 1.6, .35);
      c = mix(pan, in_ * tint * .30, hall ? .7 : .30 + .3 * blind); c = mix(c, vPaint * .52 * (1. + dirt * .2), slab); c = mix(c, vPaint * .55 + .03, max(rail, post)); tilt = mix(vec2(0.), turn, post); shine = mix(.85, .45, slab) * (1. - .8 * max(rail, post)); lamp *= 1. - max(rail, post); warp = (vec3(who, area, fract(who * 13.)) - .5) * .03; bend = vec3(t.x * tilt.x, tilt.y, t.y * tilt.x); return c;
    }

    if (what > 0) {
      vec2 mid = (lo + hi) * .5, half_ = (hi - lo) * .5; float over_ = arch > 0. ? arch * (1. - sqrt(max(0., 1. - pow(clamp((q.x - mid.x) / half_.x, -1., 1.), 2.)))) : 0., open = inside(lo.x, hi.x, q.x, w.x) * inside(lo.y, hi.y - over_, q.y, w.y); vec2 h = q + slip * D; bool door = what == 2 || what == 3 || what == 5;
      if (open < 1.) {   // what frames the opening
        if (!door && k != 8) {
          vec2 a = vec2(lo.x - .07, lo.y - .13), b = vec2(hi.x + .07, lo.y); if (k == 4) { a.x = lo.x; b.x = hi.x; } float s = jut(q, slip, a, b, sillDepth, w, turn, spot); c = mix(c, k == 5 ? vec3(.78) : trim * (1.04 + dirt * .3), s); tilt = mix(tilt, turn, s); veil = max(veil, shade(q, ray, a, b, sillDepth, w) * (1. - s)); c *= 1. - .30 * step(q.y, lo.y - .13) * smoothstep(1.3, .0, lo.y - .13 - q.y) * inside(lo.x, hi.x, q.x, .10) * max(0., .15 - dirt * 1.6);   // the sill, and where the rain runs off it
        }
        float rise = q.y - hi.y + over_, along = q.x - mid.x;
        if (k == 1 || k == 2 && own2 > .55 || what == 2 && k != 5) {   // a lintel that sticks out like a small roof
          float far = k == 1 ? .16 : .10, e = k == 1 ? .16 : .08; vec2 a = vec2(lo.x - e, hi.y + .14), b = vec2(hi.x + e, hi.y + .30); if (arch < .3) { float s = jut(q, slip, a, b, far, w, turn, spot); c = mix(c, trim * (1. + dirt * .3), max(s, inside(lo.x - e * .6, hi.x + e * .6, q.x, w.x) * inside(0., .16, rise, w.y))); tilt = mix(tilt, turn, s); veil = max(veil, shade(q, ray, a, b, far, w) * (1. - s)); } else { float ring = smoothstep(-w.x, w.x, .16 - abs(length(vec2(along, q.y - hi.y + half_.x)) - half_.x - .08)) * step(hi.y - half_.x, q.y); c = mix(c, trim, ring); }
        } else if (k == 0 || k == 4 && m == 0 && own2 > .5 || k == 6) {
          float band = inside(lo.x - .10, hi.x + .10, q.x, w.x) * inside(0., own2 < .5 ? .20 : .21, rise, w.y); if (own2 < .5 || k == 6) { c = mix(c, trim * (1. + dirt * .3), band); tilt *= 1. - band; } else { float j = fract((q.x - lo.x) / .067 - along * rise * 1.2); c = mix(c, wall * (.82 + .24 * hash(vec3(floor((q.x - lo.x) / .067 - along * rise * 1.2), id.y, face))) * (1. - .3 * fine * (1. - inside(.08, .92, j, w.x / .067))), band * step(.5, fine + .5)); tilt *= 1. - band; }   // a stone, or bricks on end
        } else if (k == 5) {   // white boards around it, shutters on some
          float s = inside(lo.x - .10, hi.x + .10, q.x, w.x) * inside(lo.y - .02, hi.y + .12, q.y, w.y); c = mix(c, vec3(.78), s); tilt *= 1. - s; if (what == 1 && own3 > .55) { float x = abs(along) - half_.x - .10, b = inside(0., .34, x, w.x) * inside(lo.y, hi.y, q.y, w.y); vec3 paint = own2 < .3 ? vec3(.03, .035, .04) : own2 < .6 ? vec3(.03, .09, .06) : own2 < .8 ? vec3(.04, .07, .15) : vec3(.20, .03, .03); c = mix(c, paint * (1. - .5 * fine * step(.6, fract(q.y / .05)) * inside(.05, .29, x, w.x)), b); tilt = mix(tilt, vec2(0., -.3 * fine), b); }
        }
      }
      if (open > 0.) {
        vec2 lift = tilt; tilt = vec2(0.); float over2 = arch > 0. ? arch * (1. - sqrt(max(0., 1. - pow(clamp((h.x - mid.x) / half_.x, -1., 1.), 2.)))) : 0., seen = inside(lo.x, hi.x, h.x, w.x) * inside(what == 1 || what == 4 ? lo.y : -9., hi.y - over2, h.y, w.y); vec2 u = h - lo, size = hi - lo; vec3 s; float a = hash(vec3(id, face + 41.));
        if (what == 1 || what == 4) s = window(k, u, size, size.y - over2, w, slip, id + (what == 4 ? 60. : 0.), face); else if (what == 5) s = shutter(u, w, a); else s = doorway(u, size, w, slip, what - 2, what == 3 ? fract(face * .37) : k == 1 || k == 5 ? fract(face * .37 + own) : a);
        if (what > 1 && at.y + slip.y * D < 0.) s = vec3(.22);
        // The sides of the opening, and the shadow of its edge on what lies back in it.
        vec2 lit = h + ray * D; veil = 1. - inside(lo.x, hi.x, lit.x, w.x + .01) * (1. - smoothstep(-.01 - w.y, .01 + w.y, lit.y - hi.y + over2));
        if (seen < 1.) { vec2 away = max(lo - h, h - hi); vec3 side = (h.y < lo.y ? trim : plain) * .82; s = mix(side, s, seen); shine *= seen; lamp *= seen; tilt = mix(away.x > away.y ? vec2(h.x < mid.x ? 4. : -4., 0.) : vec2(0., h.y < mid.y ? 4. : -4.), tilt, seen); veil *= seen; }
        s *= .72 + .28 * smoothstep(0., .22, min(min(h.x - lo.x, hi.x - h.x), hi.y - over2 - h.y) + .06);   // less light gets into corners
        if ((k == 0 || k == 4 && own2 > .4) && what == 1 && a < .11) { vec2 lo2 = vec2(mid.x - .31, lo.y + .02), hi2 = vec2(mid.x + .31, lo.y + .43); float b = jut(q, slip, lo2, hi2, .24, w, turn, spot); vec2 e = spot - lo2; s = mix(s, vec3(.40, .40, .37) * (turn == vec2(0.) ? 1. - .45 * fine * step(.5, fract(e.y / .035)) * inside(.05, .57, e.x, w.x) : 1.), b); tilt = mix(tilt, turn, b); shine *= 1. - b; lamp *= 1. - b; veil *= 1. - b; }   // air conditioner
        if (what == 4) { float b = max(line(fract(q.x / .13) - .5, .010 / .13, w.x / .13) * min(1., .04 / wide.x), line(fract((q.y - lo.y) / .6) - .5, .02, w.y / .6)); s = mix(s, vec3(.02), b); shine *= 1. - b; lamp *= 1. - b; }
        c = mix(c, s, open); tilt = mix(lift, tilt, open); shine *= open; lamp *= open;
      }
    }
    if (k == 1 && street && !shops && foot > 0. && n > .5 && at.y < foot) {   // the stoop, seen from the front: steps between two low walls
      float x = run.x - (doorBay + .5) * cell.x, step_ = foot / 11., y = fract(at.y / step_), b = line(x, .95, w.x), wing = b - line(x, .72, w.x); vec3 stone = wall * (m == 0 ? vec3(.8) : vec3(1.)) * (.85 + .3 * surface(at, 2).r); stone = mix(stone, vec3(dot(stone, vec3(.33))), m == 0 ? .7 : 0.);
      c = mix(c, mix(stone * (1. - .45 * (1. - smoothstep(.0, .35, y))) * (1. + .35 * smoothstep(.8, .95, y)), stone * .92, wing), b); tilt = mix(tilt, vec2(0., (1. - wing) * .5 * smoothstep(.75, .95, y)), b); shine *= 1. - b; lamp *= 1. - b; veil = mix(veil, 0., b); c *= 1. - .35 * inside(.95, 1.2, abs(x), .06) * step(sun, 10.);
    }
    if (what == 3 || street && !shops && run.y > 8. && k != 3 && k != 1 && k < 5) {   // the lobby's surround, two lamps, and on some a canopy
      float x = run.x - run.y * .5, frame = line(x, 1.42, w.x) * (1. - smoothstep(-w.y, w.y, at.y - 3.05)) * (1. - line(x, 1.1, w.x) * (1. - smoothstep(-w.y, w.y, at.y - 2.65))); c = mix(c, trim * (1.02 + dirt * .3), frame); tilt *= 1. - frame; vec2 l = vec2(abs(x) - 1.75, at.y - 2.15); float bulb = 1. - smoothstep(.10 - w.x, .10 + w.x, length(l * vec2(1., .62))); c = mix(c, vec3(.55, .5, .4), bulb); shine *= 1. - bulb; float gleam = bulb + .22 * exp(-dot(l, l) * 2.2) * (1. - lamp); if (gleam > lamp) { lampTone = vec3(1., .76, .46); lamp = gleam; }
      if (hash(vec3(face, 3., 77.)) < .5) { vec2 a = vec2(-1.25, 2.72), b = vec2(1.25, 3.05); float s = jut(vec2(x, at.y), slip, a, b, 2.4, w, turn, spot); vec3 cloth = CLOTH[int(fract(face * .173) * 6.)]; c = mix(c, cloth, s); tilt = mix(tilt, turn, s); shine *= 1. - s; lamp *= 1. - s; veil = max(veil * (1. - s), shade(vec2(x, at.y), ray, a, b, 2.4, w) * (1. - s)); }
    }
    if (shops && at.y < foot + .3) { float X = (run.y > 0. ? run.x : at.x) / unit, nr = floor(X); c = shopFront(c, board, vec2((X - nr) * unit, at.y), unit, nr, w, slip, ray, foot - 1.24, face); }

    // The top: a cornice on brackets, or a plain coping.
    if (k != 8 && k != 5 && high > 5. && below < 3.) {
      bool grand = over && k != 4 && k != 6 && (k != 0 || own < .62) && below > -.5; vec3 paint = k == 0 && own2 > .5 ? (own3 < .4 ? vec3(.17, .20, .16) : own3 < .7 ? vec3(.30, .26, .19) : vec3(.13, .08, .06)) : trim; paint *= 1. + dirt * .3; vec2 a = vec2(-1e4, high - .24), b = vec2(1e4, high + 9.);
      if (!grand) { float s = jut(at, slip, a, b, .05, w, turn, spot); c = mix(c, trim * (1. + dirt * .3), s); tilt = mix(tilt, turn, s); veil = max(veil, shade(at, ray, a, b, .05, w) * (1. - s)); }
      else {
        float out_ = k == 2 ? .55 : .48, step_ = run.y > 0. ? run.y / max(1., floor(run.y / (k == 2 ? .42 : .82) + .5)) : .8, thick = k == 2 ? .20 : .16, tall = k == 2 ? .22 : .50, i, f; a.y = high - .36; float frieze = inside(high - 1.02, high + 9., at.y, w.y); c = mix(c, paint, frieze); tilt = mix(tilt, vec2(0.), frieze); shine *= 1. - frieze; lamp *= 1. - frieze; float dark = shade(at, ray, a, b, out_, w); c *= 1. - .30 * inside(high - 1.10, high - 1.02, at.y, w.y);
        vec2 e = vec2((run.y > 0. ? run.x : at.x), at.y); float back = e.x - slip.x * out_ * .8; i = floor(back / step_); e.x -= (i + .5) * step_; vec2 lo2 = vec2(-thick * .5, high - .36 - tall), hi2 = vec2(thick * .5, high - .34); float s = jut(e, slip, lo2, hi2, out_ * .8, w, turn, spot); c = mix(c, paint * 1.03, s); tilt = mix(tilt, turn == vec2(0.) ? vec2(0., (spot.y - high + .36 + tall * .5) / tall * 2.2) : turn, s); dark = max(dark, shade(e, ray, lo2, hi2, out_ * .8, w)) * (1. - s);   // brackets, or small teeth of stone
        s = jut(at, slip, a, b, out_, w, turn, spot); f = spot.y - high + .36; c = mix(c, paint * (turn.y < 0. ? .85 : 1.05), s); tilt = mix(tilt, turn == vec2(0.) ? vec2(0., mix(-.9, .7, step(.5, fract(f / .24))) * (.4 + .6 * fine)) : turn, s); veil = max(veil * (1. - frieze), dark * (1. - s));
      }
    }
    bend = vec3(t.x * tilt.x, tilt.y, t.y * tilt.x); return c;
  }

  /** The colour of a wall. "run" is what measure() found. */
  vec3 facade(vec2 at, vec2 wide, float face, vec3 fn, vec2 run) {
    if (vKind > 8.5) return vPaint * (vPaint.r > vPaint.b * 1.2 ? 1. : .86 + .14 * smoothstep(.1, .3, fract(at.x / .9)) * (1. - smoothstep(.2, .6, wide.x)));   // machine rooms and tanks; ribs on the metal ones
    int k = int(clamp(vKind, 0., 8.)); vec2 cell = GRID[k] * (.93 + .14 * vSeed); vec4 p = PANE[k];
    float high = vWall.y / max(vTop, .02), below = high - vWall.y, shop = step(3.5, vFront), roofline = k == 3 || k == 8 ? .4 : .9, foot = shop > 0. ? max(2.6, min(4.6, high - .1)) : k == 1 && vFront > 1.5 && high > 8. ? 2.2 : 0., n = 0.;   // height of the building; metres down from its top; where its floors start
    // Whole bays fill the wall and whole floors its height, if both are known.
    if (run.y > 0.) { n = max(floor(run.y / cell.x + .5), step(k == 3 || k == 8 ? 0. : .42 * cell.x, run.y)); cell.x = run.y / max(n, 1.); } float room_ = high - foot - roofline; if (high < 40. && room_ > cell.y * .6) cell.y = room_ / max(1., floor(room_ / cell.y + .5)); bool holes = run.y <= 0. || n > .5;
    vec2 g = vec2((run.y > 0. ? run.x : at.x) / cell.x, (at.y - foot) / cell.y), f = fract(g), aa = wide / cell; float fine = max(aa.x, aa.y), last = floor(room_ / cell.y + .02), start = run.y > 0. ? floor((at.x - run.x) / cell.x + .37) : 0.; vec2 key = floor(g) + vec2(start, 0.);   // key tells windows apart on neighbouring walls too
    float sharp = 1. - smoothstep(.30, .85, fine);
    vec3 wall = mix(vec3(dot(vPaint, vec3(.3, .59, .11))), vPaint, k == 3 ? 1. : .72) * (k == 3 ? 1. : 1.22); float grain = hash(vec3(floor(at / vec2(.9, .45)), face)) - .5, blotch = hash(vec3(floor(at / vec2(7., 9.)), face + 3.)) - .5;
    wall *= 1. + (grain * .10 * (1. - smoothstep(.2, .9, wide.y)) * smoothstep(.02, .10, wide.y) + blotch * .05 * smoothstep(.02, .2, wide.y)) * (k == 3 ? .3 : 1.);
    float base = shop * (1. - step(foot, vWall.y)), all = (p.y - p.x) * (p.w - p.z);
    float body = step(floor(g.y) + .5, last) * step(k == 5 ? .6 : 1., vWall.y) * (holes ? 1. : 0.); if (below > high * .999) body = 0.;
    float who = hash(vec3(key, face + vSeed * 91.)); vec3 pan = mix(vec3(.030, .040, .052), vec3(.16, .17, .17), who * who * .7);   // blinds and dark rooms
    float area = hash(vec3(floor(key / vec2(4., 3.)), face)); if (k == 3) pan = mix(vPaint * .34, vPaint * .80, .25 + .35 * who + .3 * area);
    vec3 trim = k == 0 || k == 1 || k == 7 ? mix(wall, vec3(.60, .55, .47), .38) : k == 5 ? vec3(.80) : k == 3 ? vPaint * .55 : wall * .82;
    bool bare = (k == 0 || k == 1 || k == 7) && vFront > .4 && vFront < .6 && high < 32. && hash(vec3(floor(g.x), face, vSeed)) > .16; if (bare) holes = false;   // most side walls between neighbours have few windows
    float unit = 5.2, nr = 0.; vec3 tone = vec3(0.); if (base > 0.) { if (run.y > 0.) unit = run.y / max(1., floor(run.y / 5.6 + .5)); float X = (run.y > 0. ? run.x : at.x) / unit; nr = floor(X); tone = mix(wall * .6, (vec3(hash(vec3(nr, face, 1.)), hash(vec3(nr, face, 2.)), hash(vec3(nr, face, 3.))) * .6 + .25) * vec3(.42, .30, .26), .5); }
    float px = max(wide.y, wide.x * .4), close = 1. - smoothstep(.10, .17, px), iron = 0., ironShade = 0., dim = mix(.70, 1., smoothstep(0., min(14., high * .6 + 1.), vWall.y)); vec3 c;   // less sky reaches the foot of a wall
    if (sharp > 0. && !bare && (k == 0 || k == 1) && high > 12.5 && high < 25. && vFront > 1.5 && vSeed > .3 && hash(vec3(face, vSeed, 7.)) < .55 && vWall.y > 4.6 && below > 1.4) { vec3 v = normalize(vWall - cameraPosition); vec2 slip = vec2(dot(v.xz, vec2(-fn.z, fn.x)), v.y) / max(abs(dot(v, fn)), .22); iron = escape(g - slip * .9 / cell, cell, aa) * smoothstep(uIron * .93, uIron + .01, distance(vWall, cameraPosition)); ironShade = escape(g - vec2(.45, -.6) / cell, cell, aa * 2.); }
    if (close < 1.) {
      float w = clamp(fine * .6, .012, .25), pane = inside(p.x, p.y, f.x, w) * inside(p.z, p.w, f.y, w) * body;
      float frame = k == 5 ? inside(p.x - .05, p.y + .05, f.x, w) * inside(p.z - .05, p.w + .06, f.y, w) : k == 3 ? 1. - inside(.03, .97, f.x, w) : inside(p.x - .05, p.y + .05, f.x, w) * (inside(p.w, p.w + .07, f.y, w) + inside(p.z - .05, p.z, f.y, w));
      if (k == 5 && hash(vec3(floor(g), face)) < .25 || bare) { pane = 0.; frame = 0.; }                       // not every bay of a house has a window
      if (k == 5) wall *= 1. - .10 * step(.8, fract(vWall.y / .28)) * (1. - smoothstep(.05, .2, wide.y));     // siding
      if (sharp > 0. && !bare) {   // what depth does: the sides of the opening show, and the pane moves behind them
        vec3 v = normalize(vWall - cameraPosition); vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6); float into = max(abs(dot(v, fn)), .22); vec2 slip = vec2(dot(v.xz, t), v.y) / into, h = f + slip * DEEP[k] / cell;
        float seen = inside(p.x, p.y, h.x, w) * inside(p.z, p.w, h.y, w); vec3 side = wall * (h.y < p.z ? .95 : h.y > p.w ? .34 : .55);
        if (k == 0 && hash(vec3(floor(g), face + 5.)) < .10) pan = mix(pan, vec3(.34, .34, .33), inside(p.z, p.z + .13, h.y, w) * inside(p.x + .05, p.y - .05, h.x, w));     // air conditioner
        pan *= mix(.55, 1., smoothstep(0., .13, p.w - h.y)); pan = mix(side, pan, seen);
      }
      vec3 mid = mix(mix(wall, trim, clamp(frame, 0., 1.) * body * (k == 3 ? .8 : 1.)), pan, pane), away = k == 3 ? vPaint * (.42 + .26 * area) * (1. - .22 * inside(-.02, .24, f.y, aa.y) * (1. - smoothstep(.5, 1.6, aa.y))) : mix(wall, vec3(.07, .08, .09), all * body * (vFront > .4 && vFront < .6 && k < 2 && high < 32. ? .12 : .62) * mix(1., .75 + .5 * inside(p.z, p.w, f.y, max(aa.y, .02)) , 1. - smoothstep(.4, 1.3, aa.y)));
      c = mix(away, mid, sharp); shine = (k == 3 ? .85 : .5) * mix(all * body * (k == 3 ? 1. : .35), pane * (1. - iron), sharp);
      if (k == 4 && vSeed > .45) c *= 1. - .22 * inside(.0, .10, f.y, w) * sharp;                             // balcony and floor edges
      if (base > 0.) { float bay = (run.y > 0. ? run.x : at.x) / unit - nr, glassy = inside(.06, .94, bay, .02) * inside(.5, foot - 1.3, vWall.y, .1), sign = inside(foot - 1.2, foot - .2, vWall.y, .08), s = 1. - smoothstep(.12, .5, wide.x / unit); c = mix(c, mix(mix(wall * .7, vec3(.05, .055, .06), glassy), tone, sign), s); shine = mix(shine, glassy * .4, s); lamp = glassy * .42 * s * step(.30, hash(vec3(nr, face, 13.))); lampOn = 1.; }
      else { lamp = pane * (k == 3 ? max(step(.84, hash(vec3(key + .5, face))), step(.93, area)) : step(.70, hash(vec3(floor(g) + .5, face)))) * .8; lampOn = sharp; }
      if (k != 3 && k != 8 && k != 5) c = mix(c, trim, .75 * (1. - smoothstep(.75, .85 + wide.y, below)) * step(5., high)) * (1. - .38 * inside(.80, 1.25, below, .05 + wide.y * .5) * step(5., high));            // cornice, and the shade under it
    }
    if (close > 0.) {
      float shine0 = shine, lamp0 = lamp; near = close; shine = 0.; vec3 d = closeUp(k, at, wide, run, g, cell, p, n, start, holes, last, face, fn, high, foot, wall, trim, tone, unit); lampOn = mix(lampOn, 1., close); lamp = mix(lamp0, lamp, close); shine = mix(shine0, shine, close); veil *= close; bend *= close;
      c = mix(c, d, close);
    }
    c = mix(c * (1. - .3 * ironShade), vec3(.035, .036, .04), iron); shine *= 1. - iron; lamp *= 1. - .8 * iron; return c * dim;
  }
  /** Lit windows after dark. Where facade() drew them one by one it has already said which are lit. */
  void lights(vec2 at, vec2 wide, float face) {
    vec2 g = at / vec2(3.4, 3.7), f = fract(g), aa = wide / vec2(3.4, 3.7); float sharp = 1. - smoothstep(.35, .9, max(aa.x, aa.y)), pane = step(.22, f.x) * step(f.x, .78) * step(.28, f.y) * step(f.y, .8) * step(3., vWall.y);
    float on = step(.70, hash(vec3(floor(g) + .5, face)));
    // Far off, single windows blur together, so light patches of them instead, always a little larger than a pixel, some brighter than others.
    float l = max(log2(max(aa.x, aa.y) * 1.6), 0.), l0 = floor(l), k = l - l0; vec2 G0 = floor(g / exp2(l0)), G1 = floor(g / exp2(l0 + 1.)); float h0 = hash(vec3(G0 + 7.5, face + l0)), h1 = hash(vec3(G1 + 7.5, face + l0 + 1.)), busy = .5 + .9 * hash(vec3(floor(g / vec2(9., 5.)), face + 3.));
    float patchOn = mix(smoothstep(.62, .98, h0), smoothstep(.62, .98, h1), k) * busy * .85 / (1. + .22 * l) * step(3., vWall.y); if (sharp < .5) lampTone = mix(vec3(1., .66, .34), vec3(1., .88, .70), step(.55, fract(h0 * 41.))); float own = lampOn * uReal;
    glow = mix(mix(.012 + patchOn, on * pane, sharp * (1. - own)), lamp, own) * (1. - uDay);
  }`;
