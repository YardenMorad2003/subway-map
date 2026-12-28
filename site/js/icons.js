// Famous buildings, drawn one by one in tools/icons, each with walls of its own.
import * as THREE from 'three';
import { STYLES, WIDE } from './wall-styles.js';

export const OWN = 10;   // the kind of wall that looks its pattern up in the table of styles

/** The table of wall patterns as a texture: a row for each style, six texels of four numbers. tools/icons/kit.py says what they mean. Beside them, from the seventh texel on, those of all other buildings, from wall-styles.js. */
export function table(styles = []) {
  const wide = 6 + WIDE, high = Math.max(styles.length, STYLES.length), v = new Float32Array(wide * high * 4); styles.forEach((s, i) => v.set(s, i * wide * 4)); STYLES.forEach((s, i) => v.set(s.numbers, (i * wide + 6) * 4));
  const t = new THREE.DataTexture(v, wide, high, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t;
}

/** Shader code. Needs facade.js, which has uStyle and share(), and what that needs. `fit` is how much wider a bay is than the style says, so that whole bays fill the wall; 0 is a wall too narrow for windows. */
export const STYLED = `
  vec3 styled(int id, float fit, vec2 at, vec2 wide, float face, vec3 fn) {
    #define S(k) texelFetch(uStyle, ivec2(k, id), 0)
    vec4 a = S(0), b = S(1), wall = S(2), sill = S(3), glass = S(4), more = S(5); int kind = int(a.z + .5); vec2 cell = vec2(a.x * max(fit, .01), a.y), g = vec2(at.x, at.y - more.z) / cell, aa = max(wide / cell, .003);
    float px = max(wide.y, wide.x * .4), close = 1. - smoothstep(.075, .12, px), grain = hash(vec3(floor(at / vec2(1.4, .7)), face)) - .5, foot = mix(.72, 1., smoothstep(0., 14., vWall.y));
    if (close > 0.) {   // from close by, the materials of facade.js: brick if it is red, else blocks of light or dark stone; not on metal
      near = close * smoothstep(.003, .009, px); if (wall.a < .3) { vec3 skinned = skin(wall.rgb, wall.g < wall.r * .55 ? 0 : wall.g > .3 ? 1 : 6, at, wide, face, .010); bend = close * vec3(-fn.z * tilt.x, tilt.y, fn.x * tilt.x); wall.rgb = mix(wall.rgb, skinned * (1. + .2 * (surface(at + face, 7).r - .5)), close); }
    }
    vec3 c = wall.rgb * (1. + grain * .05 * (1. - smoothstep(.2, .9, wide.y)));
    // After dark a crown is lit by floodlights, which show what it is made of, and what is brighter than those is a lamp itself; each window has a lamp of its own, warm or cool, bright or dim, and whole floors are left.
    const vec3 FLOOD = vec3(1., .80, .54); glow = more.w * (1. - uDay); shine = wall.a; lampTone = FLOOD * mix(.06 + 1.25 * c, vec3(1.), smoothstep(.55, .85, more.w)); if (kind == 3 || fit < .01) return c * foot;
    float X = share(g.x, b.x, b.y, aa.x), Y = share(g.y, b.z, b.w, aa.y), pier = a.w > 0. ? share(g.x / a.w + sill.a * .5, 0., sill.a, aa.x / a.w) : 0., sharp = 1. - smoothstep(.3, .85, max(aa.x, aa.y)), who = hash(vec3(floor(g), face)), area = hash(vec3(floor(g / vec2(3., 2.)), face));
    vec2 G = at / vec2(9., 7.8), F = fract(G), wideG = wide / vec2(9., 7.8);   // far off, single lit windows blur together, so light larger patches, as facade.js does
    float lit = mix(.05, step(.66, hash(vec3(floor(G) + 7.5, face))) * step(.12, F.x) * step(.18, F.y) * .5, 1. - smoothstep(.5, 1.4, max(wideG.x, wideG.y)));
    vec3 pane = glass.rgb * (1. + more.x * (mix(area, who, .5 * sharp + .2) - .5)); float hole = X * Y, seen = hole;
    if (kind == 2) {   // a net of triangles; the floors show through it
      float up = g.x + g.y, down = g.x - g.y, w = aa.x + aa.y, net = max(max(share(up, 0., sill.a, w), share(down, 0., sill.a, w)), share(g.y * 2. + sill.a * .5, 0., sill.a, aa.y * 2.)), floors = share(at.y / a.w, b.z, b.w, max(wide.y / a.w, .003));
      shine = mix(glass.a, wall.a, net); { float at_ = lit * floors * (1. - net) * (1. - uDay) * .7; if (at_ > glow) { glow = at_; lampTone = vec3(1., .72, .42); } } return mix(mix(sill.rgb, pane, floors), c, net) * foot;
    }
    if (more.y > 0. && sharp > 0.) {   // the glass lies back in the wall
      vec3 v = normalize(vWall - cameraPosition); vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6), h = g + vec2(dot(v.xz, t), v.y) / max(abs(dot(v, fn)), .25) * more.y / cell; float Xs = share(h.x, b.x, b.y, aa.x), Ys = share(h.y, b.z, b.w, aa.y);
      if (kind == 1) Xs = X; vec3 side = wall.rgb * (Ys < .5 && fract(h.y) > b.w ? .32 : .55); float back = (kind == 0 ? X : hole) * (1. - (kind == 0 ? Xs : Ys * Xs)) * sharp;
      vec3 in0 = kind == 1 ? mix(c, mix(sill.rgb, pane, X), Y) : mix(c, mix(sill.rgb, pane, Y), X); c = mix(mix(in0, side, back), wall.rgb, pier); seen = hole * (1. - back) * (1. - pier);
    } else { c = kind == 1 ? mix(c, mix(sill.rgb, pane, X), Y) : mix(c, mix(sill.rgb, pane, Y), X); c = mix(c, wall.rgb, pier); seen = hole * (1. - pier); }
    if (close > 0. && kind == 0 && wall.a < .3 && more.y > .1 && seen > 0.) {   // a frame, and where the two sashes meet
      vec2 q = (vec2(fract(g.x) - b.x, fract(g.y) - b.z)) * cell, size = vec2(b.y - b.x, b.w - b.z) * cell, w = max(wide * .6, .002); if (size.x < 2. && size.y < 3.2) { float bar = max(1. - inside(.05, size.x - .05, q.x, w.x) * inside(.05, size.y - .05, q.y, w.y), line(q.y - size.y * .5, .025, w.y)) * seen * close; c = mix(c, mix(glass.rgb, vec3(.09, .085, .08), .7), bar); seen *= 1. - bar; }
    }
    bend *= 1. - hole; warp = close * (vec3(who, area, fract(who * 13.)) - .5) * .03; shine = mix(wall.a, glass.a, seen); if (uDay < 1.) {
      vec3 key = vec3(floor(g), face); float floor_ = hash(vec3(floor(g.y), face, 4.5)), on = step(floor_ > .93 ? .12 : .60 + .32 * area, hash(key + .5)), q = hash(key + 2.7), dim = .16 + .52 * hash(key + 5.1) * hash(key + 8.3) + .10 * step(.93, floor_), at_ = mix(lit * .62 * smoothstep(.12, .22, seen), on * seen * dim, sharp) * (1. - uDay);
      vec3 flood = FLOOD * mix(.06 + 1.25 * c, vec3(1.), smoothstep(.55, .85, more.w)); lampTone = at_ > glow ? (q < .52 ? vec3(1., .64, .30) : q < .80 ? vec3(1., .76, .46) : q < .94 ? vec3(1., .90, .72) : vec3(.70, .84, 1.)) : flood; glow = max(glow, at_);
    }
    return c * foot;
  }`;
