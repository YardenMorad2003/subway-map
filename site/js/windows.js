// Windows from close by: frames, sashes and bars with some thickness, blinds and curtains, and what the glass reflects. Shader code for facade.js, which says where each window is.
//
// All of it is made up to fit the kind of building; which windows are in pairs, how they are divided and what hangs in them comes from the building's own number.

export const WINDOWS = `
  vec3 reflected(vec3 r, float rough); uniform vec3 uSunTint, uSkyTint;   // see light.js and sky.js
  /** What glass on a wall reflects in a direction: the surroundings from light.js, moved up or down as they look from this height, and close by the houses across the street, 20 m away, in the same colours and the same light as in open-sky.js, so that windows and cars mirror one street. */
  vec3 mirrored(vec3 r) {
    float across = max(abs(dot(r, facing)), .1), rise = vWall.y + r.y / across * 20.; vec3 c = reflected(vec3(r.x, clamp((rise - cameraPosition.y) / 20. * across, -1., 3.), r.z), 0.); float day = mix(.05, 1., uDay);
    if (near > 0.) {   // the houses across the street, 20 m away
      vec2 t = vec2(-facing.z, facing.x); float x = dot(vBy.xz, t) + vSeed * 60. + dot(r.xz, t) / across * 20., y = rise, home = floor(x / 9.), a = hash(vec3(home, 3., 5.)), b = hash(vec3(home, 7., 2.));
      vec3 wall = (b < .45 ? vec3(.30, .19, .14) : b < .8 ? vec3(.48, .42, .33) : vec3(.34)) * (.8 + .4 * a) * (uSkyTint * (.32 + .010 * clamp(y, 0., 20.)) + uSunTint * max(-dot(uSunAt, facing), 0.) * smoothstep(3., 18., y) * 1.5); vec2 g = fract(vec2(x / 2.6, y / 3.4)); float pane = inside(.3, .7, g.x, .06) * inside(.25, .8, g.y, .05) * step(.8, y);
      wall = mix(wall, mix(vec3(.05), uHaze * .5, smoothstep(6., 22., y)), pane * .8) * (1. + .5 * inside(.17, .25, g.y, .03)); wall *= 1. - .55 * smoothstep(9., 1., y + 3. * sin(x * .9) + 2. * sin(x * 2.3 + 1.));   // darker low down, where trees and cars stand
      vec3 open_ = reflected(vec3(r.x, max(r.y, .32), r.z), 0.); c = mix(c, mix(mix(vec3(.10, .10, .105) * day, wall, smoothstep(-.4, .1, y)), open_, smoothstep(-.3, .3, y - 10. - 16. * a * a)), near * smoothstep(.10, .25, across));
    }
    return c;
  }
  /** The paint of a building's window frames. */
  vec3 framePaint(int k) {
    float f = fract(vSeed * 13.7);
    if (k == 3 || k == 8) return f < .5 ? vec3(.30, .31, .32) : vec3(.06, .055, .05); if (k == 6) return f < .6 ? vec3(.08, .11, .10) : vec3(.27, .24, .19); if (k == 4) return f < .55 ? vec3(.44, .45, .45) : f < .75 ? vec3(.06, .05, .045) : vec3(.66, .66, .64); if (k == 5) return vec3(.74);
    return f < .34 ? vec3(.70, .69, .65) : f < .48 ? vec3(.56, .51, .41) : f < .72 ? vec3(.030, .029, .028) : f < .80 ? vec3(.03, .07, .05) : f < .90 ? vec3(.11, .06, .04) : vec3(.29, .30, .29);
  }
  /** How far a blind is drawn down in a window, 0 to 1. The same number near and far, so that nothing changes as one comes closer. */
  float drawn(vec2 id, float face) { float b = hash(vec3(id, face + 23.)); return b < .40 ? 0. : b < .86 ? .10 + .62 * fract(b * 9.) : 1.; }
  vec3 blindPaint(vec2 id, float face) { float a = fract(hash(vec3(id, face + 11.)) * 7.3); return a < .62 ? vec3(.80, .79, .74) : a < .80 ? vec3(.70, .62, .46) : a < .92 ? vec3(.46, .47, .47) : vec3(.30, .22, .15); }

  /** A window: frame, sashes, blinds or curtains, and the room behind. u is a place on it, from 0 to size; "top" is its height right here, less under an arch. */
  vec3 window(int k, vec2 u, vec2 size, float top, vec2 w, vec2 slip, vec2 id, float face) {
    float a = hash(vec3(id, face + 11.)), b = hash(vec3(id, face + 23.)), on = step(.70, hash(vec3(id + .5, face))), own = fract(vSeed * 41.9), px = max(w.x, w.y); vec3 paint = framePaint(k);
    // Units side by side with a post between them, sashes above each other, bars across and up in each.
    float X = u.x / size.x, l = 0., r = 1.; if (k != 6) { if (size.x > 2.3) { l = X < .27 ? 0. : X < .73 ? .27 : .73; r = l < .1 ? .27 : l < .5 ? .73 : 1.; } else if (size.x > 1.55) { l = .5 * step(.5, X); r = l + .5; } }
    bool two = k != 4 && k != 6 && k != 8; vec2 parts = k == 6 ? max(vec2(2.), floor(size / vec2(.5, .42) + .5)) : k == 0 || k == 1 || k == 5 ? own < .45 ? vec2(1.) : own < .72 ? vec2(2., 1.) : vec2(3., 2.) : vec2(1.); if (r - l < .99) parts.x = min(parts.x, 2.);
    float meet = size.y * (k == 2 && own > .6 ? .70 : .5); bool low = two && u.y < meet; vec2 q = u + slip * (low ? .045 : 0.), lo = vec2(l * size.x, two && !low ? meet - .02 : 0.), hi = vec2(r * size.x, low ? meet + .02 : top), rim = k == 6 ? vec2(.035) : k == 4 || k == 8 ? vec2(.05) : vec2(.075, .06);
    vec2 e = min(q - lo, hi - q), e2 = min(q + slip * .04 - lo, hi - q - slip * .04), g = (hi - lo) / parts, d = abs(fract((q - lo) / g + .5) - .5) * g; float thin = k == 6 ? .013 : .010;
    float edge = 1. - smoothstep(rim.x - w.x, rim.x + w.x, e.x) * smoothstep(rim.y - w.y, rim.y + w.y, e.y), side = 1. - smoothstep(rim.x - w.x, rim.x + w.x, e2.x) * smoothstep(rim.y - w.y, rim.y + w.y, e2.y);
    vec2 bar2 = (1. - smoothstep(vec2(thin) - w, vec2(thin) + w, d)) * min(vec2(1.), thin * 1.6 / w) * step(1.5, parts); float bars = max(bar2.x, bar2.y), frame = max(edge, bars);
    vec2 pane = floor((q - lo) / g) + (low ? 7. : 0.) + floor(l * 9.); vec3 c; float level;
    // Behind the glass: a blind drawn part of the way, curtains, or neither.
    float part = k == 6 ? 0. : drawn(id, face); vec2 h = u + slip * .10; float cloth = smoothstep(-w.y, w.y, h.y - size.y * (1. - part)) * step(.01, part), open_ = .08 + .27 * fract(a * 31.), curtain = k == 6 || k == 2 || a > .36 ? 0. : 1. - inside(size.x * open_, size.x * (1. - open_), h.x + .03 * sin(h.y * 3.), w.x + .01);
    if (px < .07) { vec4 room_ = room(h, size, slip, vec3(id, face), k == 6 ? 7. : 4., .8); c = room_.rgb; level = room_.w; } else { c = vec3(.45, .40, .33); level = .5; }
    vec3 shade_ = blindPaint(id, face), lace = a < .24 ? vec3(.76, .75, .71) : a < .30 ? vec3(.40, .33, .22) : vec3(.22, .10, .08); float slats = step(.45, fract(b * 57.));
    c = mix(c, lace * (.80 + .20 * sin(h.x * 46. + 3. * sin(h.x * 11.)) * (1. - smoothstep(.01, .04, w.x))), curtain); c = mix(c, shade_ * (1. - .22 * slats * step(.6, fract(h.y / .05)) * (1. - smoothstep(.008, .022, w.y))) * (1. - .35 * line(h.y - size.y * (1. - part) - .015, .015, w.y) * min(1., .02 / w.y)), cloth); level = mix(mix(level, .42, curtain), .48, cloth);
    light(c, on * level * 1.5 * (1. - frame), fract(a * 7. + b), k == 2 && vTop > 0. && vWall.y > 25. || k == 8);
    c *= mix(.025 + .06 * a, mix(.46, .60, fract(a * 5.)), max(curtain * .8, cloth)) * (1. - .45 * smoothstep(.40, 0., top - u.y) - .25 * smoothstep(.12, 0., u.x)); if (low) c *= 1. - .45 * inside(meet - .12, meet + .02, u.y, w.y + .02);   // the upper sash shades the lower one
    vec3 wood = paint * (.66 + .34 * smoothstep(.0, .06, min(e.x, e.y))) * (1. - .25 * step(edge, bars) * step(edge, .5)); c = mix(c, paint * .42, side * (1. - frame)); c = mix(c, wood, frame);
    warp = (vec3(hash(vec3(id + pane * .37, face + 1.)), hash(vec3(id + pane * .53, face + 2.)), hash(vec3(id - pane * .71, face + 4.))) - .5) * (k == 6 ? .030 : .045) + vec3(sin(u.y * 5.1 + a * 40.), sin(u.x * 6.3 + b * 40.), sin(u.y * 4.3 + b * 40.)) * (k == 4 || k == 8 ? .0015 : .003); shine = .80 * (1. - frame) * (1. - side); return c;
  }`;
