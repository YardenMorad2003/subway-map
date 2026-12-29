// Small things that shops leave on the sidewalk, and who waits at their doors: a hand truck with cartons, crates, planters at the door, posters on a shop that stands empty.
// shops.js calls these while it builds a shop near the camera, with its own kit (boxes and tubes placed along the wall: u metres along it, y up, o out from it). Everything here is made up:
// which shop has a delivery, a queue or plants, and what the posters show. A shop gets at most one of them, and most get none, so a street is not littered with them.
// What may go first on a slow device: all of it (it rides on the shops' own share, see spare() in city.js); a queue costs only the people in it.
const { floor, min, max, PI, cos, sin } = Math;
const CARTON = [[.30, .21, .12], [.27, .19, .11], [.34, .25, .15], [.24, .17, .10]], CRATE = [[.28, .035, .03], [.03, .08, .24], [.03, .15, .06], [.02, .02, .024], [.36, .19, .02], [.22, .22, .21]];

/** A carton: brown, with a strip of tape over the top. */
function carton(k, M, u, y, o, w, h, d, tone) { k.small = true; k.box(u - w / 2, u + w / 2, y, y + h, o - d / 2, o + d / 2, tone, M.MATT, y ? 'B' : 'B'); k.small = true; k.box(u - .03, u + .03, y + h, y + h + .003, o - d / 2, o + d / 2, [.42, .36, .26], M.MATT, 'B'); k.small = true; }
/** A plastic crate, open on top: its walls, and the dark inside. */
function crate(k, M, u, y, o, tone, full) { const w = .36, d = .30, h = .27; k.small = true; k.box(u - w / 2, u + w / 2, y, y + h, o - d / 2, o + d / 2, tone, M.PAINT, 'B'); k.small = true; k.box(u - w / 2 + .02, u + w / 2 - .02, y + h, y + h + .004, o - d / 2 + .02, o + d / 2 - .02, full ? full : tone.map(c => c * .25), M.MATT, 'B'); for (const s of [-1, 1]) k.box(u - .07, u + .07, y + h - .09, y + h - .05, o + s * d / 2 - .002, o + s * d / 2 + .004, tone.map(c => c * .3), M.MATT, ''); k.small = true; }

