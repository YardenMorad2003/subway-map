// Stone, brick and plaster from close by, and what each building chose of them: its trim, the shade of its brick, where its windows lie. Shader code for facade.js; walls-same.js has the same sums for shapes that sit on the walls.
export const MASONRY = `
  // The building's style, a row of wall-styles.js: A bay, floor, depth of the windows, sash; B the window in its bay; C rhythm, how much it shifts, arch, which floors have it; D lintel, sill, corner stones, courses; E frames, panels between floors, piers, top of the wall;
  // F height of the top floor, floors of stone, balcony, fire escape; G trim, glass, rough stone, no high stoop.
  vec4 sA, sB, sC, sD, sE, sF, sG;
  /** One of two or three choices, see choice() in wall-styles.js. */
  float choice(float v, float a) { float b = floor(fract(v) * 16. + .001), c = floor(fract(v * 16.) * 16. + .01); return c > 0. && a > .72 ? c - 1. : b > 0. && a > .45 ? b - 1. : floor(v); }
  void style(int k) {
    int id = START[k] + int(vStyle + .5); sA = texelFetch(uStyle, ivec2(6, id), 0); sB = texelFetch(uStyle, ivec2(7, id), 0); sC = texelFetch(uStyle, ivec2(8, id), 0); sD = texelFetch(uStyle, ivec2(9, id), 0); sE = texelFetch(uStyle, ivec2(10, id), 0); sF = texelFetch(uStyle, ivec2(11, id), 0); sG = texelFetch(uStyle, ivec2(12, id), 0);
    float a = fract(vSeed * 61.7); sA.w = choice(sA.w, fract(vSeed * 23.3)); sD.x = choice(sD.x, a); sD.w = choice(sD.w, fract(vSeed * 47.9)); sE.x = choice(sE.x, fract(vSeed * 13.7)); sE.w = choice(sE.w, fract(vSeed * 31.1)); sG.x = choice(sG.x, a);
    if (vFront < .9 && k != 3 && k != 4 && k != 6 && k != 8) { if (sC.x != 3.) sC.x = 0.; sC.zw = vec2(min(sC.z, .14), 0.); sD = vec4(k == 5 ? sD.x : sC.z > 0. ? 4. : 1., min(sD.y, .05), 0., 0.); sE.yzw = vec3(1., 0., 0.); sF = vec4(0.); }   // back walls and those between houses are plainer
  }
  bool has(float bits, float one) { return mod(floor(bits / one + .01), 2.) > .5; }
  float tall = 0.; float faced = 0.; vec2 storeys = vec2(0.);   // tall: the building's height, rounded; faced: the stone in front of this spot: 1 the building's trim, 2 brownstone; and foundation() for the whole building
  bool brownstone(int k) { return k == 1 && vPaint.g / max(vPaint.r, .001) > .33 && dot(vPaint, vec3(.3, .59, .11)) < .2; }
  /** Neighbours were built of different brick. This only shifts the colour a building already has (it was read from photos): redder, browner, darker, never from dark to light. */
  vec3 ownShade(vec3 wall, int k) {
    float a = fract(vSeed * 17.3), b = fract(vSeed * 71.9), warm = smoothstep(1.25, 1.7, vPaint.r / max(vPaint.g, .01)) * (k < 2 || k == 6 ? 1. : k == 4 ? .5 : 0.); vec3 t = a < .22 ? vec3(1.02, .92, .92) : a < .40 ? vec3(.82, .98, 1.06) : a < .58 ? vec3(.66, .70, .80) : a < .74 ? vec3(1.02, 1.10, 1.02) : a < .88 ? vec3(.74, .88, 1.) : vec3(.90, .76, .78);
    if (brownstone(k)) t = vec3(.80, .92, 1.);
    return wall * mix(vec3(1.), t * (.86 + .28 * b), warm) * mix(1., .93 + .14 * b, 1. - warm);
  }
  /** Is this the back wall of a house in a row? Rows have the numbers 4, 12, 20 ... (rows.js). Their backs are of one common brick and unpainted, but for one house in six, which keeps its own chance. */
  bool rowed() { return vFront < .4 && mod(floor(vSeed * 255. + .5), 8.) == 4. && fract(vHouse * 91.3) > .16; }
  /** Backs, and side walls between neighbours: a pale front goes round no corner, behind it comes plain brick, brown, buff or grey, now and then painted. y: how high up, 0 to 1. */
  vec3 common_(vec3 wall, int k, float y) {
    float a = fract((rowed() ? .37 : vHouse) * 41.3 + vSeed * 3.1), b = fract(vSeed * 91.7), l = dot(wall, vec3(.3, .59, .11)); vec3 t = a < .30 ? vec3(.285, .190, .130) : a < .56 ? vec3(.345, .270, .195) : a < .74 ? vec3(.225, .180, .148) : a < .88 ? vec3(.255, .135, .095) : vec3(.42, .39, .345);
    wall = mix(wall * vec3(.86, .88, .88), t * (.70 + .32 * b), smoothstep(.20, .31, l) * (k == 4 ? .25 : vFront > .4 ? .94 : .80)); return vFront > .4 && b < .45 && y < .25 + b ? wall * (a < .5 ? 1.22 : .80) : wall;   // where a lower neighbour once stood
  }
  /** Chance for one of the four sides of a house. The bounds lie slantwise to the streets of Manhattan, so that no wall is on one. */
  float sideOf(vec3 fn) { if (rowed()) return .5 + .5 * fract(vSeed * 57.7); return hash(vec3(vHouse * 251. + .5, step(0., dot(fn.xz, vec2(1.36, -.39))) + 2. * step(0., dot(fn.xz, vec2(.39, 1.36))) + 3.5, 7.)); }
  /** Blank brick walls towards the neighbours, also those of drawn buildings: common brick is duller than that of a front, pinkish, brown or grey from house to house, now and then as red as new, and about one wall in four was painted, which has worn off in places: white, grey, red, brown, cream or pink, as often as the city's landmark reports name these colours for painted fronts. who: sideOf(); n: sooty() there; q: the place on it; least: from which chance on it stays brick. */
  vec3 party(vec3 wall, float who, float n, float least, vec2 q) {
    float a = fract(who * 37.7), b = fract(who * 173.3), l = dot(wall, vec3(.3, .59, .11)), up = floor(q.y / 4.3), cell = hash(vec3(floor(q.x / 5.7 + .37 * up), up, who * 99.)), mended = (cell < .10 ? .86 : cell > .92 ? 1.13 : 1.) * (1. + .10 * (fract(cell * 57.) - .5));   // here and there a piece in newer brick or an older coat
    if (who < least && wall.r < wall.b * 1.7) a = a < .62 ? a : .9;   // nobody paints a stone tower red
    if (who < least) return mix(a < .40 ? vec3(.47, .46, .43) : a < .62 ? vec3(.30, .305, .30) : a < .77 ? vec3(.235, .082, .060) : a < .86 ? vec3(.155, .088, .060) : a < .96 ? vec3(.47, .405, .28) : vec3(.40, .26, .225), wall, .08 + .30 * smoothstep(-.02, .18, n + .06 * b)) * (.84 + .24 * b) * mended;
    vec3 dull = mix(vec3(l), wall, .34 + .56 * b * b) * (a < .34 ? vec3(1.02, .97, .98) : a < .60 ? vec3(.96, .98, .92) : a < .82 ? vec3(.78, .81, .85) : vec3(1.14, 1.11, 1.07)); return mix(wall, dull * (.80 + .28 * b) * mended, smoothstep(1.15, 1.5, wall.r / max(wall.b, .004)));
  }
  /** What sills, lintels, courses and cornices are made of: brownstone, limestone, cast stone, or painted; the style may say which. */
  vec3 trimOf(int k, vec3 wall) {
    float f = fract(vSeed * 37.7), light_ = dot(vPaint, vec3(.3, .59, .11)); if (k == 5) return vec3(.60); if (k == 3) return vPaint * .55;
    if (sG.x > 1.5 && sG.x < 2.5) return light_ > .28 ? wall * 1.12 : f < .5 ? vec3(.42, .385, .33) : vec3(.36, .335, .29); if (sG.x > .5 && sG.x < 1.5 || k == 2 || k == 6 || k == 8) return wall * (f < .5 ? .86 : 1.06); if (k == 7) return mix(wall, vec3(.44, .405, .345), .38);
    if (brownstone(k)) return wall * vec3(1.05, 1.03, 1.02); if (sG.x > 2.5) return vec3(.25, .155, .11) * (.8 + .5 * f);
    if (light_ > .24) return f < .5 ? wall * 1.08 : f < .8 ? vec3(.42, .385, .33) : vec3(.28, .257, .226);
    return f < .30 ? vec3(.25, .155, .11) : f < .56 ? vec3(.37, .34, .285) : f < .74 ? vec3(.44, .40, .335) : f < .88 ? vec3(.28, .268, .245) : wall * .80;
  }
  /** Where the window lies in its bay: as the style says, a little different from house to house. i counts bays from one end, n is how many there are, y the floor. */
  vec4 pane(float i, float n, float y, float last) {
    vec4 p = sB; float d = sC.y, e = (fract(vSeed * 43.1) - .5) * .07; if (p.y - p.x < .85) p.xy += vec2(-e, e); if (p.w < .9) p.w += (fract(vSeed * 57.7) - .5) * .06; if (sF.x > .5 && last > 2.5 && y > last - 1.5) p.w -= .13 * sF.x;
    if (n < 2.5 || sC.x < .5) return p; float j = min(i, n - 1. - i), one = i < n * .5 ? 1. : -1., off = abs(i - (n - 1.) * .5); vec2 wide = vec2(-d, d);
    if (sC.x < 1.5) { if (off > .2) p.xy += one * (mod(j, 2.) < .5 ? d : -d); }
    else if (sC.x < 2.5) p.xy += d * (1. - mod(i, 3.));
    else if (sC.x < 3.5) { float q = hash(vec3(j, floor(vSeed * 255. + .5), 5.)); if (q < .22) { p.xy = vec2(.39, .61); p.z += .15; } else if (q > .58) p.xy += wide; }
    else if (sC.x < 4.5) { if (j < .5) p.xy += wide; }
    else if (sC.x < 5.5) { if (mod(j, 2.) > .5) p.xy -= wide; }
    else if (sC.x < 6.5) { if (off < .7) p.xy += wide; }
    else if (i < .5) p.x = 0.; else if (i > n - 1.5) p.y = 1.;
    return p;
  }
  /** Which bays have a balcony. */
  bool balcony(float i, float n) { float s = fract(vSeed * 83.1), j = min(i, n - 1. - i); return n < 2.5 ? i > n - 1.5 : s < .4 ? mod(i, 3.) > .5 && mod(i, 3.) < 1.5 : s < .7 ? j < .5 || j > 2.5 && mod(j, 3.) < .5 : mod(i, 2.) > .5; }
  /** How many floors above the ground are of stone (x), and how many at the top (y). */
  vec2 foundation(float high, float last, float shop) {
    if (sF.y == 0. || high < 11. || sF.y < 0. && high < 19. || vFront < .9) return vec2(0.); float low = sF.y > 0. ? sF.y : high > 45. ? 3. : high > 28. ? 2. : 1.;
    return vec2(vFront > 1.5 ? max(low - shop * (sF.y > 0. || high > 28. ? 1. : 0.), 0.) : 0., sF.y < 0. && last > 6.5 && fract(vSeed * 29.9) > .5 ? (high > 40. ? 2. : 1.) : 0.);
  }
  vec3 trimmed(vec3 wall, vec3 trim) { return dot(trim, vec3(.33)) > dot(wall, vec3(.33)) * 1.15 ? mix(trim, wall, .15) : mix(wall, vec3(.38, .35, .295), dot(wall, vec3(.33)) < .22 ? .75 : .15); }
  /** Less light under a ledge: d metres below it, one that sticks out by "far". */
  float under(float d, float far) { return step(0., d) * exp(-max(d, 0.) / far); }
  /** Windows in threes between wide piers: these buildings need a number of bays that three goes into. */
  bool threes() { return sC.x > 1.5 && sC.x < 2.5; }

  /** The wall's own surface: grain, joints and relief of its material. "cut" is how deep the joints between blocks of stone are. */
  vec3 skin(vec3 wall, int m, vec2 at, vec2 wide, float face, float cut) {
    vec2 w = max(wide * .6, .002); float px = max(wide.x * .5, wide.y); vec4 s = surface(at, m); vec3 c = wall; vec2 rough = (s.gb - .5) * 2.;
    if (m == 0) {   // bricks; in many walls every sixth row shows their short ends
      float row = floor(at.y / .067), along = at.x / .21 - .5 * mod(row, 2.), ends = step(.5, fract(vSeed * 3.3)) * step(mod(row, 6.), .5), id = floor(along * (1. + ends)), a = hash(vec3(id, row, face)), fine = 1. - smoothstep(.018, .045, px), age = fract(vSeed * 5.7); vec3 joint = age > .8 ? wall * .50 : age < .25 ? wall * .85 : mix(wall, vec3(.42, .39, .34), .6), brick = max((wall - .17 * joint) / .83, wall * .6);
      float burnt = step(.90, a), even = 1. - .6 * smoothstep(.14, .40, dot(wall, vec3(.3, .59, .11))); brick *= 1. + fine * even * ((a - .5) * .36 - .38 * burnt) + (s.r - .5) * 1.0; brick = mix(brick, brick * vec3(1.12, .95, .84), (fract(a * 17.) - .5) * 1.6 * fine * even);   // pale bricks differ less than red ones
      float split = ends * line(fract(along) - .5, .022, w.x / .21) * fine; c = mix(brick, joint * (.75 + .5 * s.r), max(smoothstep(.62, .22, s.a), split)); tilt += rough * .85;
      float cluster = hash(vec3(floor(at.x / .84 - .5 * mod(floor(at.y / .268), 2.)), floor(at.y / .268), face + 9.)) - .5; c *= 1. + cluster * .13 * smoothstep(.014, .04, px) * (1. - smoothstep(.10, .25, px));   // from where single bricks can't be told apart, uneven patches still can
    } else if (m == 8) { c *= (1. + (s.r - .5) * 1.1) * (.62 + .62 * s.a); tilt += rough * 1.5;   // blocks left rough
    } else {
      c *= 1. + (s.r - .5) * (m == 5 ? .5 : m == 1 ? .75 : 1.); tilt += rough * (m == 5 ? .35 : .9);
      if (cut > 0.) {   // blocks in courses, their joints a little open
        vec2 size = m == 2 ? vec2(1.05, .52) : vec2(1.22, .61); float row = floor(at.y / size.y), x = at.x / size.x + .5 * mod(row, 2.), id = floor(x); vec2 d = (.5 - abs(vec2(fract(x), fract(at.y / size.y)) - .5)) * size; float a = hash(vec3(id, row, face + 2.)), fade = 1. - smoothstep(.2, .6, wide.y);
        c *= mix(vec3(1.), vec3(1.02, 1., .95), (fract(a * 7.) - .5) * 2. * fade) * (1. + (a - .5) * .15 * fade); vec2 j = 1. - smoothstep(cut * .5 - w, cut * .5 + w, d); j *= min(vec2(1.), cut / max(wide, .001)); c *= 1. - .55 * max(j.x, j.y);
        vec2 lip = (1. - smoothstep(vec2(cut * .5), cut * 1.5 + w, d)) * step(.015, cut); tilt += (vec2(fract(x), fract(at.y / size.y)) - .5) * 4. * lip * (1. - j);
      }
    }
    return c;
  }
  /** Large stains, read the cheap way: they are soft anyway. */
  float stain(vec2 q, vec2 size) { vec2 a = slope.xy / size, b = slope.zw / size; return textureLod(uSurface, vec3(q / size, 7.), clamp(9. + .25 * log2(dot(a, a) * dot(b, b) + 1e-18), 0., 8.)).r; }
  /** The same from the air: soft patches some metres wide, around 0, one plain read of a small copy of the picture. */
  float sooty(vec2 q) { return textureLod(uSurface, vec3(q / vec2(58., 52.), 7.), 4.).r - .5; }
  /** Weather: soot, runs of rain and patches mended with other brick. Returns what to multiply a wall with. "below" is how far down from its top a place is. */
  vec3 weather(vec2 at, vec2 wide, float face, int m, float below, out float dirt) {
    float a = stain(at + face * 3.1, SIZE[7]) - .5, runs = stain(at + face * vec2(1.7, 2.3), vec2(4.6, 21.)) - .5; dirt = a;
    float strong = m == 7 || m == 5 ? .5 : m == 3 || m == 4 ? .7 : 1.; vec3 c = vec3(1. + strong * (a * .40 + runs * .24) * (1. - .35 * smoothstep(.2, .42, vPaint.g))); c *= 1. - strong * .30 * smoothstep(.0, .22, runs + .10 * exp(-below / 4.)) * exp(-below / 7.);
    if (m == 0 && below > 1.5) {   // mended patches, their edges along the courses
      vec2 q = at / vec2(3.36, 2.68), i = floor(q), f = fract(q); float h = hash(vec3(i, face + 51.)); if (h < .055) { vec2 lo = vec2(.05 + .3 * fract(h * 97.), .1 + .3 * fract(h * 231.)), hi = lo + vec2(.25 + .4 * fract(h * 411.), .2 + .35 * fract(h * 713.)), w = wide / vec2(3.36, 2.68) + .004; c *= mix(vec3(1.), h < .028 ? vec3(1.18, 1.16, 1.12) : vec3(.84, .86, .90), inside(lo.x, hi.x, f.x + .016 * mod(floor(at.y / .067), 2.), w.x) * inside(lo.y, hi.y, f.y, w.y)); }
    }
    return max(c, .25);
  }`;
