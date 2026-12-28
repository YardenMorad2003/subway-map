// How walls look close up, by kind of building. The kinds are those of tools/photo/looks.py.
//
// Nothing here is a photo of the real wall. In the city its colour was read from slanted aerial photos where they show it (tools/walls), and shops are only drawn on buildings that have some; windows are drawn to fit the kind.

/** Shader code. Needs vPaint, vKind, vSeed, vFront (0 not on a street, 1 high up over one, 2 on a street, 4 with shops, .5 a side wall between neighbours), vWall, vTop, uDay, uHaze, hash(), glow and shine. */
export const FACADE = `
  //                         bay, floor (m)    window: left, right          bottom, top              0 brick 1 row house 2 stone 3 glass 4 post-war slab 5 house 6 works 7 cast iron 8 panels (9: no windows)
  const vec2 GRID[9] = vec2[9](vec2(2.7, 3.1), vec2(2.05, 3.4), vec2(2.3, 3.7), vec2(1.6, 3.9), vec2(3.7, 2.85), vec2(3.3, 2.9), vec2(4.6, 4.4), vec2(1.75, 4.1), vec2(2.9, 3.2));
  const vec4 PANE[9] = vec4[9](vec4(.29, .71, .28, .80), vec4(.27, .73, .22, .82), vec4(.30, .70, .22, .82), vec4(.05, .95, .24, .97), vec4(.16, .84, .36, .84), vec4(.33, .66, .34, .78), vec4(.16, .84, .42, .84), vec4(.17, .83, .16, .86), vec4(.10, .90, .16, .90));
  const float DEEP[9] = float[9](.24, .24, .30, .05, .14, .10, .20, .34, .09);   // how far windows lie back in the wall, m
  float inside(float a, float b, float x, float w) { return smoothstep(a - w, a + w, x) - smoothstep(b - w, b + w, x); }
  /** What glass and water reflect in a direction. */
  vec3 mirrored(vec3 r) { vec3 up = mix(uHaze, vec3(.17, .36, .66), 1. - exp(-max(r.y, 0.) * 2.4)), low = vec3(.17, .17, .165); return mix(vec3(.01, .014, .024), mix(low, up, smoothstep(-.12, .06, r.y)), uDay); }
  /** A fire escape hanging a metre in front of the wall: platforms, railings and stairs. g counts windows and floors, cell is the size of one. */
  float escape(vec2 g, vec2 cell, vec2 aa) {
    float bay = mod(floor(g.x), 5.), x = (g.x - 5. * floor(g.x / 5.) - 1.) / 2.; if (bay < 1. || bay > 2.) return 0.;
    float y = fract(g.y), w = max(aa.y, .012), floorLine = inside(.10, .15, y, w), rail = inside(.40, .425, y, w), bars = inside(.15, .40, y, w) * mix(.22, 1. - smoothstep(.14, .2, abs(fract(g.x * cell.x / .16) - .5)), 1. - smoothstep(.2, .6, aa.x * cell.x / .16));
    float way = mod(floor(g.y), 2.) < 1. ? x : 1. - x, stair = 1. - smoothstep(.035, .035 + w * 1.5, abs(way * .9 + .1 - fract(y - .12)));
    return clamp(max(max(floorLine, rail), max(bars * .8, stair * .85)), 0., 1.);
  }
  vec3 facade(vec2 at, vec2 wide, float face, vec3 fn) {
    if (vKind > 8.5) return vPaint * (vPaint.r > vPaint.b * 1.2 ? 1. : .86 + .14 * smoothstep(.1, .3, fract(at.x / .9)) * (1. - smoothstep(.2, .6, wide.x)));   // machine rooms and tanks; ribs on the metal ones
    int k = int(clamp(vKind, 0., 8.)); vec2 cell = GRID[k] * (.93 + .14 * vSeed), g = at / cell, f = fract(g), aa = wide / cell; vec4 p = PANE[k]; float fine = max(aa.x, aa.y);
    float sharp = 1. - smoothstep(.30, .85, fine), high = vWall.y / max(vTop, .02), below = high - vWall.y;   // height of the building; metres down from its top
    vec3 wall = mix(vec3(dot(vPaint, vec3(.3, .59, .11))), vPaint, k == 3 ? 1. : .72) * (k == 3 ? 1. : 1.22); float grain = hash(vec3(floor(at / vec2(.9, .45)), face)) - .5, blotch = hash(vec3(floor(at / vec2(7., 9.)), face + 3.)) - .5;
    wall *= 1. + (grain * .10 * (1. - smoothstep(.2, .9, wide.y)) + blotch * .05) * (k == 3 ? .3 : 1.);
    if (k == 5) wall *= 1. - .10 * step(.8, fract(vWall.y / .28)) * (1. - smoothstep(.05, .2, wide.y));      // siding
    float shop = step(3.5, vFront), base = shop * (1. - step(4.6, vWall.y));
    float w = clamp(fine * .6, .012, .25), pane = inside(p.x, p.y, f.x, w) * inside(p.z, p.w, f.y, w), all = (p.y - p.x) * (p.w - p.z);
    float roofline = k == 3 || k == 8 ? .4 : .9, body = step(roofline, below) * step(k == 5 ? .6 : 1., vWall.y); pane *= body; if (below > high * .999) body = 0.;
    float who = hash(vec3(floor(g), face + vSeed * 91.)); vec3 pan = mix(vec3(.030, .040, .052), vec3(.16, .17, .17), who * who * .7);   // blinds and dark rooms
    float area = hash(vec3(floor(g / vec2(4., 3.)), face)); if (k == 3) pan = mix(vPaint * .34, vPaint * .80, .25 + .35 * who + .3 * area);
    vec3 trim = k == 0 || k == 1 || k == 7 ? mix(wall, vec3(.60, .55, .47), .38) : k == 5 ? vec3(.80) : k == 3 ? vPaint * .55 : wall * .82;
    float frame = k == 5 ? inside(p.x - .05, p.y + .05, f.x, w) * inside(p.z - .05, p.w + .06, f.y, w) : k == 3 ? 1. - inside(.03, .97, f.x, w) : inside(p.x - .05, p.y + .05, f.x, w) * (inside(p.w, p.w + .07, f.y, w) + inside(p.z - .05, p.z, f.y, w));
    if (k == 5 && hash(vec3(floor(g), face)) < .25) { pane = 0.; frame = 0.; }                             // not every bay of a house has a window
    float bare = 0.; if ((k == 0 || k == 1 || k == 7) && vFront > .4 && vFront < .6 && high < 32. && hash(vec3(floor(g.x), face, vSeed)) > .16) { bare = 1.; pane = 0.; frame = 0.; }   // most side walls between neighbours have few windows
    float iron = 0., ironShade = 0.;
    if (sharp > 0. && bare < .5) {   // what depth does: the sides of the opening show, and the pane moves behind them
      vec3 v = normalize(vWall - cameraPosition); vec2 t = normalize(vec2(-fn.z, fn.x) + 1e-6); float into = max(abs(dot(v, fn)), .22); vec2 slip = vec2(dot(v.xz, t), v.y) / into, h = f + slip * DEEP[k] / cell;
      float seen = inside(p.x, p.y, h.x, w) * inside(p.z, p.w, h.y, w); vec3 side = wall * (h.y < p.z ? .95 : h.y > p.w ? .34 : .55);
      if (k != 3 && k != 8) pan = mix(pan, trim * .8, inside(-.018, .018, h.y - mix(p.z, p.w, .52), max(aa.y * .7, .006)) * (1. - smoothstep(.02, .08, aa.y)));   // where the two sashes meet
      if (k == 0 && hash(vec3(floor(g), face + 5.)) < .10) pan = mix(pan, vec3(.34, .34, .33), inside(p.z, p.z + .13, h.y, w) * inside(p.x + .05, p.y - .05, h.x, w));     // air conditioner
      pan *= mix(.55, 1., smoothstep(0., .13, p.w - h.y)); pan = mix(side, pan, seen);
      if ((k == 0 || k == 1) && high > 12.5 && high < 25. && vFront > 1.5 && vSeed > .3 && hash(vec3(face, vSeed, 7.)) < .55 && vWall.y > 4.6 && below > 1.4) { iron = escape((at - slip * .9) / cell, cell, aa); ironShade = escape((at - vec2(.45, -.6)) / cell, cell, aa * 2.); }
    }
    vec3 near = mix(mix(wall, trim, clamp(frame, 0., 1.) * body * (k == 3 ? .8 : 1.)), pan, pane), away = k == 3 ? vPaint * (.42 + .26 * area) * (1. - .22 * inside(-.02, .24, f.y, aa.y) * (1. - smoothstep(.5, 1.6, aa.y))) : mix(wall, vec3(.07, .08, .09), all * body * (vFront > .4 && vFront < .6 && k < 2 && high < 32. ? .12 : .62) * mix(1., .75 + .5 * inside(p.z, p.w, f.y, max(aa.y, .02)) , 1. - smoothstep(.4, 1.3, aa.y)));
    near = mix(near * (1. - .3 * ironShade), vec3(.035, .036, .04), iron); vec3 c = mix(away, near, sharp); shine = (k == 3 ? .85 : .5) * mix(all * body * (k == 3 ? 1. : .35), pane * (1. - iron), sharp);
    if (k == 4 && vSeed > .45) c *= 1. - .22 * inside(.0, .10, f.y, w) * sharp;                             // balcony and floor edges
    if (base > 0.) { float bay = fract(at.x / 5.2), glassy = inside(.06, .94, bay, .02) * inside(.5, 3.3, vWall.y, .1), sign = inside(3.4, 4.4, vWall.y, .08); vec3 tone = mix(wall * .6, (vec3(hash(vec3(floor(at.x / 5.2), face, 1.)), hash(vec3(floor(at.x / 5.2), face, 2.)), hash(vec3(floor(at.x / 5.2), face, 3.))) * .6 + .25) * vec3(.42, .30, .26), .5); float s = 1. - smoothstep(.12, .5, wide.x / 5.2); c = mix(c, mix(mix(wall * .7, vec3(.05, .055, .06), glassy), tone, sign), s); shine = mix(shine, glassy * .4, s); }
    if (k != 3 && k != 8 && k != 5) c = mix(c, trim, .75 * (1. - smoothstep(.75, .85 + wide.y, below)) * step(5., high)) * (1. - .38 * inside(.80, 1.25, below, .05 + wide.y * .5) * step(5., high));            // cornice, and the shade under it
    return c * mix(.70, 1., smoothstep(0., min(14., high * .6 + 1.), vWall.y));                             // less sky reaches the foot of a wall
  }
  /** Lit windows after dark. */
  void lights(vec2 at, vec2 wide, float face) {
    vec2 g = at / vec2(3.4, 3.7), f = fract(g), aa = wide / vec2(3.4, 3.7); float sharp = 1. - smoothstep(.35, .9, max(aa.x, aa.y)), pane = step(.22, f.x) * step(f.x, .78) * step(.28, f.y) * step(f.y, .8) * step(3., vWall.y);
    float on = step(.70, hash(vec3(floor(g) + .5, face)));
    // Far off, single windows blur together, so light larger patches instead.
    vec2 G = g / vec2(5., 4.), F = fract(G), AA = aa / vec2(5., 4.); float soft = 1. - smoothstep(.5, 1.4, max(AA.x, AA.y));
    float patchOn = step(.66, hash(vec3(floor(G) + 7.5, face))) * step(.12, F.x) * step(.18, F.y) * .55;
    glow = mix(mix(.05, patchOn, soft), on * pane, sharp) * (1. - uDay);
  }`;