/** A hand truck that leans back under three or four cartons, as when a delivery is under way. */
export function delivery(k, M, u, o, luck) {
  const lean = .22, steel = [.10, .22, .50], dark = [.03, .03, .035], top = 1.22, at = h => o + .20 - h * lean; k.small = true;
  for (const s of [-1, 1]) { k.tube([[u + s * .17, .12, at(.12)], [u + s * .17, top, at(top)], [u + s * .13, top + .10, at(top + .10) + .10]], .014, 5, steel, M.METAL); k.round(u + s * .23, .13, [[0, 0], [.13, 0]], 9, dark, M.MATT); k.box(u + s * .21, u + s * .25, .0, .26, o + .20 - .13, o + .20 + .13, dark, M.MATT, 'B'); }
  for (const h of [.45, .85, top]) k.box(u - .17, u + .17, h - .012, h + .012, at(h) - .012, at(h) + .012, steel, M.METAL, ''); k.box(u - .20, u + .20, .02, .035, o - .16, o + .20, steel, M.METAL, '');
  let y = .04; for (let i = 0, n = 3 + floor(luck(41) * 2); i < n; i++) { const h = .24 + luck(42 + i) * .12, w = .40 - luck(46 + i) * .08; carton(k, M, u, y, at(y + h / 2) - .21, w, h, .34, CARTON[floor(luck(50 + i) * 4)]); y += h + .004; }
}
/** Crates stacked beside a door: two piles, the top one sometimes with something green or orange in it. */
export function crates(k, M, u, o, luck) {
  for (let pile = 0; pile < 2; pile++) { const n = 1 + floor(luck(54 + pile) * 3.4), c = CRATE[floor(luck(56 + pile) * CRATE.length)], x = u + pile * .40; for (let i = 0; i < n; i++) crate(k, M, x + (luck(58 + i) - .5) * .03, i * .274, o, luck(60 + i + pile) < .3 ? CRATE[floor(luck(62 + i) * CRATE.length)] : c, i === n - 1 && luck(64 + pile) < .55 ? luck(66 + pile) < .5 ? [.08, .20, .04] : [.42, .20, .03] : null); }
  if (luck(68) < .5) carton(k, M, u + .86, 0, o, .42, .30, .32, CARTON[floor(luck(69) * 4)]);
}
/** Two planters, one at each side of a door: a box of wood or a pot of clay, with a clipped bush or a tuft of grasses. */
export function planters(k, M, door, wide, o, luck) {
  const wood = luck(71) < .5, tone = wood ? [[.16, .10, .06], [.05, .05, .055], [.30, .22, .14]][floor(luck(72) * 3)] : [.42, .20, .12], green = [[.05, .15, .04], [.07, .19, .05], [.04, .12, .06]][floor(luck(73) * 3)], ball = luck(74) < .6;
  for (const s of [-1, 1]) {
    const u = door + s * (wide / 2 + .34); k.small = true; if (wood) k.box(u - .22, u + .22, 0, .46, o - .22, o + .22, tone, M.MATT, 'B'); else k.round(u, o, [[.15, 0], [.21, .40], [.225, .44]], 10, tone, M.MATT);
    k.box(u - .17, u + .17, .44, .45, o - .17, o + .17, [.05, .035, .025], M.MATT, 'B'); const made = M.LEAF ?? M.MATT;
    if (ball) k.round(u, o, [[.0, .46], [.17, .52], [.25, .68], [.24, .84], [.15, .97], [0, 1.02]], 9, green, made); else for (let i = 0; i < 5; i++) { const a = i * 1.26 + luck(75 + i), r = .10 + luck(80 + i) * .06; k.round(u + cos(a) * r, o + sin(a) * r, [[.0, .45], [.07, .60], [.04, .95 + luck(85 + i) * .25], [0, 1.25 + luck(85 + i) * .2]], 5, green.map(c => c * (1 + luck(90 + i) * .5)), made); }
  }
}
/** Steel cellar doors in the sidewalk before a shop: two leaves in a low frame, with hinges at the sides, two ring pulls and a seam down the middle. One in three has a worn yellow edge. Made up: which shop has them. */
export function cellar(k, M, u, o, luck) {
  const w = 1.25 + luck(110) * .3, d = 1.35 + luck(111) * .35, steel = [[.085, .085, .09], [.12, .115, .11], [.065, .07, .075], [.10, .085, .075]][floor(luck(112) * 4)], rim = steel.map(c => c * .6), o0 = o, o1 = o + d; k.small = true;
  k.box(u - w / 2 - .05, u + w / 2 + .05, 0, .035, o0 - .05, o1 + .05, rim, M.METAL, 'B'); for (const s of [-1, 1]) { const a = u + s * .006, b = u + s * w / 2; k.box(min(a, b), max(a, b), .035, .052, o0, o1, steel.map(c => c * (1 + s * .08)), M.METAL, 'B'); for (let i = 0; i < 3; i++) { const z = o0 + d * (i + .5) / 3; k.box(b - (s > 0 ? .10 : -.0), b + (s > 0 ? .0 : .10), .052, .062, z - .05, z + .05, rim, M.METAL, 'B'); } k.box(u + s * .14 - .05, u + s * .14 + .05, .052, .060, o1 - .26, o1 - .22, [.3, .3, .3], M.METAL, 'B'); }
  for (let i = 1; i < 6; i++) { const z = o0 + d * i / 6; k.box(u - w / 2 + .12, u + w / 2 - .12, .052, .056, z - .006, z + .006, steel.map(c => c * 1.35 + .004), M.METAL, 'B'); }
  if (luck(113) < .34) k.box(u - w / 2 - .05, u + w / 2 + .05, .035, .037, o1, o1 + .05, [.50, .36, .03], M.MATT, 'B');
}
/** An air conditioner in the light over a shop door: a pale box that sticks out, with a ribbed front, a drip rail and two struts under it. Made up: which shop has one. `y` its foot, `o` the glass. */
export function cooler(k, M, u, y, o, luck) {
  const w = .31, h = .36, out = .34 + luck(114) * .08, tone = [[.48, .47, .44], [.36, .35, .33], [.55, .53, .47]][floor(luck(115) * 3)]; k.small = true;
  k.box(u - w, u + w, y, y + h, o, o + out, tone, M.PAINT, ''); k.box(u - w + .03, u + w - .03, y + .04, y + h - .04, o + out, o + out + .006, tone.map(c => c * .45), M.RIBS ?? M.METAL, 'LRTB'); k.box(u - w - .02, u + w + .02, y + h, y + h + .012, o, o + out + .03, tone.map(c => c * .8), M.METAL, 'B');
  for (const s of [-1, 1]) k.tube([[u + s * (w - .04), y, o + out - .04], [u + s * (w - .04), y - .22, o + .02]], .009, 4, [.12, .12, .12], M.METAL);
}
/** An ice chest beside a deli's door: a white box with a sloping lid and a blue band, on short feet. The word on it is written by shops.js. Returns the middle of its front band. */
export function chest(k, M, u, o, luck) {
  const w = .62, d = .66, h = 1.02, white = [.62, .63, .64], blue = [.02, .10, .38]; k.small = true;
  k.box(u - w, u + w, .06, h, o, o + d, white, M.PAINT, 'B'); k.box(u - w, u + w, .06, .30, o + d, o + d + .004, blue, M.PAINT, 'LRTB'); k.face([[u - w, h, o + d], [u + w, h, o + d], [u + w, h + .22, o + .08], [u - w, h + .22, o + .08]], white.map(c => c * 1.1), M.PAINT); k.box(u - w, u + w, h, h + .22, o, o + .08, white, M.PAINT, 'B');
  for (const s of [-1, 1]) { const x = s * w; k.face(s > 0 ? [[u + x, h, o + d], [u + x, h, o + .08], [u + x, h + .22, o + .08]] : [[u + x, h, o + .08], [u + x, h, o + d], [u + x, h + .22, o + .08]], white.map(c => c * .9), M.PAINT); k.box(u + x - (s > 0 ? .08 : 0), u + x + (s > 0 ? 0 : .08), 0, .06, o + .05, o + d - .05, [.05, .05, .05], M.MATT, 'B'); }
  for (const s of [-.31, .31]) k.box(u + s - .10, u + s + .10, h + .09, h + .11, o + d * .5, o + d * .5 + .03, [.2, .2, .2], M.METAL, 'B');
  return [u, .62, o + d + .006];
}
/** A barber's pole on a pier: red, white and blue bands that wind round a tube between two caps of bright metal, on a short arm. Made up: which barber has one. `y` its foot, `o` the face of the pier. */
export function pole(k, M, u, y, o) {
  const r = .062, h = .62, n = 8, m = 9, z = o + .13, tones = [[.55, .02, .02], [.72, .72, .70], [.03, .08, .42], [.72, .72, .70]], ring = (q, v) => [u + cos(q / n * 2 * PI) * r, v, z + sin(q / n * 2 * PI) * r]; k.small = true;
  for (let j = 0; j < m; j++) for (let q = 0; q < n; q++) { const a = y + .08 + h * j / m, b = y + .08 + h * (j + 1) / m; k.face([ring(q + 1, a), ring(q, a), ring(q, b), ring(q + 1, b)], tones[(q + j) % 4], M.PAINT); }
  for (const [a, b] of [[y, y + .08], [y + .08 + h, y + .16 + h]]) k.round(u, z, a === y ? [[.03, a], [.075, a + .02], [.075, b]] : [[.075, a], [.075, b - .02], [.03, b]], 8, [.5, .5, .5], M.METAL);
  k.round(u, z, [[.045, y + .16 + h], [.05, y + .21 + h], [0, y + .25 + h]], 8, [.6, .6, .58], M.PAINT); for (const v of [y + .04, y + .12 + h]) k.box(u - .015, u + .015, v - .015, v + .015, o, z, [.3, .3, .3], M.METAL, '');
}
/** Posters pasted side by side on the papered windows of an empty shop, some in two rows. `note` is the shops' own way of sticking a paper on the glass: (which of the eight papers, u, y, height). */
export function posters(note, u0, u1, luck) {
  const h = .62, w = h * .84; let n = 0; for (let u = u0 + .08; u + w < u1 - .05 && n < 5; u += w + .03, n++) { if (luck(92 + n) < .2) continue; const which = luck(95 + n) < .6 ? 4 : 5; note(which, u, 1.02 + (luck(98 + n) - .5) * .05, h); if (luck(101 + n) < .35) note(which === 4 ? 5 : 4, u + .02, 1.67, h); }
}
/** What stands in stuck-on letters low on a shop's glass, by trade: what is sold or done there, as such letters say all over the city. Invented; never a name. */
export const GLASS = { deli: ['COLD DRINKS · SANDWICHES · ATM', 'COFFEE · BAGELS · NEWSPAPERS', 'HOT FOOD · SALAD BAR'], market: ['FRESH MEAT · PRODUCE · DAIRY', 'WE DELIVER'], pizza: ['SLICES · PIES · HEROS', 'FREE DELIVERY', 'CATERING FOR ALL OCCASIONS'], food: ['LUNCH SPECIAL 11 - 3', 'TAKE OUT · CATERING', 'FREE DELIVERY'], cafe: ['ESPRESSO · TEA · PASTRIES', 'BREAKFAST ALL DAY'], bar: ['HAPPY HOUR 4 - 7', 'KITCHEN OPEN LATE'],
  hair: ['WALK-INS WELCOME', 'CUTS · SHAVES · FADES', 'COLOR · CUT · BLOW DRY'], spa: ['MANICURE · PEDICURE · WAXING', 'WALK-INS WELCOME'], laundry: ['WASH · DRY · FOLD', 'DROP OFF SERVICE', 'SAME DAY SERVICE'], wine: ['WINES · SPIRITS', 'WE DELIVER'], tools: ['KEYS MADE · PAINT · PLUMBING', 'HOUSEWARES · ELECTRICAL'], phones: ['REPAIRS · UNLOCKING · ACCESSORIES', 'WE FIX SCREENS'], office: ['NOTARY PUBLIC', 'FAX · COPIES · PASSPORT PHOTOS', 'WALK-INS WELCOME'],
  shoes: ['SHOE REPAIR · SHINE', 'NEW STYLES WEEKLY'], pharmacy: ['PRESCRIPTIONS', 'FREE DELIVERY'], clothes: ['NEW ARRIVALS', 'ALTERATIONS'], gifts: ['CARDS · BALLOONS · TOYS', 'GIFT WRAPPING'], florist: ['WEDDINGS · FUNERALS · DELIVERY', 'FRESH CUT DAILY'], books: ['NEW · USED · RARE', 'WE BUY BOOKS'] };
