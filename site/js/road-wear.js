// What years of traffic and digging leave on a street: oil and tire tracks along each lane, blocks paved anew, patches, sealed cracks, manhole covers, steel plates, storm drains, and lids and cellar doors in the sidewalk.
// wear() works in the worker (street-shapes.js) and says where they lie; the shader below draws them, for streets.js. All of it is made up, but it follows the real lanes, curbs and crossings.
export const [BED, LANE, PATCH, TAR, LID, PLATE, DRAIN, DOOR, GRILLE] = [0, 1, 2, 3, 4, 5, 6, 7, 8];
const { cos, sin, min, max, hypot, floor, abs } = Math, chance = (x, y) => { const v = sin(x * 12.9898 + y * 78.233) * 43758.5453; return v - floor(v); };

/** @param ways from life-ways.js; @param curbs from street-shapes.js, five numbers each; @param put (over, kind, x, y, angle, length, width, start, more): over false for what lies under the painted lines; @param stone whether a place is paved with blocks */
export function wear(ways, curbs, put, stone) {
  for (const w of ways) {
    const { p, wide } = w, n = p.length / 2 - 1; let seed = chance(p[0], p[1]), at = 0; const roll = () => seed = chance(seed * 917.3 + 3.1, seed * 311.7), key = roll(), age = roll(), fresh = age < .26, pale = age > .80, digs = roll() * 1.5; let bent = 0; for (let i = 2; i < n * 2; i += 2) bent = max(bent, abs(sin(Math.atan2(p[i + 3] - p[i + 1], p[i + 2] - p[i]) - Math.atan2(p[i + 1] - p[i - 1], p[i] - p[i - 2]))));
    for (let i = 0; i < n; i++) {
      const x = p[i * 2], y = p[i * 2 + 1], dx = p[i * 2 + 2] - x, dy = p[i * 2 + 3] - y, l = hypot(dx, dy), a = Math.atan2(dy, dx), u = cos(a), v = sin(a); if (l < 1.5) { at += l; continue; }
      /** s metres along this piece, off metres to the left of the middle. */
      const lay = (over, kind, s, off, long, broad, start, more, turn = 0) => put(over, kind, x + u * s - v * off, y + v * s + u * off, a + turn, long, broad, start, more), ends = (i ? 0 : 1) + (i < n - 1 ? 0 : 2);
      const blocks = stone(x + dx / 2, y + dy / 2); if (!blocks && (fresh || pale) && bent < .04) lay(false, BED, l / 2, 0, l, wide, at + l / 2, fresh ? age : age + 1);
      else if (!blocks && l > 45 && bent < .04 && chance(key, age + i) < .62) { const long = l * (.3 + .4 * chance(age, key)), half = chance(age, i + 3) < .6 && wide > 8, side = chance(key, i + 7) < .5 ? 1 : -1; lay(false, BED, (chance(i + 1, key) < .5 ? long / 2 : l - long / 2), half ? side * wide / 4 : 0, long, half ? wide / 2 : wide, at + l / 2, (chance(key, i + 9) < .55 ? 2 : 3) + age); }   // only part of a block done, or one side of it: a field of another age, faint
      w.lanes.forEach(([off, dir, who], k) => {
        let broad = 3.3; for (const [o] of w.lanes) if (o !== off) broad = min(broad, max(1.4, abs(o - off))); if (who === 2) broad = min(broad, 1.5); const stop = dir > 0 ? ends & 2 && w.halt[1] : ends & 1 && w.halt[0];
        lay(false, LANE, l / 2, off, l, broad, at + l / 2, blocks ? 0 : min(.99, max(0, age * .9 + chance(key, k) * .1)) + (who === 2 ? 1 : 0) + (stop ? dir > 0 ? 2 : 4 : 0) + ends * 8);
      });
      if (l > 14) {
        const many = l / 26 * digs * (fresh ? .35 : blocks ? .5 : 1); for (let q = 0; q < many; q++) {
          const any = roll(), r = blocks ? max(.75, any) : any, s = 4 + roll() * (l - 8), side = (roll() - .5) * (wide - 4.6);
          if (r < .26) { const long = min(l - 4, 7 + roll() * 26); lay(true, PATCH, min(max(s, long / 2 + 2), l - long / 2 - 2), side, long, .6 + roll() * .6, roll() * 40, roll()); }   // a trench for a pipe; on cobbles only small holes are filled
          else if (r < .44) lay(true, PATCH, s, 0, wide - .5, .7 + roll() * .8, roll() * 40, roll(), Math.PI / 2);                                                                  // one across, to a house
          else if (r < .74) lay(true, PATCH, s, side, 1.2 + roll() * 2.8, 1 + roll() * 1.3, roll() * 40, roll());
          else lay(true, PATCH, s, side, .5 + roll() * 1.3, .4 + roll() * .8, roll() * 40, roll() + 1);                                                                             // a filled pothole
        }
        if (!fresh && !blocks) for (let q = 0; q < l / 22 * roll() * 1.6; q++) { const long = 5 + roll() * 13, s = 3 + roll() * (l - 6), side = (roll() - .5) * (wide - 3.4); roll() < .62 ? lay(true, TAR, min(max(s, long / 2), l - long / 2), side, min(long, l), 1.3, roll() * 40, roll()) : lay(true, TAR, s, 0, wide - 1, 1.3, roll() * 40, roll(), Math.PI / 2 + (roll() - .5) * .3); }
        // Sewers run in one line under a street, and so do their covers.
        const line = (roll() - .5) * (wide - 6), other = (roll() - .5) * (wide - 5); for (let s = 7 + roll() * 20; s < l - 4; s += 24 + roll() * 26) lay(true, LID, s, line, 2.1, 2.1, roll() * 40, roll());
        for (let s = 5 + roll() * 16; s < l - 3; s += 9 + roll() * 34) lay(true, LID, s, other + (roll() - .5) * 2, .5, .5, roll() * 40, 1 + roll());
        if (roll() < .035 && wide > 7) lay(true, PLATE, 6 + roll() * (l - 12), (roll() - .5) * (wide - 6), 2.9 + roll() * 1.2, 2.2 + roll() * .5, roll() * 40, roll(), roll() < .5 ? 0 : Math.PI / 2);
      }
      for (const side of [1, -1]) {   // the sidewalk
        const room = w.room[side > 0 ? 0 : 1], edge = wide / 2; if (room < 1.8 || l < 12) continue;
        for (let s = 3 + roll() * 9; s < l - 3; s += 6 + roll() * 17) { const r = roll(), d = edge + .5 + roll() * min(1.2, room - 1.4); r < .62 ? lay(true, LID, s, side * d, .32, .32, roll() * 40, 3 + roll()) : lay(true, LID, s, side * (d + .3), .75, r < .8 ? .75 : .55, roll() * 40, 4 + roll()); }
        if (room > 2.6 && room < 7) for (let s = 6 + roll() * 30; s < l - 6; s += 16 + roll() * 60) lay(true, DOOR, s, side * (edge + room - .75), 1.7, 1.45, roll() * 40, roll());
        if (room > 4.4 && wide > 11 && roll() < .4) { const long = 1.24 * floor(2 + roll() * 8); if (long < l - 24) lay(true, GRILLE, 10 + long / 2 + roll() * (l - 20 - long), side * (edge + 1.5 + roll() * .5), long, 1.35, roll() * 40, roll()); }
      }
    }
  }
  for (let i = 0; i < curbs.length; i += 5) {   // water runs off at the corners
    const [x, y, a, l, flags] = curbs.slice(i, i + 5); if (l < 18) continue; const out = flags & 4 ? 1 : -1; for (const [bit, e] of [[1, -1], [2, 1]]) if (flags >> 5 & bit && chance(x + e, y) < .62) { const s = e * (l / 2 - 2.6), off = -out * .36; put(true, DRAIN, x + cos(a) * s - sin(a) * off, y + sin(a) * s + cos(a) * off, a + (out > 0 ? 0 : Math.PI), .95, .62, chance(y, x) * 40, chance(x, y)); }
  }
}

