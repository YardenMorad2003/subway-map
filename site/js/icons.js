// Famous buildings, drawn one by one in tools/icons, each with walls of its own.
import * as THREE from 'three';
import { STYLES, WIDE } from './wall-styles.js';

export const OWN = 10;   // the kind of wall that looks its pattern up in the table of styles

/** The table of wall patterns as a texture: a row for each style, six texels of four numbers. tools/icons/kit.py says what they mean. Beside them, from the seventh texel on, those of all other buildings, from wall-styles.js.
 * No graphics card must take a picture higher than 4,096, so the rows stand in columns of 4,096 side by side, each SPAN texels wide: row 4,096 is at the top of the second column. That gives room for 16,384 rows and more. */
export const SPAN = 6 + WIDE, DEEP = 4096;
/** Shader code for where texel k of row `id` (an int) lies in the table. */
export const cell = (k, id) => `ivec2(${k} + (${id} >> 12) * ${SPAN}, ${id} & 4095)`;
export function table(styles = [], room = 0) {   // room: rows left free behind the styles, which relief.js fills while the map runs
  const rows = styles.length + room, columns = Math.max(1, Math.ceil(rows / DEEP)), wide = SPAN * columns, high = Math.min(DEEP, Math.max(rows, STYLES.length)), v = new Float32Array(wide * high * 4); styles.forEach((s, i) => v.set(s, ((i % DEEP) * wide + Math.floor(i / DEEP) * SPAN) * 4)); STYLES.forEach((s, i) => v.set(s.numbers, (i * wide + 6) * 4));
  const t = new THREE.DataTexture(v, wide, high, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t;
}

/** Shader code. Needs facade.js, which has uStyle and share(), and what that needs. `fit` is how much wider a bay is than the style says, so that whole bays fill the wall; 0 is a wall too narrow for windows. `by`: do windows stand in groups. */
export const STYLED = `
  #ifdef CLOSE
  /** A pane of glass between posts, and the office behind it: its ceiling with strips of light, a blind here and there. u: a place on it, from 0 to size. Wide ones are divided, and so are those that run past several floors. */
  vec3 office(vec2 u, vec2 size, vec2 w, vec2 slip, vec2 id, float face, vec3 glass, vec3 metal, out float level, inout float seen) {
    vec2 many = max(vec2(1.), floor(size / vec2(1.9, 3.9) + vec2(.4, .35))), part = size / many, nr = clamp(floor(u / part), vec2(0.), many - 1.), q = u - nr * part, key = id * many + nr; float who = hash(vec3(key, face + 3.)), drop = who < .36 ? .12 + .75 * fract(who * 17.) : 0., rim = 1. - inside(.03, part.x - .03, q.x, w.x) * inside(.03, part.y - .03, q.y, w.y), gap_ = (1. - inside(.045, part.x - .045, q.x, w.x) * inside(.045, part.y - .045, q.y, w.y)) * (1. - rim);
    float d = (slip.y > 0. ? part.y + .25 - q.y : q.y + .4) / max(abs(slip.y), .02), deep = min(d, 7.); vec2 h = u + id * size + slip * deep; vec3 in_ = deep < d ? vec3(.52, .50, .46) * (.72 + .28 * step(.45, fract(h.x / 3.7 + who * .1))) * (1. - .5 * step(h.y - id.y * size.y - nr.y * part.y, .9)) : slip.y > 0. ? vec3(.62) : vec3(.24, .23, .22);
    float strips = slip.y > 0. && deep >= d ? line(fract(deep / 2.4) - .5, .06, .02) * step(.2, fract(h.x / 1.5)) : 0., blind = smoothstep(-w.y, w.y, q.y - part.y * (1. - drop)); in_ = mix(in_, vec3(.66, .65, .61) * (1. - .16 * step(.6, fract(q.y / .05)) * (1. - smoothstep(.008, .022, w.y))), blind);
    float shut = max(rim, gap_); level = (1. - shut) * mix(.62 / (1. + .06 * deep) + strips, .5, blind); lampTone = (who < .7 ? vec3(1., .84, .58) : vec3(.92, .93, .90)) * (.16 + 1.25 * in_); vec3 tint = glass / max(max(glass.r, max(glass.g, glass.b)), .004);
    vec3 c = mix(glass, in_ * mix(vec3(1.), tint, .6) * .26, .34 + .26 * blind) * (1. - .30 * smoothstep(.22, 0., part.y - q.y)); c = mix(mix(c, vec3(.012), gap_), metal * (.7 + .3 * smoothstep(0., .02, q.x)), rim); seen *= 1. - shut; return c;
  }
  #endif
  /** Balconies one above the other in front of every group of windows, or every second one: a slab, and a rail, a wall or a pane before it. Made up, for blocks of flats of the fifties to the nineties. "raw": bays from the left end. Returns colour and cover. */
  vec4 terraces(vec2 raw, vec2 cell, float start, float high, int by, bool flats, float whim, vec2 slip, vec2 ray, vec2 w, vec3 wall, inout float shadow) {
    const float FAR = 1.5; if (flats) raw.x += 1.; float m = by > 2 ? 4. : float(by) + 1., a = by > 2 && !flats ? 1. : .06, b = by > 2 ? (flats ? 1.94 : 3.) : m - .06, off = raw.x - slip.x * FAR / cell.x, k = floor(off / m), y = floor(raw.y - slip.y * FAR / cell.y + .08), every = whim < .4 && by != 2 ? 2. : 1.; vec4 none = vec4(0.);
    if (off - k * m < a || off - k * m > b || mod(k, every) > .5) k = floor(raw.x / m); if (mod(k, every) > .5) return none; if (slip.y > 0. && raw.y - slip.y * FAR / cell.y - y > .42) y += 1.; float up = start + y * cell.y; if (up < 8. || up + 2. > high) return none;
    vec2 q = raw * cell + vec2(0., start), turn, t2, spot, lo = vec2((k * m + a) * cell.x + .1, up - .17), hi = vec2((k * m + b) * cell.x - .1, up + .05); vec3 slab = mix(wall, vec3(.42, .41, .39), .75), rail = whim < .3 ? vec3(.05) : whim < .62 ? mix(wall, vec3(.42), .45) : whim < .8 ? wall : vec3(.10, .13, .14);
    float s = jut(q, slip, lo, hi, FAR, w, turn, spot), f = jut(q, slip, vec2(lo.x, hi.y), vec2(hi.x, up + 1.08), FAR, w, t2, spot) * (whim < .3 ? .38 : whim > .8 ? .6 : 1.); shadow = max(shade(q, ray, lo, hi, FAR, w), .7 * shade(q, ray, vec2(lo.x, up), vec2(hi.x, up + 1.), FAR, w));
    vec4 c = vec4(rail * (t2.y < 0. ? .5 : 1.), f); c.rgb = mix(c.rgb, slab * (turn.y < 0. ? .45 : 1.), s); c.a = max(c.a, s); return c;
  }
  vec3 styled(int id_, float fit, int by, vec2 at, vec2 wide, float face, vec3 fn) {
    #define S(k) texelFetch(uStyle, ${cell('k', 'id_')}, 0)
    vec4 a = S(0), b = S(1), wall = S(2), sill = S(3), glass = S(4), more = S(5); int kind = int(a.z + .5); vec2 cell = vec2(a.x * max(fit, .01), a.y), g = vec2(at.x, at.y - more.z) / cell, aa = max(wide / cell, .003);
    vec2 raw = g;
    if (by > 0) {   // windows in groups, see together() in city-worker.js: those of a group move together until only a narrow pier is left between them, and the space between the groups grows
      float m = float(by) + 1., first = floor(g.x / m) * m, u = g.x - first, from = 0., n = m, s = b.y - b.x, t = min((a.w < -2.5 ? sill.a : .34) / cell.x, (1. - s) * .5); if (by == 3) { from = 1.; n = 2.; }
      if (by == 3 && s > .5) {   // blocks of flats: a living room, two small windows of baths or kitchens, and the living room of the next flat, its mirror image
        if (u > 1. && u < 3.) { float right = step(2., u), small = s * .42; g.x = first + 1. + right + clamp(b.x + u - (right > .5 ? 2.13 : 1.87 - small), .002, .998); b.y = b.x + small; b.z += .24 * (b.w - b.z); } else g.x = first + (u < 2. ? clamp(u + .10, .002, .998) : 3. + clamp(u - 3.10, .002, .998));
      } else if (by < 3 || u > 1. && u < 3.) { u -= from; float start = (n - n * s - (n - 1.) * t) * .5, i = clamp(floor((u - start + t * .5) / (s + t)), 0., n - 1.); g.x = first + from + i + clamp(b.x + u - start - i * (s + t), .002, .998); }
    }
    float px = max(wide.y, wide.x * .4), close = 1. - smoothstep(.075, .12, px), grain = hash(vec3(floor(at / vec2(1.4, .7)), face)) - .5, foot = mix(.72, 1., smoothstep(0., 14., vWall.y));
    vec3 v = normalize(vWall - cameraPosition); vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6), slip = vec2(dot(v.xz, t), v.y) / max(abs(dot(v, fn)), .2);
    bool bricks = wall.g < wall.r * .55; float sooted = wall.a < .3 ? sooty(at + face * vec2(1.7, 2.3)) : 0.; if (wall.a < .3 && wall.r > wall.b * 1.3 && wall.g < .36 && fn.y < .2) {   // brick, from the air a little duller, as wallAbove() does for other houses; walls with next to no windows stand towards the neighbours; tiled roofs (fn.y) keep their color
      vec3 was = wall.rgb; bool few = kind != 3 && (b.y - b.x) * (b.w - b.z) < .156; bricks = bricks || few; if (few || kind == 3 && a.w > -8.) wall.rgb = party(was, sideOf(fn), sooted, few ? .25 : 0., at); else wall.rgb = mix(was, mix(vec3(dot(was, vec3(.3, .59, .11))), was, .82) * (.86 + .14 * fract(float(id_) * .618)), aloft()); if (sill.r > sill.b * 1.3) sill.rgb = wall.rgb * dot(sill.rgb, vec3(1.)) / dot(was, vec3(1.)); }
    float below = vTop * 510., ledges = 1., own = fract(dot(S(2).rgb, vec3(917.3, 573.1, 331.7)) + a.x * 7.13 + b.x * 31.7);   // own: a number from the pattern itself, the same whatever row it stands in
    bool punched = kind < 2 && wall.a < .3 && b.w - b.z < .72 && b.w < .99 && a.w != -1. && (b.y - b.x) * cell.x < 3.4 && more.y > .05;   // windows cut into brick or stone, by hands that nobody looked up
    if (punched && below + at.y > 24. && fn.y < .2) {   // tall old houses are not the same from bottom to top: often two to four floors of pale stone under the brick, and a ledge above those and under the last floors; which have it is made up
      float whim = own, e = max(wide.y * .5, .06), low = more.z + cell.y * (2. + floor(fract(whim * 7.) * 3.)), high = more.z + cell.y * floor(g.y + .5); high += step(.5, abs(floor((below + at.y - high) / cell.y + .5) - 1. - floor(fract(whim * 11.) * 2.99))) * 99.; bool home = cell.y > 3.04;
      if (home && bricks && fract(whim * 5.) < .62) { float base = 1. - smoothstep(-e, e, at.y - low); wall.rgb = mix(wall.rgb, vec3(.40, .365, .31) * (.85 + .3 * whim), base); if (base > .5) bricks = false; if (dot(abs(S(3).rgb - S(2).rgb), vec3(1.)) < .02) sill.rgb = wall.rgb; }
      if (home) ledges = 1. + (whim < .75 ? .16 * inside(low - .12, low + .32, at.y, e) - .34 * inside(low - .95, low - .12, at.y, e) : 0.) + (whim > .3 ? .16 * inside(high - .12, high + .32, at.y, e) - .34 * inside(high - .95, high - .12, at.y, e) : 0.);
    }
    #ifdef CLOSE
    if (close > 0.) {   // from close by, the materials of facade.js: brick if it is red, else blocks of light or dark stone; not on metal
      near = close; if (wall.a < .3) { vec3 skinned = skin(wall.rgb, bricks ? 0 : wall.g > .3 ? 1 : 6, at, wide, face, .010); bend = close * vec3(-fn.z * tilt.x, tilt.y, fn.x * tilt.x); wall.rgb = mix(wall.rgb, skinned * (1. + .2 * (surface(at + face, 7).r - .5)), close); }
    }
    #endif
    vec3 c = wall.rgb * (1. + grain * .05 * (1. - smoothstep(.2, .9, wide.y)));
    c *= ledges; if (wall.a < .3) { float e = max(wide.y * .5, .06); c *= (1. + .45 * sooted) * (1. - .14 * max(1. - below * .1, 0.)) * (1. + .12 * inside(-9., .55, below, e)) * (1. - .36 * inside(.55, 1.6, below, e)); }   // rain and soot on stone, and a ledge at the top of every wall with its shade
    // After dark a crown is lit by floodlights, which show what it is made of, and what is brighter than those is a lamp itself; each window has a lamp of its own, warm or cool, bright or dim, and whole floors are left.
    const vec3 FLOOD = vec3(1., .80, .54); glow = more.w * (1. - uDay); shine = wall.a; lampTone = FLOOD * mix(.06 + 1.25 * c, vec3(1.), smoothstep(.55, .85, more.w)); if (more.w > 1.5) lampTone = vec3(1., .07, .04); if (kind == 3 || fit < .01) return c * foot;   // above 1.5: the red warning lights on towers
    float X = share(g.x, b.x, b.y, aa.x), Y = share(g.y, b.z, b.w, aa.y), pier = a.w > 0. ? share(g.x / a.w + sill.a * .5, 0., sill.a, aa.x / a.w) : 0., sharp = 1. - smoothstep(.3, .85, max(aa.x, aa.y)), who = hash(vec3(floor(g), face)), area = hash(vec3(floor(vec2((g.x + 2. * mod(floor(g.y), 2.)) / 5., g.y)), face + 2.)), tone = mix(hash(vec3(floor(g / vec2(11., 6.)), face)), .5 * (area + who), sharp);   // one pane, a stretch of a floor, and for afar a patch of the front
    float busy_ = fract(float(id_) * .6180); bool real_ = uReal > .5; vec2 each = !real_ ? vec2(9., 7.8) : wide.y > 1.3 ? vec2(18., 7.8) : vec2(11., 3.9), G = at / each, F = fract(G), wideG = wide / vec2(real_ ? 18. : 9., 7.8);   // far off, single lit windows blur together, so light larger patches, as facade.js does: stretches of a floor, further off of two, and more of them in one house than in the next
    float spot_ = hash(vec3(floor(G) + 7.5, face)), lit = mix((real_ ? .05 + .06 * busy_ : .05) * (1. - .40 * uLate), step((real_ ? .84 - .34 * busy_ : .66) + uLate * (.06 + .13 * busy_), spot_) * step(real_ ? .06 : .12, F.x) * step(.18, F.y) * (real_ ? .32 + .74 * fract(spot_ * 57.3) : .5), 1. - smoothstep(.5, 1.4, max(wideG.x, wideG.y)));
    vec2 size = vec2(b.y - b.x, b.w - b.z) * cell; bool same = kind == 0 && dot(abs(S(3).rgb - S(2).rgb), vec3(1.)) < .02, old = kind < 2 && wall.a < .3 && more.y > .05 && size.x > .5 && size.x < 3.4 && size.y > .8 && size.y < 3.3 && b.w - b.z < .72 && b.w < .99, plain = old && same && (cell.y < 3.3 || abs(more.x - .515) < .002); if (plain) kind = 1; shades = .6; downtown = 1.;   // windows in a wall of stone or brick; all others, and those that nearly reach from floor to floor or end right at the next one, are panes of glass from post to post
    float high_ = aloft();
    if (!old && glass.a > .4 && glass.b > glass.r * 1.12 && glass.b >= glass.g) {   // blue glass is rare: most towers are green, grey, bronze, blue-grey or silver, each in its own tint. Which tower has which is made up, from a number of its own.
      float l = dot(glass.rgb, vec3(.3, .59, .11)), t = towerKey * 6.; vec3 hue = t < 1.5 ? vec3(.84, 1.03, .96) : t < 2.7 ? vec3(.97, 1., 1.02) : t < 3.5 ? vec3(1.12, .98, .80) : t < 4.6 ? vec3(.88, .98, 1.10) : t < 5.3 ? vec3(1.14, 1.15, 1.16) : vec3(.74, .94, 1.30);
      glass.rgb = mix(glass.rgb, l * hue * (.82 + .36 * fract(towerKey * 37.)), t < 5.3 ? .86 : .3); glass.rgb = mix(glass.rgb, vec3(dot(glass.rgb, vec3(.3, .59, .11))), .3 * high_); }
    if (!old && glass.a > .4) { float up = high_; glass.rgb *= 1. - .3 * up; up *= smoothstep(.1, .3, wall.a); c *= 1. - .48 * up; sill.rgb *= 1. - .5 * up; }   // from the air one looks down into dark rooms, and the frames look darker too
    float calm_ = old ? 0. : calm(); tone = mix(tone, .5 + .30 * (area - .5) * sharp + .14 * (who - .5), calm_); float odd = step(mix(.86, .97, calm_), who) * sharp; vec3 pane = glass.rgb * max(1. + 2.6 * more.x * (tone - .5), .25) + vec3(.075, .080, .085) * odd * (old ? 1. : 1. - .6 * high_); pane = mix(pane, afar(pane, floor(g), at, face, old ? 1. : 0.), sharp); float hole = X * Y, seen = hole, cloth = .7 * odd;
    if (old && close < 1.) {   // from the air: the sill as a thin light line with its shade, dark runs where rain leaves its two ends, and here and there a piece of wall mended in another shade. Made up
      vec2 f = fract(g) - b.xz; float down = -f.y * cell.y, across = min(abs(f.x), abs(f.x - b.y + b.x)) * cell.x, w = max(wide.x * .6, .05), over = X * step(0., down), dirt = fract(own * 9.7) * step(fract(own * 17.3), .7), one = hash(vec3(floor(g), face + 4.));
      float runs = smoothstep(.20 + w, .02, across) * min(1., .30 / w) * smoothstep(-.05, .10, down) * exp(-max(down, 0.) * .9) * (.35 + .65 * one) * dirt, patch_ = bricks ? step(.955, one) * (fract(one * 211.) < .6 ? -.16 : .14) : 0., thick = min(1., .13 / max(wide.y, .01));
      c *= 1. + sharp * (1. - close) * (patch_ - .42 * runs + over * thick * (.22 * inside(0., .13, down, max(wide.y * .5, .04)) - .30 * inside(.13, .32, down, max(wide.y * .5, .04))));
    }
    if (old) { pane = mix(pane, vec3(.32, .31, .28), .16 * (1. - sharp)); sill.rgb = plain ? c : same ? c * (below < 2.4 * cell.y ? .38 : fract(float(id_) * .618) < .5 ? .44 : fract(float(id_) * .618) < .84 ? .60 : .80) : sill.rgb * (1. - .18 * high_); }   // panels between the floors, darker than the piers, most of all at the top; blocks of flats, which have lower floors, have plain brick there
    if (!old && kind < 2 && sharp > 0. && glass.a > .4 && b.w - b.z > .35 && more.x > .005) {   // behind large panes shades hang at all heights: in flats those of one flat much alike, in offices a stretch of a floor, fewer and fainter. Made up
      bool flats = cell.y < 3.42; float n = flats ? max(floor(6.2 / cell.x + .5), 1.) : max(floor(10. / cell.x + .5), 2.), key = hash(vec3(floor(g.x / n + (flats ? 0. : hash(vec3(floor(g.y), face, 2.2)))), floor(g.y), face + 6.)), own_ = hash(vec3(floor(g), face + 8.)), down = key < (flats ? .26 : .13) && own_ < .88 ? (flats ? .22 + .60 * fract(key * 31.) + .16 * (own_ - .5) : .20 + .40 * fract(key * 31.)) : flats && own_ > .975 ? .9 : 0., y = (fract(g.y) - b.z) / (b.w - b.z);
      cloth = clamp((y - 1. + down) * (b.w - b.z) * .5 / aa.y + .5, 0., 1.) * step(.01, down) * sharp * (1. - close) * (flats ? 1. : .6) * (1. - .35 * calm_); pane = mix(pane, mix(vec3(.27, .265, .25), glass.rgb * 2.2, .4) * (.7 + .6 * fract(key * 7.)), .55 * cloth);
      if (size.x > 1.9) pane *= 1. - .55 * (1. - close) * line((fract(g.x) - (b.x + b.y) * .5) * cell.x, .04, wide.x) * min(1., .08 / wide.x);   // and wide panes are two
    }
    if (kind == 2) {   // a net of triangles; the floors show through it
      float up = g.x + g.y, down = g.x - g.y, w = aa.x + aa.y, net = max(max(share(up, 0., sill.a, w), share(down, 0., sill.a, w)), share(g.y * 2. + sill.a * .5, 0., sill.a, aa.y * 2.)), floors = share(at.y / a.w, b.z, b.w, max(wide.y / a.w, .003));
      shine = mix(glass.a, wall.a, net); { float at_ = lit * floors * (1. - net) * (1. - uDay) * .7; if (at_ > glow) { glow = at_; lampTone = vec3(1., .72, .42); } } return mix(mix(sill.rgb, pane, floors), c, net) * foot;
    }
    if (more.y > 0. && sharp > 0.) {   // the glass lies back in the wall
      vec2 h = g + slip * more.y / cell; if (old) { float down = drawn(floor(g), face), y = (fract(h.y) - b.z) / (b.w - b.z); cloth = max(cloth, clamp((y - 1. + down) * .5 / aa.y + .5, 0., 1.) * step(.01, down) * sharp * mix(1., .35, smoothstep(.45, .72, (b.y - b.x) * (b.w - b.z)))); pane = mix(pane, blindPaint(floor(g), face) * mix(.26, .50, smoothstep(.04, .25, dot(wall.rgb, vec3(.3, .59, .11)))), max(cloth - odd, 0.)); } float Xs = share(h.x, b.x, b.y, aa.x), Ys = share(h.y, b.z, b.w, aa.y);
      if (kind == 1 && !plain) Xs = X; vec3 side = wall.rgb * (Ys < .5 && fract(h.y) > b.w ? .32 : .55); float back = (kind == 0 ? X : hole) * (1. - (kind == 0 ? Xs : Ys * Xs)) * sharp;
      vec3 in0 = kind == 1 ? mix(c, mix(sill.rgb, pane, X), Y) : mix(c, mix(sill.rgb, pane, Y), X); c = mix(mix(in0, side, back), wall.rgb, pier); seen = hole * (1. - back) * (1. - pier);
      float sun = dot(uSunAt, fn); if (sun > .02) {   // and what stands out from it keeps the sun off
        vec2 l = h + clamp(vec2(dot(uSunAt.xz, t), uSunAt.y) / max(sun, .1), -4., 4.) * more.y / cell; float across = share(l.x, b.x, b.y, aa.x), up = share(l.y, b.z, b.w, aa.y); veil = sharp * (1. - pier) * (kind == 0 ? X * (1. - across * mix(1., up, Y)) : hole * (1. - up)); }
    } else { c = kind == 1 ? mix(c, mix(sill.rgb, pane, X), Y) : mix(c, mix(sill.rgb, pane, Y), X); c = mix(c, wall.rgb, pier); seen = hole * (1. - pier); }
    float inner = -1.; vec3 innerTone = vec3(1.);   // how bright a lit window is right here, once one sees into the room
    #ifdef CLOSE
    if (close > 0.) {
      vec2 id = floor(g), w = max(wide * .6, .002), q = (g - id - b.xz) * cell, u = q + slip * more.y; float plate = (1. - hole) * (1. - pier);
      if (old) {
        if ((1. - b.w + b.z) * cell.y > .35 && same) {   // a sill of stone under it
          vec2 turn, spot, lo = vec2(-.07, -.13), hi = vec2(size.x + .07, 0.); float s = jut(q, slip, lo, hi, .07, w, turn, spot); c = mix(c, min(wall.rgb * 1.12 + .02, .8), s * close); tilt = mix(tilt, turn, s); bend = mix(bend, vec3(-fn.z * tilt.x, tilt.y, fn.x * tilt.x), s * close); c *= 1. - .3 * close * (1. - s) * inside(-.07, size.x + .07, q.x, w.x) * inside(-.30, -.12, q.y, .03);
        }
        if (seen > 0.) { float some = fract(float(id_) * .618); sA.w = size.x > 1.75 ? (some < .4 ? 6. : some < .7 ? 8. : 12.) : size.y < size.x * 1.15 ? 12. : some < .72 ? 0. : some < .86 ? 1. : 2.; sE.x = size.x > 1.75 ? (some < .5 ? 1. : 3.) : 0.; lampAlways = 1.;
          vec3 inside_ = window(some < .5 ? 2 : 0, u, size, size.y, w, slip, id, face); c = mix(c, inside_, seen * close); inner = lamp; innerTone = lampTone; lamp = 0.; seen = mix(seen, seen * shine / .8, close); }
      } else if (hole > 0.) {
        vec3 inside_ = office(u, size, w, slip, id, face, pane, mix(wall.rgb, vec3(.25), .35), inner, seen); innerTone = lampTone; c = mix(c, inside_, hole * (1. - pier) * close); lamp = 0.;
      }
      if (wall.a >= .2 && cell.y > 2.4 && cell.y < 6.5) { vec2 d = vec2(line(abs(fract(g.x + .5) - .5) * cell.x, .007, w.x), line(abs(fract(g.y + .5) - .5) * cell.y, .007, w.y)) * min(vec2(1.), .02 / wide); c *= 1. - .5 * close * plate * max(d.x, d.y); }   // joints between plates of metal
    }
    #endif
    veil = max(veil, seen * (old ? (.70 - .50 * cloth) * (1. - close) : .88 * high_ * (1. - .55 * cloth)));   // the sun lights paint, but goes through a pane
    bend *= 1. - hole; warp = max(close, mix(1.2, .2, calm_) * high_ * sharp) * (vec3(who, area, fract(who * 13.)) - .5) * .03; shine = mix(wall.a, glass.a * (old ? .25 + 1.1 * fract(who * 7.3) * sharp + .55 * (1. - sharp) : .55 + .9 * tone), seen); if (uDay < 1.) {
      vec3 key = vec3(floor(g), face); float floor_ = hash(vec3(floor(g.y), face, 4.5)), on = step(!real_ ? floor_ > .93 ? .12 : .60 + .32 * area : old ? floor_ > .97 ? .12 : .62 + .34 * area - .10 * busy_ : floor_ > .93 - .12 * busy_ ? .08 : floor_ < .24 ? .97 : area > .78 - .36 * busy_ ? .16 : .92, hash(key + .5)) * step(uLate * (old || !real_ ? .50 : floor_ > .8 ? .32 : .58), floor_ > .8 && !old && real_ ? hash(vec3(floor(g.y), face, 9.7)) : hash(key + 11.3)), q = !real_ ? hash(key + 2.7) : mix(fract(spot_ * 91.7), hash(key + 2.7), step(.5, sharp)) * (old ? 1. : .86) + (old ? 0. : .14), dim = .16 + .52 * hash(key + 5.1) * hash(key + 8.3) + .10 * step(.93, floor_), at_ = mix(lit * (real_ ? .84 : .62) * smoothstep(.12, .22, seen), on * seen * dim, sharp) * (1. - uDay); if (inner >= 0.) at_ = mix(at_, on * inner * (.5 + .9 * dim) * (1. - uDay), close); if (glass.a < .3 && (a.y < 1.4 || b.w - b.z > (fn.y > .2 ? .83 : .97) && (fn.y > .2 || glass.a < .2))) at_ = 0.;   // no windows: louvres, which are closer together than storeys, dull stripes that run on from floor to floor (ribs, bricks), sheets and tiles of a sloping roof
      vec3 flood = FLOOD * mix(.06 + 1.25 * c, vec3(1.), smoothstep(.55, .85, more.w)); bool home_ = old || !real_ || busy_ < .3; lampTone = at_ > glow ? (home_ ? (q < .58 ? vec3(1., .62, .28) : q < .86 ? vec3(1., .74, .44) : q < .96 ? vec3(1., .88, .68) : vec3(.70, .84, 1.)) : (q < .08 ? vec3(1., .66, .32) : q < .30 ? vec3(1., .80, .54) : q < .78 ? vec3(1., .93, .80) : vec3(.80, .90, 1.))) : flood; if (at_ > glow && inner >= 0.) lampTone = mix(lampTone, innerTone, close); glow = max(glow, at_);
    }
    if (old && by > 0 && a.w > -.5 && cell.y > 2.72 && cell.y < 3.02 && sharp > 0. && below + at.y > 34.) { float whim = fract(own * 5.3 + .11); if (whim < .5) {
      float shadow = 0., sun = dot(uSunAt, fn); vec4 t4 = terraces(raw, cell, more.z, below + at.y, by, S(1).y - S(1).x > .5, whim * 2., slip, sun > .02 ? clamp(vec2(dot(uSunAt.xz, t), uSunAt.y) / max(sun, .1), -4., 4.) : vec2(0., 1.), max(wide * .6, .002), wall.rgb, shadow); t4.a *= sharp; c = mix(c * (1. - .35 * shadow), t4.rgb, t4.a); shine *= 1. - t4.a; glow *= 1. - t4.a; veil = max(veil, shadow * sharp) * (1. - t4.a);
    } }
    return c * foot;
  }`;