/** Which shops have people waiting at the door now and then, and how often (0 to 1 of them). */
export const WAITS = { cafe: .22, pizza: .20, food: .16 };

/** What a made-up board says under its word, by trade. Invented, like the word itself; telephone numbers are of the kind kept free for stories (555-01..). */
const SAID = { deli: ['COLD CUTS · COFFEE · LOTTO', 'OPEN 24 HOURS', 'SANDWICHES · SALADS · JUICE'], market: ['FRESH PRODUCE DAILY', 'FRUIT · VEGETABLES · DAIRY'], cafe: ['ESPRESSO · PASTRY', 'COFFEE ROASTERS'], food: ['LUNCH · DINNER', 'EAT IN · TAKE OUT'], pizza: ['BY THE SLICE', 'EAT IN · TAKE OUT'], bar: ['ALES · SPIRITS'], clothes: ['NEW ARRIVALS', 'MEN · WOMEN · KIDS'], gifts: ['CARDS · GIFTS · TOYS'], books: ['NEW · USED · RARE'], hair: ['WALK-INS WELCOME', 'CUTS · COLOR · STYLE'], spa: ['NAILS · WAX · MASSAGE'], laundry: ['WASH · DRY · FOLD', 'SAME DAY SERVICE'], wine: ['WINES · SPIRITS'], tools: ['KEYS MADE · PAINT · TOOLS'], phones: ['REPAIRS · ACCESSORIES', 'WE FIX SCREENS'], office: ['BY APPOINTMENT'], florist: ['FLOWERS FOR ALL OCCASIONS'], shoes: ['REPAIR · SHINE'], pharmacy: ['PRESCRIPTIONS'] };
const [BOLD, NARROW, SERIF, SCRIPT, FINE, SLAB] = [0, 1, 2, 3, 4, 5];   // the lettering of signs.js
/** The lettering on the board of a shop whose name is made up, in one of eight kinds, so that a row of them does not look printed in one go:
 *  0 the plain word; 1 the word over a line of what is sold; 2 painted letters with a shadow, as on old boards; 3 a slab or serif word between "EST." and a year; 4 a band along the foot with a line in the board's colour;
 *  5 script over a swash; 6 small spaced capitals between two fine rules; 7 narrow capitals over a telephone number. `flat(u, y, o)` is a place on the board from its middle, `half` and `h` its half width and height, `o` how far out its face is. */
