// Roofs from close by: gravel, bitumen, silver coating, white membrane and pavers on flat ones, shingles, slate, tiles or metal on sloping ones.
//
// The aerial photo still gives the colour. Close up it is a blur, so it is read once for each sheet of roofing instead of for each pixel: the same light and dark areas, but with edges.
// Which material a roof has is a guess from its kind and brightness; seams, patches, stains and puddles are made up. So is wear(): what one sees of a roof's years from 45 to about 500 m. What stands on roofs is in roof-things.js.

/** Shader code for the walls' material in city.js. Needs photoOfRoof(), surface textures and the names listed in facade.js, and vAxis: the way the building faces, 0 to 1 for a quarter turn. */
/** The wear by itself, for a program that wants no more than that. Needs hash(), vSeed, vKind, vAxis and vWall. */
export const WEAR = `
  float puff(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(vec3(i, 3.)), hash(vec3(i + vec2(1., 0.), 3.)), f.x), mix(hash(vec3(i + vec2(0., 1.), 3.)), hash(vec3(i + 1., 3.)), f.x), f.y); }
  /** How much of a pixel w wide lies within h of a line at 0. */
  float seam(float x, float h, float w) { return clamp((min(x + w * .5, h) - max(x - w * .5, -h)) / w, 0., 1.); }
  float grey(vec3 c) { return dot(c, vec3(.3, .59, .11)); }

  /** Cells of the given size with a value each; their borders are as soft as a pixel is wide, so nothing flickers from afar. */
  float lot(vec2 p, float size, float px, float key) { vec2 u = p / size, i = floor(u - .5), f = u - .5 - i; float e = clamp(px / size, .03, .5); f = smoothstep(.5 - e, .5 + e, f); return mix(mix(hash(vec3(i, key)), hash(vec3(i + vec2(1., 0.), key)), f.x), mix(hash(vec3(i + vec2(0., 1.), key)), hash(vec3(i + 1., key)), f.x), f.y); }
  /** What years leave on a flat roof, to be seen from 45 to about 500 m: fields coated at different times, patches of tar and of silver, laps, rust that ran, rings where water stood, the footprints of machines that are gone. All made up; on average the roof keeps the photo's tone. q: metres along the building, px: metres to a pixel. */
  vec3 wear(vec3 c, vec2 q, float px) {
    /* The lids of drawn buildings come with seed 0 and kind 0 (measured: all of Chelsea's large roofs drew the same lot, silver): so the roofing is drawn with the building's own number too, vTower. */
    /* and one field for each: along() starts anew with every triangle there, which showed as a pale triangle on a tower's roof */ vec2 q0 = vSeed < .001 || vKind > 9.5 ? vec2(0.) : q; float far = 1. - smoothstep(.85, 1.35, px), own = vSeed, lots = mod(floor((vSeed + vTower) * 255. + .5), 255.) / 255., tone = grey(c), pale = smoothstep(.16, .42, tone), w = max(px, .03); q += vec2(own * 37., fract(own * 5.3) * 41.);
    // One roofing for each roof, by chance and by the kind of house: silver paint, tar, gravel, or the pale membrane the photo shows. Pale roofs are drawn towards it, dark ones are left as the photo has them.
    /* From every height, also far up where nothing else of this shows. Shares and tones of the lots by eye (job 242). */
    /* A large roof is laid in fields of about 45 m, each with its own tone and half of them with another roofing: a school, a mall or a hall is not one grey. Counted from the house's first corner, so a roof that stays within 22 m of it keeps one roofing. */
    { float fld = hash(vec3(floor(q0 / vec2(45., 62.) + .5), lots * 91. + 4.)), pick = fract(lots * 83.3 + vKind * .37 + step(.5, fld) * fld * 5.3), goal = (pick < .30 ? (.20 + .09 * fract(lots * 61.7)) : pick < .68 ? (.065 + .055 * fract(lots * 29.1)) : pick < .86 ? .15 : .42) * mix(.8, 1.25, fract(fld * 13.7)); vec3 hue = pick < .30 ? vec3(.97, 1., 1.04) : pick < .68 ? vec3(.97, .99, 1.03) : pick < .86 ? vec3(1.06, 1., .90) : vec3(1.);
      /* Measured since (job 278) on the city's photo of 2016 from straight above: with chance alone the light roofs of Ridgewood came out at 55 of 100 where the photo has 74, in SoHo 58 for 67, and white rows turned grey. So four fifths follow the roof's own tone in the photo, one fifth chance. */ goal = mix(goal, tone * .78, .8); hue = mix(hue, vec3(1.), .5);
      /* A roof of .10 to .15 already shows as pale grey in this exposure (the large roofs of Chelsea), so the pull starts at .05, not .07. */
      float pull = smoothstep(.05, .11, tone) * (pick < .86 ? mix(.74, .96, smoothstep(.22, .5, tone)) : .4);   /* the brightest roofs of the photo (over .4, measured in the shader) stayed pale at three quarters: the paler, the further they are drawn */ c = mix(c, vec3(tone), .45 * pull); c *= mix(vec3(1.), hue * clamp(goal / tone, .06, 1.), pull); tone = grey(c); pale = smoothstep(.16, .42, tone); }
    if (far <= 0.) return c;
    float much = min(1.25, far * (.8 + .5 * pale) * (.7 + .8 * fract(own * 47.7)));
    // Fields and patches.
    float field = lot(q, 7.3 + 4. * fract(own * 3.1), px, own * 13. + 1.), piece = lot(q.yx + 3., 2.9, px, own * 17. + 2.), k = 1. + (field - .5) * .26 + (piece - .5) * .10;
    float tar = smoothstep(.86, .92, piece) * step(.35, field), silver = smoothstep(.09, .05, piece) * (1. - pale * .7);   /* fewer and fainter since job 262: from 300 m the squares read as a chessboard */
    k *= 1. - .34 * tar; k *= 1. + .20 * silver;
    // Laps of the sheets, dark with dirt.
    float broad = 1.9 + fract(own * 9.7), lap = seam((.5 - abs(fract(q.y / broad) - .5)) * broad, .06, w); k *= 1. - .46 * lap * (1. - smoothstep(.25, .6, px)) * (.4 + .6 * field);
    // Grime that lies in the low places, and rings where puddles dried.
    float low = puff(q / 6.1 + own * 9.), fine = puff(q / 1.7 + 3.), pool = low * .75 + fine * .25 - .63, ring = exp(-abs(pool) * 30.) * step(px, .5); k *= 1. - .30 * smoothstep(.02, .22, pool) - .26 * ring; k *= .86 + .26 * puff(q / 23. + 11.);
    // The footprint of a machine that is gone: a paler rectangle with a dark edge.
    vec2 g = vec2(13., 11.), i = floor(q / g), h = q - i * g; if (hash(vec3(i, own * 5. + 21.)) < .22) { vec2 half_ = .7 + 1.3 * vec2(hash(vec3(i, own + 22.)), hash(vec3(i, own + 23.))), at = 2.6 + (g - 5.2) * vec2(hash(vec3(i, own + 24.)), hash(vec3(i, own + 25.))), d = abs(h - at) - half_; float e = max(d.x, d.y); k *= 1. + .16 * (1. - smoothstep(-w, w, e)) - .34 * seam(e, .12, w); }
    c *= mix(1., k * 1.12, much);
    // What is too small to be drawn from this far, painted with its shade: hatches, vents and little machines, now and then a duct or a path of pads. Nearer than about 150 m real shapes stand there instead (roof-things.js). Few of them outside the city (kind 11), where the larger machines are measured (flat-roofs.js).
    float away = distance(vWall, cameraPosition), bits = far * smoothstep(90., 150., away) * (1. - smoothstep(750., 900., away)); if (bits > 0.) {
      float t0 = vAxis * 1.5707963, busy = (vKind > 10.5 ? .3 : vKind > 1.5 && vKind < 3.5 || vKind > 5.5 ? 1.35 : .8) * (.35 + 1.1 * fract(own * 61.7)); vec2 fall = vec2(-.3 * cos(t0) + .55 * sin(t0), -.3 * sin(t0) - .55 * cos(t0));
      vec2 gb = vec2(4.3, 3.7), ib = floor(q / gb), hb = q - ib * gb; float pick = hash(vec3(ib, own * 3. + 31.));
      if (pick < .30 * busy) { vec2 half_ = .35 + .75 * vec2(hash(vec3(ib, own + 32.)), hash(vec3(ib, own + 33.))), at = 1.25 + (gb - 2.5) * vec2(hash(vec3(ib, own + 34.)), hash(vec3(ib, own + 35.))), d = abs(hb - at) - half_, ds = abs(hb - at - fall * (.5 + 2.5 * hash(vec3(ib, own + 37.)))) - half_; float in_ = 1. - smoothstep(-w, w, max(d.x, d.y)), shade = (1. - smoothstep(-w, w, max(ds.x, ds.y))) * (1. - in_); c = mix(c, hash(vec3(ib, own + 36.)) < .45 ? c * .46 : mix(c, vec3(.56, .57, .56), .45 + .35 * pick / (.30 * busy)), in_ * bits); c *= 1. - .42 * shade * bits; }
      vec2 gd = vec2(31., 8.5), id = floor(q / gd), hd = q - id * gd; float line = hash(vec3(id, own * 3. + 41.));
      if (line < .16 * busy) { bool duct = hash(vec3(id, own + 42.)) < .6; float y0 = 1.5 + (gd.y - 3.) * hash(vec3(id, own + 43.)), a = gd.x * .45 * hash(vec3(id, own + 44.)), b = gd.x * (.55 + .45 * hash(vec3(id, own + 45.))), ends = 1. - smoothstep(-w, w, max(a - hd.x, hd.x - b)), half_ = duct ? .30 : .36, in_ = seam(hd.y - y0, half_, w) * ends; if (duct) { c *= 1. - .40 * seam(hd.y - y0 - fall.y * 1.4, half_, w) * ends * (1. - in_) * bits; c = mix(c, mix(c, vec3(.60, .61, .60), .7) * (.92 + .16 * step(.5, fract(hd.x / 2.4))), in_ * bits); } else c = mix(c, c * 1.22 + .02, in_ * bits * step(.12, fract(hd.x / .9))); }
    }

    // Rust runs from where iron stood, down the fall of the roof.
    float run = puff(vec2(q.x / .9, q.y / 6.5) + own * 77.), rust = smoothstep(.70, .86, run) * smoothstep(.45, .7, puff(q / 9. + 31.)); c = mix(c, tone * vec3(.92, .60, .40), rust * .7 * much);
    return c;
  }
`;

