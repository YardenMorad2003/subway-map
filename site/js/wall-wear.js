// What a wall is made of, seen from 5 to 80 m: how each material ages. Shader code for facade.js, used once, right after weather() of masonry.js.
//
// Brick blooms white under the roof edge and above the sidewalk; brownstone flakes in scabs that show paler stone with a dark upper edge; limestone and granite are washed pale in runs where rain comes down and stay sooty beside them;
// concrete shows the boards it was poured against, the holes of the ties and the line between two pours; stucco cracks and has patches rolled over in a paint that almost matches; painted iron rusts through near the ground and at bolts.
// Every wall that stands on the street is darker and dirtier in its lowest half metre, where rain splashes up. All of it is made up: no wall here was looked at. It only knows the material that the lists and the photos give (m in closeUp()).
// Cheap on purpose: two reads of the grime picture for all materials together (a third on brownstone), straight ramps only (see inside() in facade.js), and each effect fades out before its grain is smaller than a pixel, so the view from the air keeps its tones.
export const WEAR = `
  const vec2 BLOT = vec2(10., 8.), SPOT = vec2(3.3, 2.7);   // metres to one square of the grime picture: for runs of rain and large patches, and for scabs and spots
  /** The grime picture at a place: x its tone, which runs in streaks from top to bottom (a tenth of it is below .28 or above .72), y its relief, which is blotchy (a tenth below .40 or above .60, a fiftieth above .66). */
  vec2 blot(vec2 q, vec2 size) { vec2 a = slope.xy / size, b = slope.zw / size; return textureLod(uSurface, vec3(q / size, 7.), clamp(9. + .25 * log2(dot(a, a) * dot(b, b) + 1e-18), 0., 8.)).ra; }
  /** c: the wall so far; m: its material, as SIZE in facade.js; at: metres along and up the wall; wide: metres to a pixel; below: metres down from the top; ground: does it stand on the street; dirt: what weather() found. */
  vec3 aged(vec3 c, int m, vec2 at, vec2 wide, float face, float below, bool ground, float dirt) {
    float px = max(wide.x, wide.y), near = clamp((.16 - px) / .10, 0., 1.), mid = clamp((.40 - px) / .22, 0., 1.), own = hash(vec3(face, vHouse * 251., 3.)); if (mid <= 0.) return c;
    vec2 P = blot(at + face * vec2(5.3, 1.9), BLOT), Q = blot(at + face * vec2(2.1, 7.7), SPOT); float l = dot(c, vec3(.3, .59, .11)), low = ground ? clamp((3.4 - at.y) / 3., 0., 1.) : 0., run = clamp((.29 - P.x) / .06, 0., 1.), top = clamp((9. - below) / 9., 0., 1.), pale = clamp((P.x - .70) / .05, 0., 1.);
    if (ground) c *= 1. - mid * (m == 7 || m == 5 ? .10 : .20) * clamp((.30 + .9 * P.y - .45 - at.y) / .25 + 1., 0., 1.) * step(at.y, 1.2) - mid * .10 * clamp((.12 - at.y) / .08, 0., 1.);   // splashed from the sidewalk
    if (m == 0) {
      float bloom = clamp((Q.y - .555) / .03, 0., 1.) * (clamp((1.5 - below) / 1.1, 0., 1.) + low * step(at.y, 1.6)) * step(own, .45) * (1. - clamp((l - .22) / .12, 0., 1.)); c = mix(c, vec3(.36, .35, .33), bloom * .6 * mid);   // salts
      c *= 1. - .24 * mid * run * (.45 + .55 * top) * step(.25, own);   // dark runs, strongest below a leaking coping
      c = mix(c, c * 1.13 + vec3(.012, .011, .010), pale * .7 * mid * step(own, .7));   // washed pale where the rain has taken the soot off
    } else if (m == 2) {
      float level = mix(.60, .55, low) + (own < .65 ? 0. : .2), lost = clamp((P.x - mix(.74, .66, low)) / .02, 0., 1.) * step(own, .5), scab = max(clamp((Q.y - level) / .008, 0., 1.), lost), rim = max(clamp((blot(at + vec2(0., .03) + face * vec2(2.1, 7.7), SPOT).y - level) / .008, 0., 1.), lost);
      c = mix(c, c * vec3(1.26, 1.21, 1.14) + .010, scab * .75 * mid); c *= 1. - .30 * near * (1. - rim) * scab;   // the scar, and the shade of the skin that still hangs above it
      c *= 1. - .20 * mid * run * (.4 + .6 * top);
    } else if (m == 1 || m == 6 || m == 8) {
      c = mix(c, c * 1.14 + .010, pale * (.5 + .5 * top) * .8 * mid); c *= 1. - .26 * run * mid * (m == 6 ? .6 : 1.);   // washed pale where rain comes down, sooty beside it
      c = mix(c, c * vec3(1.05, .93, .74), clamp((Q.y - .59) / .02, 0., 1.) * .7 * mid * step(.5, own));   // a rusty tinge below old anchors
    } else if (m == 3) {
      float board = at.y / .19, tone = hash(vec3(floor(board), floor(at.x / 3.66 + .37 * floor(board)), face + 13.)) - .5; c *= 1. + .09 * tone * near; c *= 1. - .22 * near * line(fract(board) - .5, .035, wide.y / .19) * clamp(.02 / max(wide.y, .001), 0., 1.) * step(tone, .2);
      vec2 tie = vec2(fract(at.x / .61) - .5, fract(at.y / 1.22) - .5) * vec2(.61, 1.22); c *= 1. - .5 * near * clamp((.022 - length(tie)) / max(px, .004) + .5, 0., 1.) * clamp(.03 / px, 0., 1.);
      c *= 1. - .25 * mid * line(fract(at.y / 3.66) - .5, .012, wide.y / 3.66) * clamp(.03 / max(wide.y, .001), 0., 1.); c *= 1. - .26 * mid * run; c = mix(c, c * 1.10, pale * mid * .7);   // the joint between two pours, and rain marks
    } else if (m == 4) {
      vec2 q = at / vec2(2.9, 2.3) + face * .37, i = floor(q), f = fract(q); float h = hash(vec3(i, face + 71.)); if (h < .22) { vec2 lo = vec2(.08 + .4 * fract(h * 97.), .08 + .4 * fract(h * 231.)), hi = lo + vec2(.2 + .3 * fract(h * 411.), .15 + .3 * fract(h * 713.)), w = wide / vec2(2.9, 2.3) + .003; c *= 1. + (h < .11 ? .09 : -.08) * mid * inside(lo.x, hi.x, f.x, w.x) * inside(lo.y, hi.y, f.y, w.y); }   // rolled over
      float crack = line(P.y - .51, .0012, .0012 + px * .012) * step(.5, own) * clamp((Q.y - .52) / .04, 0., 1.); c *= 1. - .5 * near * crack; c *= 1. - .22 * mid * run;
    } else if (m == 5) {
      float rust = clamp((Q.y + .05 * low - .60) / .012, 0., 1.) * (.3 + .7 * low) * step(own, .6); c = mix(c, vec3(.16, .07, .035) * (.8 + .8 * P.x), rust * .7 * mid);
      c = mix(c, c * .80, mid * run * .8);   // a coat that has gone dull in runs
    }
    return c;
  }
  /** Rain runs off a sill at its two ends and leaves a dark tail on each side, longer on porous walls. x: metres from the nearer end of the sill, inwards positive; drop: metres below it. Returns what to multiply the wall with. */
  float sillRun(float x, float drop, float px, int m, float chance) {
    float far = (m == 5 || m == 7 ? .5 : 1.) * (.5 + 1.1 * chance), tail = clamp(1. - drop / far, 0., 1.) * step(0., drop), near = clamp((.30 - px) / .2, 0., 1.);
    return 1. - (m == 1 || m == 4 || m == 3 ? .26 : .17) * near * tail * tail * (line(x - .03, .05, max(px, .01)) + .35 * step(-.02, x) * clamp(1. - drop / (.35 * far), 0., 1.));
  }`;
