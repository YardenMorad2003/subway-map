// Stone, brick and plaster from close by, and what each building chose of them: its trim, the shade of its brick, where its windows lie. Shader code for facade.js; walls-same.js has the same sums for shapes that sit on the walls.
export const MASONRY = `
  float tall = 0.; float faced = 0.; vec2 storeys = vec2(0.);   // tall: the building's height, rounded; faced: the stone in front of this spot: 1 the building's trim, 2 brownstone; and foundation() for the whole building
  bool brownstone(int k) { return k == 1 && vPaint.g / max(vPaint.r, .001) > .33 && dot(vPaint, vec3(.3, .59, .11)) < .2; }
  /** Neighbours were built of different brick. This only shifts the colour a building already has (it was read from photos): redder, browner, darker, never from dark to light. */
  vec3 ownShade(vec3 wall, int k) {
    float a = fract(vSeed * 17.3), b = fract(vSeed * 71.9), warm = smoothstep(1.25, 1.7, vPaint.r / max(vPaint.g, .01)) * (k < 2 || k == 6 ? 1. : k == 4 ? .5 : 0.); vec3 t = a < .22 ? vec3(1.02, .92, .92) : a < .40 ? vec3(.82, .98, 1.06) : a < .58 ? vec3(.66, .70, .80) : a < .74 ? vec3(1.02, 1.10, 1.02) : a < .88 ? vec3(.74, .88, 1.) : vec3(.90, .76, .78);
    if (brownstone(k)) t = vec3(.80, .92, 1.);
    return wall * mix(vec3(1.), t * (.86 + .28 * b), warm) * mix(1., .93 + .14 * b, 1. - warm);
  }
  /** What sills, lintels, courses and cornices are made of: brownstone, limestone, cast stone, or painted. */
  vec3 trimOf(int k, vec3 wall) {
    float f = fract(vSeed * 37.7), light_ = dot(vPaint, vec3(.3, .59, .11)); if (k == 5) return vec3(.78); if (k == 3) return vPaint * .55; if (k == 2 || k == 6 || k == 8) return wall * (f < .5 ? .86 : 1.06); if (k == 7) return mix(wall, vec3(.60, .55, .47), .38);
    if (brownstone(k)) return wall * vec3(1.05, 1.03, 1.02);
    if (light_ > .33) return f < .5 ? wall * 1.08 : f < .8 ? vec3(.58, .54, .46) : vec3(.36, .33, .29);
    return f < .30 ? vec3(.25, .155, .11) : f < .56 ? vec3(.50, .46, .38) : f < .74 ? vec3(.60, .56, .47) : f < .88 ? vec3(.36, .345, .315) : wall * .80;
  }
  /** Where the window lies in its bay: as PANE says, but on many buildings in pairs or in threes, or of different widths, as the rooms behind differ. i counts bays from one end, n is how many there are. */
  vec4 pane(int k, float i, float n, float high) {
    vec4 p = PANE[k]; float s = fract(vSeed * 19.1); if (n < 2.5 || k != 0 && k != 2 && k != 4) return p; float j = min(i, n - 1. - i), one = i < n * .5 ? 1. : -1., mid = abs(i - (n - 1.) * .5) < .2 ? 0. : 1.;
    if (k == 0) {
      if (high < 16.) return p; if (s < .32) { p.xy = vec2(.27, .73) + one * mid * (mod(j, 2.) < .5 ? .13 : -.13); return p; }
      if (s < .70) { float q = hash(vec3(j, floor(vSeed * 255. + .5), 5.)); if (q < .20) { p.xy = vec2(.38, .62); p.z = .46; } else if (q > .58) p.xy = vec2(.16, .84); else p.xy = vec2(.27, .73); return p; }
      p.xy = vec2(.25, .75); return p;
    }
    if (k == 4) { float q = hash(vec3(j, floor(vSeed * 255. + .5), 5.)); if (q < .34) p.xy = vec2(.30, .70); return p; }
    if (s < .34) { p = vec4(.22, .78, .20, .84); p.xy += one * mid * (mod(j, 2.) < .5 ? .11 : -.11); return p; }
    if (s < .72) { p = vec4(.13, .87, .20, .86); p.xy += .07 * (1. - mod(i, 3.)); return p; }
    return vec4(.23, .77, .20, .84);
  }
  /** How many floors above the ground are of stone (x), and how many at the top (y), on tall buildings of brick and stone. */
  vec2 foundation(int k, float high, float foot, float last, float shop) {
    if (k != 0 && k != 2 || high < 19. || vFront < .9) return vec2(0.); float a = fract(vSeed * 53.3), b = fract(vSeed * 29.9); return vec2(vFront > 1.5 && (k == 2 || a > .25) ? (high > 45. ? 3. : high > 28. ? 2. : 1.) - shop * (high > 28. ? 1. : 0.) : 0., last > 6.5 && b > .5 ? (high > 40. ? 2. : 1.) : 0.);
  }
  vec3 trimmed(vec3 wall, vec3 trim) { return dot(trim, vec3(.33)) > dot(wall, vec3(.33)) * 1.15 ? mix(trim, wall, .15) : mix(wall, vec3(.47, .43, .36), dot(wall, vec3(.33)) < .3 ? .75 : .15); }
  /** Less light under a ledge: d metres below it, one that sticks out by "far". */
  float under(float d, float far) { return step(0., d) * exp(-max(d, 0.) / far); }
  /** Windows in threes between wide piers: these buildings need a number of bays that three goes into. */
  bool threes(int k) { float s = fract(vSeed * 19.1); return k == 2 && s >= .34 && s < .72; }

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
  /** Weather: soot, runs of rain and patches mended with other brick. Returns what to multiply a wall with. "below" is how far down from its top a place is. */
  vec3 weather(vec2 at, vec2 wide, float face, int m, float below, out float dirt) {
    float a = stain(at + face * 3.1, SIZE[7]) - .5, runs = stain(at + face * vec2(1.7, 2.3), vec2(4.6, 21.)) - .5; dirt = a;
    float strong = m == 7 || m == 5 ? .5 : m == 3 || m == 4 ? .7 : 1.; vec3 c = vec3(1. + strong * (a * .40 + runs * .24) * (1. - .35 * smoothstep(.25, .6, vPaint.g))); c *= 1. - strong * .30 * smoothstep(.0, .22, runs + .10 * exp(-below / 4.)) * exp(-below / 7.);
    if (m == 0 && below > 1.5) {   // mended patches, their edges along the courses
      vec2 q = at / vec2(3.36, 2.68), i = floor(q), f = fract(q); float h = hash(vec3(i, face + 51.)); if (h < .055) { vec2 lo = vec2(.05 + .3 * fract(h * 97.), .1 + .3 * fract(h * 231.)), hi = lo + vec2(.25 + .4 * fract(h * 411.), .2 + .35 * fract(h * 713.)), w = wide / vec2(3.36, 2.68) + .004; c *= mix(vec3(1.), h < .028 ? vec3(1.18, 1.16, 1.12) : vec3(.84, .86, .90), inside(lo.x, hi.x, f.x + .016 * mod(floor(at.y / .067), 2.), w.x) * inside(lo.y, hi.y, f.y, w.y)); }
    }
    return max(c, .25);
  }`;