export const ROOF = `${WEAR}
  vec4 stuff(vec2 q, float size, int layer, vec2 dx, vec2 dy) { return textureGrad(uSurface, vec3(q / size, float(layer)), dx / size, dy / size); }

  vec3 roof(vec3 dx, vec3 dy, vec3 fn, bool steep) {
    float turn0 = vAxis * 1.5707963; vec2 along = vec2(dot(vBy.xz, vec2(cos(turn0), -sin(turn0))), dot(vBy.xz, vec2(sin(turn0), cos(turn0)))); bool flatly = abs(fn.y) > .985 && vWall.y >= 1.; float px = max(length(dx.xz), length(dy.xz)), close = vWall.y < 1. ? 0. : 1. - smoothstep(.13, .40, px); vec3 raw = vec3(0.); float keen = 0., paler = 1.; if (close < 1. || px > .02) { raw = photoOfRoof(vWall.xz, dx.xz, dy.xz); /* Outside the city outlines lie a metre or so beside their house: grass and leaves on a roof become the roof's own colour. */ if (vKind > 10.5) { vec3 g = vec3(-1., 2., -1.); raw = mix(raw, vPaint, smoothstep(.05, .18, dot(raw, g) / (raw.r + raw.g + raw.b + .01) - max(0., dot(vPaint, g) / (vPaint.r + vPaint.g + vPaint.b + .01)))); } if (vWall.y >= 1.) close = min(close, 1. - crisply * smoothstep(.02, .05, px)); shown = crisply * (1. - close); keen = finely * (1. - smoothstep(.6, 1.2, px)); paler = mix(1., .76, smoothstep(.05, .11, grey(raw))); if (steep) raw = mix(raw, vPaint, .7 - .4 * crisply); if (close <= 0.) { if (!flatly) return raw; vec3 worn_ = wear(vKind > 10.5 ? mix(raw, vPaint, .7) : raw, along, px); return keen > 0. ? mix(worn_, raw * paler, keen) : worn_; } }   /* keen: where the photo shows every hatch, no wear is made up; paler: as wear() does with light roofs */
    float turn = vAxis * 1.5707963, w = max(px * .8, .002), own = vSeed, own2 = fract(vSeed * 7.31), own3 = fract(vSeed * 29.3), low = abs(fn.y); vec2 t = vec2(cos(turn), -sin(turn)), n = vec2(-t.y, t.x), q = vec2(dot(vBy.xz, t), dot(vBy.xz, n)), gx = vec2(dot(dx.xz, t), dot(dx.xz, n)), gy = vec2(dot(dy.xz, t), dot(dy.xz, n)); vec3 c; vec2 tip = vec2(0.); float blur = low > .985 ? 5. : 3.2; vec3 wide = photoOfRoof(vWall.xz, vec2(blur, 0.), vec2(0., blur));
    if (low > .985) {
      float tone = grey(wide); bool office = vKind > 1.5 && vKind < 4.5 || vKind > 7.5;
      // Sheets a metre wide, laid side by side, of uneven length. Each has the photo's colour at its middle.
      if (own2 > .5) { q = q.yx; gx = gx.yx; gy = gy.yx; } float broad = tone > .30 ? 1.9 : .98, row = floor(q.y / broad), long_ = 6.5 + 5. * hash(vec3(row, own * 91., 1.)), s = q.x / long_ + hash(vec3(row, own * 57., 2.)), col = floor(s), one = hash(vec3(row, col, own * 33.)); vec2 mid = vec2((.5 - fract(s)) * long_, (row + .5) * broad - q.y) * .72; if (own2 > .5) mid = mid.yx;
      vec3 sheet = photoOfRoof(vWall.xz + t * mid.x + n * mid.y, vec2(1.1, 0.), vec2(0., 1.1)); c = wide * clamp(pow(max(sheet, .003) / max(wide, .003), vec3(.46)), .5, 1.8); c.g = mix(c.g, min(c.g, (c.r + c.b) * .515), step(wide.g, wide.r * 1.16) * .7);
      float light = grey(c), y = (fract(q.y / broad) - .5) * broad, edge = broad * .5 - abs(y), ends = (.5 - abs(fract(s) - .5)) * long_, fine = 1. - smoothstep(.02, .06, px), blot = puff(q / 3.1) * .6 + puff(q / 1.13 + 7.) * .4, spread = puff(q / 7.7 + own * 40.);
      bool pebbles = own3 < (office ? .5 : .16) && tone > .06 && tone < .42, tiles = !pebbles && office && own3 > .80 && tone > .12;
      if (pebbles) {   // loose gravel: brown or grey, thin in places
        vec4 a = stuff(q, .85, 6, gx, gy), b = stuff(q.yx + 3.7, 2.3, 6, gx.yx, gy.yx); float stone = (a.r - .5) * 1.5 + (b.r - .5) * .7; c = mix(wide, c, .55) * mix(vec3(1.), vec3(1.09, 1., .86), fract(own * 13.)) * (1. + stone * 1.05) * (.86 + .28 * blot); tip += (a.gb - .5) * 2.4 * fine;
        c *= 1. - .30 * smoothstep(.60, .74, puff(q / 2.6 + 19.)) * (.6 + a.r * .5);
      } else if (tiles) {   // concrete pavers on small feet, with open joints
        vec2 g = q / .61, i = floor(g), f = (.5 - abs(g - i - .5)) * .61; float k = hash(vec3(i, own * 11.)), j = max(seam(f.x, .006, w), seam(f.y, .006, w)); c = mix(wide, c, .35) * (.90 + .20 * k) * (1. + (stuff(q + k * 5., 2.4, 3, gx, gy).r - .5) * .55) * (.90 + .2 * blot); c *= 1. - .62 * j;
      } else {
        // The darker it is, the more it is bare bitumen with its mineral grains; brighter ones have a silver or white coat, worn off in places.
        float coat = smoothstep(.07, .20, light), white = smoothstep(.34, .50, tone); vec4 grit = stuff(q, .55, 6, gx, gy), brush = stuff(vec2(q.y, q.x) , 5.2, 7, gx.yx, gy.yx), rub = stuff(q, 2.7, 4, gx, gy);
        vec3 bare = min(c * .72, vec3(.10)) * (1. + (grit.r - .5) * 1.1) * (.9 + .25 * one), silver = c * 1.10 * (1. + (brush.r - .5) * .34 * (1. - white)) * (1. + (rub.r - .5) * .5) * (.93 + .14 * one);
        float worn = smoothstep(.60, .74, blot * .75 + brush.r * .25 + (one - .5) * .16 + (1. - white) * .035) * (1. - white * .85); c = mix(bare, silver, coat * (1. - .72 * worn)); tip += (grit.gb - .5) * mix(1.3, .25, coat) * fine;
        // Seams: the edge of the upper sheet, with tar squeezed out along it.
        float wander = .012 + .035 * puff(vec2(q.x * 2.3, row)) * (1. - white), lap = seam(edge, wander, w) + seam(ends, wander, w); c = mix(c, mix(vec3(.035), c * .72, white), clamp(lap, 0., 1.) * (.35 + .5 * step(.35, one)) * (1. - .35 * coat)); tip.y += .5 * (smoothstep(.10, 0., edge) * sign(y)) * fine * (1. - .5 * white);
        // Repairs: a square of new felt, or a brush of tar.
        vec2 g = vec2(6.7, 5.3), i = floor(q / g), h = q - i * g, half_ = vec2(.35 + 1.2 * hash(vec3(i, own * 5. + 1.)), .3 + .5 * hash(vec3(i, own * 5. + 2.))), at = half_ + .2 + (g - 2. * half_ - .4) * vec2(hash(vec3(i, own * 5. + 3.)), hash(vec3(i, own * 5. + 4.)));
        if (hash(vec3(i, own * 5. + 5.)) < .30 - .15 * white) { vec2 d = abs(h - at) - half_; float e = max(d.x, d.y) + (blot - .5) * .10, in_ = 1. - smoothstep(-w * .5, w * .5, e), kind = hash(vec3(i, own * 5. + 6.)); vec3 felt = kind < .5 ? vec3(.045, .046, .050) : c * (kind < .8 ? 1.32 : .66); c = mix(c, felt * (1. + (grit.r - .5) * .7), in_ * .82); c *= 1. - .4 * seam(e, .02, w); }
      }
      // Where water stands after rain: a pale floor with a dark rim, and now and then the water itself.
      float pool = spread * .72 + blot * .28 - .66, rim = exp(-abs(pool) * 42.); if (!pebbles && !tiles) { float in_ = smoothstep(0., .03, pool); c *= 1. - .30 * rim; c = mix(c, c * .80 + vec3(.018, .016, .012), in_ * .8); if (own > .84) { float water = smoothstep(.115, .13, pool); c *= 1. - .40 * water; shine = .15 * water * close; tip *= 1. - water; } }
      c *= .90 + .20 * puff(q / 19. + 5.);
      if (wide.g > wide.r * 1.16 && wide.g > wide.b * 1.25) c *= (1. + (stuff(q, 1.3, 6, gx, gy).r - .5) * .9);   // planted roofs
      if (own2 > .5) tip = tip.yx;
      bend = (vec3(t.x, 0., t.y) * tip.x + vec3(n.x, 0., n.y) * tip.y) * .55 * close;
    } else {
      // Down the slope runs along one of the building's two directions: taking that, not the measured slope, keeps the courses still.
      bool first = abs(dot(fn.xz, t)) > abs(dot(fn.xz, n)); vec2 p = first ? q.yx : q; float down = first ? dot(fn.xz, t) : dot(fn.xz, n); if (fn.y < 0.) down = -down; if (down < 0.) p.y = -p.y; vec2 px2 = first ? vec2(gx.y, gy.y) : vec2(gx.x, gy.x), py2 = first ? vec2(gx.x, gy.x) : vec2(gx.y, gy.y); float wx = max(length(px2), .002), wy = max(length(py2), .002);
      if (steep) wide = mix(wide, vPaint, .7); float tone = grey(wide); bool copper = wide.g > wide.r * 1.13 && wide.g > wide.b * 1.02 && vKind != 5. && tone > .1; if (!copper) wide.g = mix(wide.g, min(wide.g, (wide.r + wide.b) * .515), .7); bool metal = !copper && (vKind == 6. || vKind == 3. || vKind == 8.) ; c = wide * (.90 + .20 * puff(p / 4.3 + own * 30.));
      vec4 grit = stuff(p, .7, 6, vec2(wx, 0.), vec2(0., wy));
      if (copper || metal) {   // standing seams
        float r = p.x / .46, x = (fract(r) - .5) * .46, one = hash(vec3(floor(r), own * 7., 1.)), e = .23 - abs(x); c *= (.93 + .14 * one) * (1. + (stuff(p, 3.1, 7, vec2(wx, 0.), vec2(0., wy)).r - .5) * .55); c *= 1. - .5 * seam(e, .014, wx); tip.x = -sign(x) * smoothstep(.05, 0., e) * 1.6 * clamp(.05 / wx, 0., 1.);
      } else {
        bool slate = own2 > .86 && vKind != 5., clay = !slate && wide.r > wide.g * 1.45 && own3 < .6; float course = slate ? .21 : clay ? .30 : .127, tab = slate ? .27 : clay ? .24 : .305, r = floor(p.y / course), x = p.x / tab + (slate ? .5 * mod(r, 2.) : clay ? 0. : hash(vec3(r, own * 3., 9.))), i = floor(x), f = fract(p.y / course), a = hash(vec3(i, r, own * 17.)), b = hash(vec3(floor(x / 3.), r, own * 19.)); float show = clamp(1.6 - wy / course * 1.7, 0., 1.), show2 = clamp(1.5 - wx / tab * 1.5, 0., 1.);
        c *= 1. + ((a - .5) * (slate ? .42 : .30) + (b - .5) * .18) * show * show2 + (grit.r - .5) * .55; c *= 1. - .48 * show * (1. - smoothstep(0., clay ? .30 : .20, f)); c *= 1. - .36 * show * seam((.5 - abs(fract(x) - .5)) * tab, slate ? .005 : .004 + .004 * b, wx) * step(.12, f); tip.y = .22 * show; if (clay) { float k = (fract(x) - .5) * 2.; tip.x = k * 1.3 * show2; c *= 1. - .35 * show2 * k * k * k * k; }
        c *= 1. - .22 * smoothstep(.55, .8, puff(vec2(p.x / .55, p.y / 5.)));   // streaks down the slope
      }
      vec2 a1 = first ? n : t, a2 = (first ? t : n) * sign(down); bend = (vec3(a1.x, 0., a1.y) * tip.x + vec3(a2.x, 0., a2.y) * tip.y) * close;
    }
    if (flatly) { vec3 bare_ = raw; if (vKind > 10.5) { c = mix(c, vPaint, .7); raw = mix(raw, vPaint, .7); } c = wear(c, along, px); if (close < 1.) raw = keen > 0. ? mix(wear(raw, along, px), bare_ * paler, keen) : wear(raw, along, px); }
    return close < 1. ? mix(raw, c, close) : c;
  }`;