export function board(signs, ink, text, look, colours, kind, luck, flat, N, S, half, h, o) {
  const says = SAID[kind], room = signs.letters.y < signs.letters.side * .8, B = room ? floor(luck(43) * 8) : 0, [ground, front] = colours, glow = look.made ? 1 : .35, z = o + .006, t = 1 / signs.letters.side, white = [t, t, t, t], lit = look.made === 1 ? .8 : .1;
  const bar = (u, U, y, Y, c, off = .002) => ink.quad([flat(u, y, z + off), flat(U, y, z + off), flat(U, Y, z + off), flat(u, Y, z + off)], white, N, c, 1, lit, S), write = (s, face, x, y, wide, tall, c = front, off = .004) => signs.write(ink, s, face, (q, v, d) => flat(x + q, y + v, d), N, { wide, tall, colour: c, glow, spot: S, off: z + off });
  const full = half * 2 - .4, big = look.made === 1 ? .56 : .50, line = says ? says[floor(luck(44) * says.length)] : '';
  if (B === 1 && line) { write(text, look.face, 0, .10, full, big * .72); bar(-half + .3, half - .3, -.115, -.103, front); write(line, NARROW, 0, -.25, full - .2, .125); }
  else if (B === 2) { const dark = ground.clone().multiplyScalar(.35), face = luck(45) < .5 ? SERIF : SLAB; write(text, face, .022, -.022, full, big, dark, .002); write(text, face, 0, 0, full, big); }
  else if (B === 3 && half > 1.5) { const face = luck(45) < .5 ? SLAB : SERIF, year = String(1921 + floor(luck(46) * 78)); write(text, face, 0, 0, full - 1.5, big); for (const [s, a, b] of [[-1, 'EST.', ''], [1, year, '']]) { write(a, face, s * (half - .46), -.02, .6, .15); bar(s * (half - .46) - .26, s * (half - .46) + .26, -.135, -.125, front); bar(s * (half - .46) - .26, s * (half - .46) + .26, .12, .13, front); } }
  else if (B === 4 && line) { const e = look.made === 1 ? .03 : 0; bar(-half + e, half - e, -h + e, -h + .25, front); write(text, look.face, 0, .11, full, big * .74); write(line, BOLD, 0, -h + .135, full - .2, .115, ground, .006); }
  else if (B === 5) { const long = write(text, SCRIPT, 0, .08, full, big * .9); bar(-long * .5, long * .5, -.27, -.235, front); bar(-long * .36, long * .5, -.315, -.30, front); }
  else if (B === 6) { const long = write(text, FINE, 0, 0, full, big * .5); for (const y of [.19, -.19]) bar(-long / 2 - .1, long / 2 + .1, y - .004, y + .004, front); }
  else if (B === 7) { write(text, NARROW, 0, .09, full, big * .8); write('TEL. 555-01' + String(10 + floor(luck(47) * 89)), NARROW, 0, -.26, full - .4, .12); }
  else write(text, look.face, 0, 0, full, big);
}