/** @param SUNK how far the road lies below the sidewalk, from street-shapes.js, which can't be read from here while the modules load */
export const wearVertex = SUNK => `attribute vec4 place, sort; varying vec2 vAt, vOn; varying vec3 vWorld; varying vec4 vSort; varying vec2 vHalf; varying float vHid, vOne; void main() {
  float c = cos(place.z), s = sin(place.z); vec2 on = position.xy * vec2(place.w, sort.y), at = place.xy + vec2(on.x * c - on.y * s, on.x * s + on.y * c); bool low = abs(sort.x - ${DRAIN}.) < .5; vHid = -1.; vOne = fract(sin(dot(place.xy, vec2(12.9898, 78.233))) * 43758.5453);
  vOn = on; vSort = sort; vHalf = vec2(place.w, sort.y) * .5; vAt = at; vec4 w = modelMatrix * vec4(at.x, low ? -${SUNK} : 0., -at.y, 1.); vWorld = w.xyz;
  if (low) { vec2 toward = (cameraPosition.xz - w.xz) * ${SUNK} / (cameraPosition.y + ${SUNK}); vHid = on.y + dot(vec2(toward.x, -toward.y), vec2(-s, c)) - vHalf.y; }   // behind the curb on this side of the road
  gl_Position = projectionMatrix * viewMatrix * w; }`;

