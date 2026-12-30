// Windows from close by: frames, sashes and bars with some thickness, blinds and curtains, and what the glass reflects. Shader code for facade.js, which says where each window is.
//
// All of it is made up to fit the kind of building; which windows are in pairs, how they are divided and what hangs in them comes from the building's own number.

export const WINDOWS = `
  float towerKey = 0.;   // a number of its own for each drawn building, 0 to 1
  float downtown = 0.;   // 1 for the towers of icons.js: they mirror stone and glass, not brick houses
  float rounded = 0.; float roundHere(vec3 p); vec3 around(vec3 p, vec3 r, float blur);   // how far a pane shows the real surroundings (light.js)
  vec3 reflected(vec3 r, float rough); uniform vec3 uSunTint, uSkyTint;   // see light.js and sky.js
  /** 0 on the street, 1 for somebody who looks down on the houses. */
  float aloft() { return smoothstep(50., 150., cameraPosition.y) * uReal; }
  /** 1 where a tower is seen from the air and further off: there its panes look nearly alike, in soft bands. */
  float calm() { return aloft() * smoothstep(130., 280., distance(vWall, cameraPosition)); }
  /** 1 for the towers of the far skyline. They are seen from the side, so what stands in their glass is the city round about them, clear for kilometres, and hardly any sky. */
  float distant() { return smoothstep(350., 1300., distance(vWall, cameraPosition)) * uReal; }
  /** How high above the horizon the houses behind stand in the glass, or the sky would end at one height on all towers. Made up. */
  // By day glass is mostly mirror (city.js). Sharp-edged patches of roofs in it, and panes tilted as much as they were for paint, looked like torn paper: so roofs and clouds change softly (soft2), and city.js keeps a fifth of each pane's tilt.
  float soft2(vec2 q, float k) { vec2 i = floor(q), f = fract(q); f = f * f * (3. - 2. * f); return mix(mix(hash(vec3(i, k)), hash(vec3(i + vec2(1., 0.), k)), f.x), mix(hash(vec3(i + vec2(0., 1.), k)), hash(vec3(i + 1., k)), f.x), f.y); }   // chance that changes softly from place to place
  float rimTone = .5;   // how light the house is that outline() found: 0 dark glass or shade, 1 pale stone in the sun
  float outline(vec3 r) {
    float rim = -1.; vec2 way = normalize(r.xz + vec2(1e-4));
    for (int k = 0; k < 2; k++) { float d = k == 0 ? 420. : 1300.; vec2 there = vWall.xz + way * d; float t = dot(there, vec2(-way.y, way.x)) / (k == 0 ? 34. : 58.), h = hash(vec3(floor(t), floor(dot(there, way) / 400.), 7. + float(k))); float top = (22. + 190. * h * h * h - vWall.y) / d; if (top > rim) { rim = top; rimTone = fract(h * 37.7); } }
    return max(rim, 0.);
  }
  /** What glass reflects to somebody up in the air: the lower houses round about, dark where they are near and between their streets, hazy where they are far, and only then the sky. So towers get lighter toward their tops. */
  vec3 overlooked(vec3 r) {
    float far_ = max(vWall.y - 25., 0.) / max(-r.y, .03); vec2 q = (vWall.xz + r.xz * far_) / vec2(31., 23.); float calmly = uDay * uReal, roof = mix(.65 * hash(vec3(floor(q), 4.)) + .35 * hash(vec3(floor(q * vec2(3., 4.)), 9.)), .30 + .40 * soft2(q * .6, 4.) + .16 * soft2(q * 1.9, 9.), calmly); vec3 low = vec3(.034, .035, .038) + vec3(.095, .092, .089) * roof * mix(roof * roof, .42, calm());   // roofs and walls in the sun, and the dark between them
    float off = distant(), rim = outline(r);
    // The houses that stand in the glass, by day: pale where the sun is on the side one sees in the mirror, dark glass and shade between them; above them the sky as it is that way, paler at the horizon, with a few clouds. Made up, as outline() is.
    vec2 way = normalize(r.xz + vec2(1e-4)); float sunny = .45 + .55 * smoothstep(-.2, .6, dot(-way, uSunAt.xz)); vec3 walls_ = mix(vec3(.050, .052, .058), vec3(.40, .37, .32), rimTone * rimTone) * sunny;
    vec3 below = mix(mix(low, uHaze * .50, 1. - exp(-far_ / mix(1500., 8000., off))), walls_, smoothstep(-.16, -.01, r.y) * step(.001, rim));
    float up = max(r.y - rim * .5, 0.); vec3 sky_ = mix(uHaze * 1.04, uSkyTop, 1. - exp(-up * 2.8)); { vec2 q = way * (1.5 / (r.y + .25)) + vWall.xz * .0011; float n = soft2(q, 61.); sky_ = mix(sky_, uHaze * 1.10 + .03 * uDay, .50 * smoothstep(.50, .86, n) * smoothstep(.02, .18, r.y)); }
    return mix(below, sky_, smoothstep(-.006 - .03 * off, .012 + .07 * off, r.y - rim)) * mix(.05, 1., uDay);
  }
  /** What glass on a wall reflects in a direction: the surroundings from light.js, moved up or down as they look from this height, and close by the houses across the street, 20 m away, in the same colours and the same light as in open-sky.js, so that windows and cars mirror one street. */
  vec3 mirrored(vec3 r) {
    rounded = roundHere(vWall); if (rounded > .995) return around(vWall, r, 0.);   // what really stands there, see mirror.js; the rest of this function is made up, for where that picture is missing
    float high_ = max(aloft(), distant()); if (high_ > .99) return mix(overlooked(r), around(vWall, r, 0.), rounded);
    float across = max(abs(dot(r, facing)), .1), rise = vWall.y + r.y / across * 20.; vec3 c = reflected(vec3(r.x, clamp((rise - cameraPosition.y) / 20. * across, -1., 3.), r.z), 0.); float day = mix(.05, 1., uDay);
    { float far_ = smoothstep(120., 350., distance(vWall, cameraPosition)) * uReal; if (far_ > 0. && r.y > -.02) { float rim = outline(r); c = mix(c, uHaze * .40 * mix(.05, 1., uDay), far_ * smoothstep(.006, -.006, r.y - rim) * smoothstep(0., .01, rim)); } }
    if (near > 0.) {   // the houses across the street, 20 m away
      vec2 t = vec2(-facing.z, facing.x); float x = dot(vBy.xz, t) + vSeed * 60. + dot(r.xz, t) / across * 20., y = rise, home = floor(x / 9.), a = hash(vec3(home, 3., 5.)), b = hash(vec3(home, 7., 2.));
      vec3 wall = (b < .45 ? mix(vec3(.30, .19, .14), vec3(.25, .30, .34), downtown) : b < .8 ? vec3(.48, .42, .33) : vec3(.34)) * (.8 + .4 * a) * (uSkyTint * (.32 + .010 * clamp(y, 0., 20.)) + uSunTint * max(-dot(uSunAt, facing), 0.) * smoothstep(3., 18., y) * 1.5); vec2 g = fract(vec2(x / 2.6, y / 3.4)); float pane = inside(.3, .7, g.x, .06) * inside(.25, .8, g.y, .05) * step(.8, y);
      wall = mix(wall, mix(vec3(.05), uHaze * .5, smoothstep(6., 22., y)), pane * .8) * (1. + .5 * inside(.17, .25, g.y, .03)); wall *= 1. - .55 * smoothstep(9., 1., y + 3. * sin(x * .9) + 2. * sin(x * 2.3 + 1.));   // darker low down, where trees and cars stand
      vec3 open_ = reflected(vec3(r.x, max(r.y, .32), r.z), 0.); c = mix(c, mix(mix(vec3(.10, .10, .105) * day, wall, smoothstep(-.4, .1, y)), open_, smoothstep(-.3, .3, y - 10. - 16. * a * a)), near * smoothstep(.10, .25, across));
    }
    if (high_ > 0.) c = mix(c, overlooked(r), high_); return rounded > 0. ? mix(c, around(vWall, r, 0.), rounded) : c;
  }
  /** The paint of a building's window frames. */
  vec3 framePaint() {
    float f = fract(vSeed * 13.7), a = fract(vSeed * 97.3);
    if (sE.x < .5) return f < .34 ? vec3(.70, .69, .65) : f < .48 ? vec3(.56, .51, .41) : f < .72 ? vec3(.030, .029, .028) : f < .80 ? vec3(.03, .07, .05) : f < .90 ? vec3(.11, .06, .04) : vec3(.29, .30, .29);
    if (sE.x < 1.5) return a < .55 ? vec3(.030, .029, .028) : a < .8 ? vec3(.055, .036, .028) : vec3(.026, .050, .040); if (sE.x < 2.5) return vec3(.74, .74, .72); if (sE.x < 3.5) return a < .6 ? vec3(.44, .45, .45) : vec3(.30, .31, .32); if (sE.x < 4.5) return vec3(.060, .050, .043) * (.7 + .6 * a);
    if (sE.x < 5.5) return a < .5 ? vec3(.08, .13, .11) : a < .75 ? vec3(.15, .055, .035) : vec3(.27, .25, .20); return a < .4 ? vec3(.70, .69, .65) : a < .7 ? vec3(.56, .51, .41) : vec3(.030, .055, .042);
  }
  /** How a window of this size is divided: units side by side, or a wide one between two narrow ones (split: how wide those are), whether two sashes slide in each, and the panes in each sash. */
  void sashes(vec2 size, out float units, out float split, out bool two, out vec2 parts) {
    float s = sA.w; split = 0.; parts = vec2(1.); two = s < 3.5 || s > 8.5 && s < 10.5; units = size.x > 2.35 ? 3. : size.x > 1.6 ? 2. : 1.;
    if (s < .5) return; if (s < 1.5) parts.x = 2.; else if (s < 2.5) parts = vec2(3., 2.); else if (s < 3.5) parts = vec2(4., 1.); else if (s < 4.5) { units = max(1., floor(size.x / .62 + .5)); parts = vec2(2., max(2., floor(size.y / .42 + .5))); } else if (s < 5.5) { units = max(1., floor(size.x / 1.7 + .3)); parts = max(vec2(2.), floor(size / vec2(units, 1.) / vec2(.5, .42) + .5)); }
    else if (s < 6.5) units = size.x > 2.5 ? 3. : 2.; else if (s < 7.5) split = .21; else if (s < 8.5) units = max(1., floor(size.x / 1.35 + .5)); else if (s < 9.5) parts = vec2(3., 3.); else if (s < 10.5) parts.y = 2.; else if (s < 11.5) split = .24; else units = size.x > 2.4 ? 2. : 1.;
    if (units > 1.5 && s > .5 && s < 2.5) parts.x = 2.; if (split > 0.) units = 1.;
  }
  /** How far a blind is drawn down in a window, 0 to 1. The same number near and far, so that nothing changes as one comes closer. */
  float shades = 1., lampAlways = 0.;   // for icons.js: fewer blinds; every window lit, because it says by itself which are
  float drawn(vec2 id, float face) { float b = hash(vec3(id, face + 23.)); return shades * (b < .40 ? 0. : b < .86 ? .10 + .62 * fract(b * 9.) : 1.); }
  /** Windows from the air by day, 130 m away and more, fainter in the far haze: no two panes alike (job 281). id: which window, at: metres along the wall and up, wall: 1 for windows cut into a wall, 0 for a front of glass. In walls some panes are dark rooms, some show the sky or a sunny neighbour, more of them in one part of the front than in another; on glass whole floors and stretches of floors differ. All made up; how wide the tones spread was compared with free photographs taken from a drone and a plane. */
  float paneTone = 1.;   // how light this pane's mirror image is beside its neighbours'; city.js multiplies by it
  vec3 afar(vec3 pane, vec2 id, vec2 at, float face, float wall) {
    float away = distance(vWall, cameraPosition), there = aloft() * uDay * smoothstep(130., 280., away) * (1. - .35 * smoothstep(700., 1700., away)); if (there <= 0.) return pane;
    float one = hash(vec3(id, face + 41.)), two = hash(vec3(id, face + 43.)), part = soft2(at / vec2(15., 19.) + face * 3.7, 47.);
    if (wall > .5) { vec3 c = pane * (.45 + 1.1 * one); float sky_ = smoothstep(.30, .80, .60 * part + .55 * two); c = mix(c, vec3(.165, .180, .198) * (.55 + .9 * one), .85 * sky_ * step(.26, one)); c = mix(c, vec3(.36, .345, .31), .7 * step(.93, two)); return mix(pane, c, there); }   // some panes mirror the sky, some a dark house, a few have a pale shade down
    float floor_ = hash(vec3(id.y, face, 49.)), run = hash(vec3(floor((id.x + 5. * floor(floor_ * 7.)) / 6.), id.y, face + 45.)), k = (.30 + 1.35 * run) * (.72 + .56 * one) * (.60 + .85 * part);
    paneTone = mix(1., clamp(.70 + .34 * k, .70, 1.36), there);
    vec3 c = pane * k; c = mix(c, vec3(.21, .21, .205) * (.6 + .7 * run), .40 * step(.90, floor_) + .34 * step(.86, run) * step(two, .8) * step(floor_, .90));   // a floor or a stretch of one with its shades down
    return mix(pane, c, there);
  }
  vec3 blindPaint(vec2 id, float face) { float a = fract(hash(vec3(id, face + 11.)) * 7.3); return a < .62 ? vec3(.80, .79, .74) : a < .80 ? vec3(.70, .62, .46) : a < .92 ? vec3(.46, .47, .47) : vec3(.30, .22, .15); }

  /** A window: frame, sashes, blinds or curtains, and the room behind. u is a place on it, from 0 to size; "top" is its height right here, less under an arch. */
  vec3 window(int k, vec2 u, vec2 size, float top, vec2 w, vec2 slip, vec2 id, float face) {
    float a = hash(vec3(id, face + 11.)), b = hash(vec3(id, face + 23.)), on = max(lampAlways, step(.70, hash(vec3(id + .5, face)))), px = max(w.x, w.y); vec3 paint = framed;
    // Units side by side with a post between them, sashes above each other, bars across and up in each.
    float X = u.x / size.x, l = 0., r = 1., units, split; bool two, steel = sA.w > 4.5 && sA.w < 5.5; vec2 parts; sashes(size, units, split, two, parts); if (split > 0.) { l = X < split ? 0. : X < 1. - split ? split : 1. - split; r = l <= 0. ? split : l < .5 ? 1. - split : 1.; two = sA.w < 7.5 && (l <= 0. || r >= 1.); } else { l = clamp(floor(X * units), 0., units - 1.) / units; r = l + 1. / units; }
    float meet = size.y * (sA.w < .5 && fract(vSeed * 41.9) > .8 ? .64 : .5); bool low = two && u.y < meet; if (low && sA.w > 2.5 && sA.w < 3.5) parts = vec2(1.); vec2 q = u + slip * (low ? .045 : 0.), lo = vec2(l * size.x, two && !low ? meet - .02 : 0.), hi = vec2(r * size.x, low ? meet + .02 : top), rim = steel || sA.w > 3.5 && sA.w < 4.5 ? vec2(.032) : two ? vec2(.075, .06) : vec2(.05);
    vec2 e = min(q - lo, hi - q), e2 = min(q + slip * .04 - lo, hi - q - slip * .04), g = (hi - lo) / parts, d = abs(fract((q - lo) / g + .5) - .5) * g; float thin = steel ? .013 : .010;
    float edge = 1. - smoothstep(rim.x - w.x, rim.x + w.x, e.x) * smoothstep(rim.y - w.y, rim.y + w.y, e.y), side = 1. - smoothstep(rim.x - w.x, rim.x + w.x, e2.x) * smoothstep(rim.y - w.y, rim.y + w.y, e2.y);
    vec2 bar2 = (1. - smoothstep(vec2(thin) - w, vec2(thin) + w, d)) * min(vec2(1.), thin * 1.6 / w) * step(1.5, parts); float bars = max(bar2.x, bar2.y), frame = max(edge, bars);
    vec2 pane = floor((q - lo) / g) + (low ? 7. : 0.) + floor(l * 9.); vec3 c; float level;
    // Behind the glass: a blind drawn part of the way, curtains, or neither.
    float part = k == 6 ? 0. : drawn(id, face); vec2 h = u + slip * .10; float cloth = smoothstep(-w.y, w.y, h.y - size.y * (1. - part)) * step(.01, part), open_ = .08 + .27 * fract(a * 31.), curtain = k == 6 || k == 2 || a > .36 ? 0. : 1. - inside(size.x * open_, size.x * (1. - open_), h.x + .03 * sin(h.y * 3.), w.x + .01);
    if (px < .07) { vec4 room_ = room(h, size, slip, vec3(id, face), k == 6 ? 7. : 4., .8); c = room_.rgb; level = room_.w; } else { c = vec3(.45, .40, .33); level = .5; }
    vec3 shade_ = blindPaint(id, face), lace = a < .24 ? vec3(.76, .75, .71) : a < .30 ? vec3(.40, .33, .22) : vec3(.22, .10, .08); float slats = step(.45, fract(b * 57.));
    { float hb = fract(vSeed * 17.9), hv = fract(vSeed * 23.1); if (fract(a * 3.7) < .62) shade_ = hb < .42 ? vec3(.80, .79, .74) : hb < .62 ? vec3(.72, .66, .52) : hb < .78 ? vec3(.52, .54, .56) : hb < .9 ? vec3(.66, .52, .44) : vec3(.34, .40, .36); if (hv < .30) slats = 1.; else if (hv > .72) slats = 0.; if (a >= .30) lace = hb < .33 ? lace : hb < .66 ? vec3(.09, .13, .19) : vec3(.21, .17, .08); }   // the habit of a house (job 203): most of its blinds are of one cloth, all slatted in one house and none in another, heavy curtains of one colour
    c = mix(c, lace * (.80 + .20 * sin(h.x * 46. + 3. * sin(h.x * 11.)) * (1. - smoothstep(.01, .04, w.x))), curtain); c = mix(c, shade_ * (1. - .22 * slats * step(.6, fract(h.y / .05)) * (1. - smoothstep(.008, .022, w.y))) * (1. - .35 * line(h.y - size.y * (1. - part) - .015, .015, w.y) * min(1., .02 / w.y)), cloth); level = mix(mix(level, .42, curtain), .48, cloth);
    vec2 from = (h / size - vec2(.25 + .5 * fract(b * 7.), .30 + .45 * fract(b * 11.))) * vec2(1., size.y / size.x); float glow_ = (.42 + .68 * fract(a * 13.)) * (.50 + .62 * clamp(1. - 1.15 * dot(from, from), 0., 1.));   // lit windows differ (job 203): each has its own strength, and is brightest where its lamp stands
    light(c, on * level * 1.5 * glow_ * (1. - frame), fract(a * 7. + b), k == 2 && vTop > 0. && vWall.y > 25. || k == 8 && sF.z < 1.);
    c *= mix(.025 + .06 * a, mix(.46, .60, fract(a * 5.)), max(curtain * .8, cloth)) * (1. - .45 * smoothstep(.40, 0., top - u.y) - .25 * smoothstep(.12, 0., u.x)); if (low) c *= 1. - .45 * inside(meet - .12, meet + .02, u.y, w.y + .02);   // the upper sash shades the lower one
    // What people do with a window (job 203), made up, by the window's own numbers and the habit of the house: an air conditioner in the lower sash with pleated panels beside it, a lower sash pushed up, plants on the sill inside.
    float bare = 0., h1 = hash(vec3(id, face + 31.)), h2 = hash(vec3(id, face + 37.)), habit = fract(vSeed * 71.3), fineness = clamp(.02 / px, 0., 1.); bool home = k < 3 || k == 4 || k == 5;
    if (home && two && size.x > .72 && size.x < 1.7 && l <= 0. && h1 < (k == 2 ? .06 : .09) + .20 * habit) {
      float cx = size.x / units * .5, half_ = min(.31, cx - .09), band = inside(.045, .43, u.y, w.y) * inside(.05, size.x / units - .05, u.x, w.x), box = inside(cx - half_, cx + half_, u.x, w.x), louvre = step(.5, fract(u.y / .024)) * step(u.y, .30) * fineness;
      vec3 unit = (h2 < .6 ? vec3(.52, .50, .45) : vec3(.36, .36, .35)) * (1. - .38 * louvre) * (1. - .3 * line(u.y - .32, .008, w.y)) * (.75 + .25 * inside(cx - half_ + .02, cx + half_ - .02, u.x, w.x)), pleat = vec3(.62, .61, .56) * (.86 + .14 * step(.5, fract(u.x / .022)) * fineness);
      c = mix(c, mix(pleat, unit, box), band); c = mix(c, paint * .8, line(u.y - .455, .025, w.y) * inside(.05, size.x / units - .05, u.x, w.x)); bare = max(band, bare); lamp *= 1. - band;
    } else if (home && two && h1 > .90) {
      float up = .10 + .32 * fract(h1 * 17.), gap = inside(.04, up, u.y, w.y) * (1. - edge); c = mix(c, c * .55, gap); c = mix(c, paint * .85, line(u.y - up - .025, .025, w.y) * (1. - edge)); bare = max(bare, gap);
    } else if (home && h2 < .13 && px < .05) {
      float x0 = size.x * (.12 + .5 * fract(h2 * 61.)), t = (h.x - x0) / .42, leaf = inside(0., 1., t, w.x / .42) * step(h.y, .07 + (.13 + .2 * fract(h2 * 23.)) * (.55 + .45 * sin(t * 19. + h2 * 50.)) * (1. - (2. * t - 1.) * (2. * t - 1.)));
      c = mix(c, vec3(.055, .11, .035) * (.6 + .8 * fract(sin(h.x * 91.) * 7. + h.y * 13.)), leaf * (1. - cloth)); c = mix(c, vec3(.30, .14, .08), inside(x0 + .12, x0 + .30, h.x, w.x) * step(h.y, .07) * (1. - cloth));
    }
    vec3 wood = paint * (.66 + .34 * smoothstep(.0, .06, min(e.x, e.y))) * (1. - .25 * step(edge, bars) * step(edge, .5)); c = mix(c, paint * .42, side * (1. - frame)); c = mix(c, wood, frame);
    if (fract(vSeed * 29.3) < .24 && two && home) c = mix(c, vec3(.47, .48, .49), .85 * max(line(min(e.x, e.y) - .011, .009, px), line(u.y - meet - .05, .012, w.y) * step(e.x, 1e3) * (1. - edge)));   // storm windows: a second frame of bare aluminium before the old one
    if (home && fract(vSeed * 53.7) < .20 && h2 > .3 && u.y < .64) { float bars_ = max(line((fract(u.x / .115) - .5) * .115, .007, w.x), max(line(u.y - .06, .011, w.y), line(u.y - .58, .011, w.y))) * step(u.y, .60) * fineness; c = mix(c, vec3(.022, .022, .024), bars_); bare = max(bare, bars_); }   // window guards
    warp = (vec3(hash(vec3(id + pane * .37, face + 1.)), hash(vec3(id + pane * .53, face + 2.)), hash(vec3(id - pane * .71, face + 4.))) - .5) * (k == 6 ? .030 : .045) + vec3(sin(u.y * 5.1 + a * 40.), sin(u.x * 6.3 + b * 40.), sin(u.y * 4.3 + b * 40.)) * (k == 4 || k == 8 ? .0015 : .003); shine = .80 * (1. - frame) * (1. - side) * (1. - bare); return c;
  }`;