/** The shader; `common` is the shared part of streets.js. */
export const wearFragment = (common, CRACKS) => `${common} varying vec2 vOn, vHalf; varying vec4 vSort; varying float vHid, vOne;
  float smoothed(float d, float w) { return clamp(d / w + .5, 0., 1.); }   // 1 where d is above 0
  float bars(float x, float every, float share, float w) { float f = abs(fract(x / every) - .5) * every, b = mix(smoothed(share * every * .5 - f, w), share, clamp(w / every * 1.6 - .3, 0., 1.)); return b; }
  void main() {
    float a = left() * nearby(); if (a <= .003 || vHid > 0.) discard; int kind = int(vSort.x + .5); float seed = vSort.z, more = vSort.w, one = fract(more); vec2 on = vOn, fw = vec2(length(vec2(dFdx(on.x), dFdy(on.x))), length(vec2(dFdx(on.y), dFdy(on.y)))) + .0008; float w = max(fw.x, fw.y), dusk = mix(.62, 1., high()), close = clamp(.05 / w, 0., 1.), far = distance(vWorld, cameraPosition); vec3 c = vec3(.03); float shine = .16, k = 1.;
    a *= 1. - smoothstep(kind < 2 ? 420. : 200., kind < 2 ? 520. : 260., far);
    if (kind == ${BED}) { if (more < 2. && marked() > 0.) discard;   // where the city has given the block a mark, the road itself is as dark or as pale as that (marked() in streets.js)
      float fine = grain(0, vAt / 2.3), torn = (cloud(vAt / 1.7) - .5) * .10; k = smoothed(vHalf.x - abs(on.x) + torn - .06, w) * smoothstep(0., .9, vHalf.y - abs(on.y) + torn * 3.); bool dark = more < 1. || more > 2. && more < 3.; c = (dark ? vec3(.058, .059, .062) : mix(vec3(.125, .125, .124), vec3(.160, .159, .156), high())) * dusk * mix(1., fine, dark ? .45 : .6) * (.9 + .2 * cloud(vAt / 9.)); k *= more > 2. ? (dark ? .30 : .26) : dark ? .66 : .42;
    } else if (kind == ${LANE}) {
      float s = on.x + seed, y = on.y, who = floor(more), at = floor(who / 8.), bike = mod(who, 2.), half_ = vHalf.y, ago; who = mod(who, 8.); ago = who > 3.5 ? on.x + vHalf.x : who > 1.5 ? vHalf.x - on.x : 99.; float whole = (mod(at, 2.) > .5 ? smoothstep(-.5, 5., on.x + vHalf.x) : 1.) * (at > 1.5 ? smoothstep(-.5, 5., vHalf.x - on.x) : 1.);   // metres to the stop line
      float line = vOne, v = texture(uGround, vec3(s / 13.7, y / 13.7 + fract(line), ${CRACKS}.)).r, worn = cloud(vec2(s / 11., line * 9.)), crack = (1. - v) * smoothstep(.42, .80, one * .72 + worn * .52) * .85;
      float drip = exp(-y * y / .16) * (.13 + .32 * cloud(vec2(s / 3.1, line)) + .45 * exp(-ago / 9.)) * (1. - bike), tire = (exp(-pow((abs(y) - .82 + .10 * (cloud(vec2(s / 17., 3.)) - .5)) / .25, 2.)) * (.17 + .14 * cloud(vec2(s / 23., y))) ) * (1. - bike);
      vec2 g = vec2(floor(s / 21.), line); float slide = rand(g) < .10 + .30 * exp(-ago / 30.) ? smoothed(.10 - abs(abs(y - .3 * rand(g + 5.)) - .78 - .012 * (s - g.x * 21.)), fw.y) * smoothstep(0., 3., s - g.x * 21.) * (1. - smoothstep(6., 6.6 + 9. * rand(g + 2.), s - g.x * 21.)) : 0.; slide *= .42 * (1. - bike) * clamp(.10 / fw.y, 0., 1.);
      float joint = one > .001 && rand(vec2(line, 5.)) < .5 ? span(half_ - .035, half_, y, fw.y) * (.35 + .4 * step(.5, cloud(vec2(s / 6., 1.)))) : 0.;
      drip *= whole; tire *= whole; k = 1. - (1. - drip) * (1. - tire) * (1. - crack) * (1. - slide) * (1. - joint); k *= mix(1., .55, high()); c = vec3(.026, .026, .028);   // from above less, or the crossings, which have no lanes, would stand out as pale spots
    } else if (kind == ${PATCH}) {
      float fine = grain(0, vAt.yx / 1.9 + seed), torn = (cloud(on * 2.6 + seed * 7.) - .5) * .11 + (cloud(on * 9. + seed) - .5) * .035, d = more >= 1. ? (1. - length(on / vHalf)) * min(vHalf.x, vHalf.y) + torn * 1.7 - .06 : min(vHalf.x - abs(on.x), vHalf.y - abs(on.y)) - .09 + torn * .35;
      float tone = (one < .40 ? .064 : one < .72 ? .080 : one < .93 ? mix(.094, .122, high()) : mix(.115, .19, high())) * dusk; c = vec3(tone) * vec3(.97, 1., 1.05) * mix(1., fine, .45) * (.86 + .28 * cloud(vAt / 1.3)); k = smoothed(d, w) * .97;
      if (more < 1. && fract(seed * 7.3) < .7) { float seam = span(-.035, .03, d + (cloud(on * 5. + seed) - .5) * .03, w); c = mix(c, vec3(.027), seam); k = max(k, seam * .9); }
      c *= 1. - .22 * (1. - smoothstep(.0, .30, d)) * k; 
    } else if (kind == ${TAR}) {
      float x = on.x, bend = .34 * sin(x * .43 + seed) + .16 * sin(x * 1.17 + seed * 3.) + .10 * (cloud(vec2(x * 2.1, seed)) - .5), broad = .013 + .022 * cloud(vec2(x * 1.7, seed * 2.)); k = span(bend - broad, bend + broad, on.y, fw.y) * smoothstep(0., .8, vHalf.x - abs(x)) * .95;
      float t = x - floor(x / 2.7) * 2.7, arm = (rand(vec2(floor(x / 2.7), seed)) - .5) * 2.; k = max(k, span(-.022, .022, t - 1.3 - (on.y - bend) * arm * .6, fw.x) * step(0., (on.y - bend) * arm) * step(abs(on.y - bend), .5 * abs(arm)) * .8); c = vec3(.017, .017, .019); shine = .5;
    } else if (kind == ${LID}) {
      int sort = int(floor(more)); bool walk = sort >= 3; float size = sort == 0 ? .345 : sort == 4 ? 0. : .11, r = length(on), d = sort == 4 ? min(vHalf.x - abs(on.x), vHalf.y - abs(on.y)) : size - r, turn = atan(on.y, on.x);
      float knob; if (one < .4) { vec2 s = abs(fract(on / .058) - .5); knob = smoothstep(.20, .30, max(s.x, s.y)); } else if (one < .75) { knob = smoothstep(.3, .5, abs(fract(turn / 6.2832 * (r > size * .55 ? 24. : 12.)) - .5) * 2.) * step(.1, abs(fract(r / size * 3.) - .5)); } else { vec2 s = abs(fract(vec2(on.x + on.y, on.x - on.y) / .06) - .5); knob = step(.28, max(s.x, s.y)); }
      vec3 iron = mix(vec3(.062, .060, .058), vec3(.078, .060, .048), step(.7, fract(seed * 3.7))) * mix(1., .66 + .62 * knob, clamp(.020 / w, 0., 1.)) * (walk ? 1.7 : 1.) * (.8 + .4 * cloud(on * 9. + seed)); float gap = span(-.004, .012, d, w), rim = span(.012, .035, d, w); iron = mix(iron, vec3(.15, .145, .135), rim * .5 * close); iron *= 1. - .85 * gap;
      float in_ = smoothed(d, w); c = iron; k = in_; shine = .3;
      if (sort == 0) { float ring = fract(seed * 5.1), e = ring < .45 ? .62 - r : ring < .8 ? .85 - max(abs(on.x), abs(on.y)) : -1.; e += (cloud(on * 4. + seed) - .5) * .07; float round = smoothed(e, w); vec3 fill = vec3(ring < .25 ? .056 : ring < .55 ? .10 : .15) * dusk * mix(1., grain(0, vAt / 1.9), .7); fill *= 1. - .35 * (1. - smoothstep(0., .10, r - size)); c = mix(fill, iron, in_); k = max(in_, round * .85); }
    } else if (kind == ${PLATE}) {
      float d = min(vHalf.x - abs(on.x), vHalf.y - abs(on.y)) - .32, torn = (cloud(on * 3. + seed) - .5) * .28, rust = cloud(on * 1.7 + seed) * .6 + cloud(on * 7. + seed) * .4; vec3 steel = mix(vec3(.125, .120, .118), vec3(.17, .098, .058), smoothstep(.38, .72, rust)) * (.85 + .3 * grain(1, on / 3.1)); vec2 h = abs(abs(on) - (vHalf - vec2(.62, .60))); steel *= 1. - .85 * smoothed(.035 - length(h), w); steel = mix(steel, vec3(.30, .29, .28), span(0., .014, d, w) * .7);
      c = mix(vec3(.038) * grain(0, vAt / 1.7), steel, smoothed(d, w)); k = max(smoothed(d, w), smoothed(d + .30 + torn, w * 2.) * .95); shine = .34;
    } else if (kind == ${DRAIN}) {
      vec2 d2 = vHalf - abs(on); float d = min(d2.x, d2.y), slot = bars(on.x + .03, .062, .52, fw.x) * smoothed(.012 - abs(abs(on.y) - .004) + .0, w); slot = bars(on.x, .062, .55, fw.x) * smoothed(d - .055, w) * (1. - span(-.02, .02, on.y, fw.y));
      c = mix(vec3(.105, .098, .090) * (.8 + .4 * cloud(on * 14.)), vec3(.006), slot); k = smoothed(d, w); c *= mix(.55, 1., smoothstep(vHalf.y, vHalf.y - .2, on.y)); shine = .1;
    } else if (kind == ${DOOR}) {
      float d = min(vHalf.x - abs(on.x), vHalf.y - abs(on.y)); vec2 t = vec2(on.x + on.y, on.x - on.y) / .055, s = abs(fract(t) - .5); float stud = 1. - smoothstep(.10, .24, mod(floor(t.x) + floor(t.y), 2.) < .5 ? length(s * vec2(1., 2.4)) : length(s * vec2(2.4, 1.))); vec3 metal = one < .45 ? vec3(.215, .220, .222) : one < .7 ? vec3(.055, .056, .058) : one < .85 ? vec3(.135, .085, .058) : vec3(.045, .085, .070);
      float rust = smoothstep(.55, .72, cloud(on * 2.3 + seed) * .55 + cloud(on * 9. + seed) * .25 + cloud(on * 37.) * .2); c = mix(metal, vec3(.15, .085, .05), rust * .6) * mix(1., .86 + .55 * stud, clamp(.016 / w, 0., 1.)); c *= 1. - .8 * span(-.010, .010, on.x, fw.x); c *= 1. - .6 * span(.05, .066, d, w); c = mix(c, vec3(.02), smoothed(.045 - length(vec2(abs(on.x) - .16, on.y + .1)), w)); k = smoothed(d, w); shine = .3;
    } else {
      float d = min(vHalf.x - abs(on.x), vHalf.y - abs(on.y)), f = abs(fract(on.x / 1.24 + .5 * step(.5, fract(vHalf.x / 1.24))) - .5) * 1.24, frame = max(smoothed(.045 - d, w), smoothed(.03 - f, fw.x)), bar = max(bars(on.y, .036, .30, fw.y), bars(on.x, .105, .10, fw.x)); c = mix(vec3(.012), vec3(.21, .205, .195), bar); c = mix(c, vec3(.17, .165, .155), frame) * (.8 + .4 * cloud(on * 3. + seed)); k = smoothed(d, w); shine = .12;
    }
    a *= k; if (a < .004) discard; gl_FragColor = vec4(finish(c, shine), a);
    #include <colorspace_fragment>
  }`;
