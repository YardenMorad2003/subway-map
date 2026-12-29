// The finest shapes, for what stands within a few metres of the eye: the bikes for rent and their docks, bikes locked to a rack, the electric bike of somebody who delivers food, and more below.
// They are a third form beside the detailed and the cheap one of thing-shapes.js and thing-models.js, shown only from BEST metres, so that nothing gets heavier further away.
//
// As there: metres, x to the front of the thing, y up, z to the right. A bike stands along x with its front wheel near x = 0, so that it can be put at a dock or rack at the origin.
// The designs are simplified from what stands in New York. No maker's or sponsor's name or logo, no real number.
import { KINDS, MADE } from './thing-shapes.js';
import { SHARED, LOCKED, DOCK, BAGS, BOXES } from './thing-models.js';

const { MATT, PAINT, METAL, CHROME, SIGN, LENS, RUBBER, COAT } = MADE, { cos, sin, PI, hypot } = Math, WHITE = '#ffffff', BLACK = '#141516', STEEL = '#b9bec1';

/** A ring about the axis through (cx, cy) along z: `line` is its cut, [radius, z] points going round once, drawn from angle `from` to `to` in n steps. */
function ring(k, cx, cy, line, n, colour, made, from = 0, to = 2 * PI) {
  const mid = line.reduce((s, p) => s + p[0], 0) / line.length, zm = line.reduce((s, p) => s + p[1], 0) / line.length, at = (a, [q, z]) => [cx + q * cos(a), cy + q * sin(a), z];
  for (let i = 0; i < n; i++) { const a = from + (to - from) * i / n, b = from + (to - from) * (i + 1) / n, core = [cx + mid * cos((a + b) / 2), cy + mid * sin((a + b) / 2), zm]; for (let j = 0; j < line.length; j++) { const p = line[j], q = line[(j + 1) % line.length]; k.face([at(a, p), at(a, q), at(b, q), at(b, p)], Array.isArray(colour) ? colour[j] : colour, made, core); } }
}
/** A flat plate with the outline `points` ([x, y]) at z, as thick as `t`, seen from both sides. */
function plate(k, points, z, t, colour, made) {
  const mid = [points.reduce((s, p) => s + p[0], 0) / points.length, points.reduce((s, p) => s + p[1], 0) / points.length, z]; for (const d of [-1, 1]) k.face(points.map(([x, y]) => [x, y, z + d * t / 2]), colour, made, mid);
  for (let i = 0; i < points.length; i++) { const a = points[i], b = points[(i + 1) % points.length]; k.face([[...a, z - t / 2], [...a, z + t / 2], [...b, z + t / 2], [...b, z - t / 2]], colour, made, mid); }
}
const arc = (cx, cy, r, from, to, n) => Array.from({ length: n + 1 }, (_, i) => { const a = from + (to - from) * i / n; return [cx + r * cos(a), cy + r * sin(a)]; });

/** A wheel in the plane z = 0: a black tyre, a rim, spokes that cross, a hub. `hub`: its radius; `fat`: half the width of the tyre. */
function wheel(k, x, y, r, fat, hub, spokes = 16, N = 22) {
  const t = fat, h = t * 2.0;   // the tyre: flat on the tread, round on the shoulders
  ring(k, x, y, [[r, t * .5], [r - h * .34, t], [r - h * .85, t * .8], [r - h * .85, -t * .8], [r - h * .34, -t], [r, -t * .5]], N, [BLACK, '#2a2b2d', BLACK, '#2a2b2d', BLACK, '#202122'], RUBBER);
  const q = r - h; ring(k, x, y, [[q + .008, t * .7], [q - .013, t * .46], [q - .013, -t * .46], [q + .008, -t * .7]], N, STEEL, CHROME);
  for (let i = 0; i < spokes; i++) {   // from the flange of the hub, leaving it sideways, to the rim
    const side = i % 2 ? 1 : -1, a = i / spokes * 2 * PI, lean = (i % 4 < 2 ? 1 : -1) * 1.05, f = [x + hub * .9 * cos(a + lean), y + hub * .9 * sin(a + lean), side * (hub * .9 + .012)], e = [x + (q - .013) * cos(a), y + (q - .013) * sin(a), 0], d = [e[0] - f[0], e[1] - f[1]], l = hypot(...d), w = .0016, u = [-d[1] / l * w, d[0] / l * w];
    k.sheet([[f[0] - u[0], f[1] - u[1], f[2]], [f[0] + u[0], f[1] + u[1], f[2]], [e[0] + u[0], e[1] + u[1], 0], [e[0] - u[0], e[1] - u[1], 0]], '#c9cdd0', CHROME);
  }
  k.pipe([[x, y, -hub - .022], [x, y, -hub * .9 - .012], [x, y, hub * .9 + .012], [x, y, hub + .022]], [.008, hub, hub, .008], 7, '#a4a9ac', CHROME, 'ab');
}
/** A mudguard: a curved strip with its edges rolled in. */
function guard(k, x, y, r, half, from, to, n, colour, made) { ring(k, x, y, [[r, half * .55], [r - .016, half], [r - .03, half], [r - .008, 0], [r - .03, -half], [r - .016, -half], [r, -half * .55]], n, colour, made, from, to); }
/** A saddle: nose to the front (-x), wide at the back, on two rails. */
function saddle(k, x, y, wide, long, colour = BLACK) {
  const cut = (s, w, up, deep) => [[x + s, y + up, w * .55], [x + s, y + up - deep * .35, w], [x + s, y + up - deep, w * .7], [x + s, y + up - deep, -w * .7], [x + s, y + up - deep * .35, -w], [x + s, y + up, -w * .55]].reverse();
  k.loft([cut(-long * .56, .012, .012, .02), cut(-long * .5, .024, .022, .035), cut(-long * .2, .038, .020, .045), cut(long * .12, wide * .78, .028, .055), cut(long * .36, wide, .040, .06), cut(long * .48, wide * .8, .042, .055), cut(long * .52, wide * .4, .034, .04)], colour, RUBBER, 'ab');
  for (const z of [-.022, .022]) k.pipe([[x - long * .3, y - .025, z * .6], [x - long * .1, y - .05, z], [x + long * .25, y - .05, z], [x + long * .4, y - .02, z * 1.3]], .004, 4, STEEL, CHROME);
}
/** Cranks, pedals and a chainwheel about (x, y); the chain runs back to (bx, by) on the side `d`. */
function drive(k, x, y, bx, by, d, cover) {
  const turn = .9, arm = .165; k.pipe([[x, y, -.062], [x, y, .062]], .028, 7, '#55595c', METAL, 'ab');
  for (const s of [-1, 1]) { const ex = x + s * arm * cos(turn), ey = y - s * arm * sin(turn), z = s * .085; k.pipe([[x, y, s * .066], [x + s * .03 * cos(turn), y - s * .03 * sin(turn), z], [ex, ey, z + s * .004]], [.016, .013, .011], 6, '#9da2a5', CHROME, 'ab');
    k.box(ex - .045, ex + .045, ey - .011, ey + .011, z + s * .012 - (s < 0 ? .085 : 0), z + s * .012 + (s > 0 ? .085 : 0), '#1c1d1e', RUBBER); for (const e of [-1, 1]) k.box(ex + e * .046, ex + e * .0465, ey - .008, ey + .008, z + s * .03, z + s * .08, '#e39a1c', LENS, e > 0 ? 'x' : 'X'); }
  if (cover) return; const R = .092, r = .034, z = d * .052; ring(k, x, y, [[R, z + .002], [R - .016, z + .002], [R - .016, z - .002], [R, z - .002]], 14, '#8f9497', CHROME); for (let i = 0; i < 5; i++) { const a = i / 5 * 2 * PI + .3; k.sheet([[x + .02 * cos(a - .5), y + .02 * sin(a - .5), z], [x + .02 * cos(a + .5), y + .02 * sin(a + .5), z], [x + (R - .012) * cos(a + .09), y + (R - .012) * sin(a + .09), z], [x + (R - .012) * cos(a - .09), y + (R - .012) * sin(a - .09), z]], '#8f9497', CHROME); }
  ring(k, bx, by, [[r, z + .006], [r - .02, z + .006], [r - .02, z - .006], [r, z - .006]], 10, '#7d8285', CHROME);
  for (const s of [-1, 1]) k.sheet([[x, y + s * R - .004, z], [bx, by + s * r - .004, z], [bx, by + s * r + .004, z], [x, y + s * R + .004, z]], '#3d4042', METAL);
}

/** The heavy bike for rent: one thick bent beam to step through, mudguards, a skirt over the back wheel, a carrier in front. Its paint takes the colour of each bike. */
function rental(k) {
  const r = .33, fx = .18 + r, bx = fx + 1.10, X = x => fx + x, bb = [X(.60), .29], crown = [X(.072), .705], top = [X(.132), .945], bars = [X(.165), 1.075], frame = (p, w, n = 7, c = WHITE, m = COAT, lids = '') => k.pipe(p.map(v => v.length < 3 ? [...v, 0] : v), w, n, c, m, lids);
  wheel(k, fx, r, r, .026, .036); wheel(k, bx, r, r, .026, .052);
  // fork, head, stem
  k.both(() => frame([[fx, r, .062], [X(.012), .44, .060], [X(.045), .62, .052], [crown[0], crown[1], .034]], [.013, .015, .017, .019], 6, '#1d1f21', METAL, 'a')); frame([[crown[0] - .012, crown[1] - .03, -.05], [crown[0] - .012, crown[1] - .03, .05]], .021, 6, '#1d1f21', METAL, 'ab');
  frame([[crown[0] - .006, crown[1] - .02], [crown[0] + .004, crown[1] + .02], top, [top[0] + .006, top[1] + .025]], [.028, .037, .037, .030], 8, WHITE, COAT, 'ab'); frame([top, [X(.150), 1.02], bars], [.021, .020, .022], 8, '#232527', METAL, 'b');
  // the beam, and what carries the back wheel
  frame([[X(.118), .885], [X(.150), .80], [X(.205), .655], [X(.290), .50], [X(.400), .385], [X(.510), .320], bb], [.040, .044, .046, .046, .046, .046, .044], 8); frame([[X(.108), .80], [X(.17), .70], [X(.26), .58]], [.02, .03, .02], 6);
  frame([[bb[0] - .01, bb[1] - .01], [X(.66), .50], [X(.735), .755]], [.034, .031, .028], 7, WHITE, COAT, 'b'); frame([[X(.726), .725], [X(.742), .78]], .034, 7, '#1d1f21', METAL, 'ab'); frame([[X(.738), .765], [X(.792), .95]], .0155, 8, STEEL, CHROME);
  k.both(() => { frame([[bb[0], bb[1], .05], [X(.80), .30, .068], [bx, r, .074]], [.024, .021, .017], 6, WHITE, COAT, 'b'); frame([[X(.715), .70, .03], [X(.90), .50, .066], [bx, r, .074]], [.016, .014, .012], 6, WHITE, COAT, 'b'); });
  // the chain in its case, on the right
  plate(k, [...arc(bb[0], bb[1], .082, PI * .52, PI * 1.48, 6), ...arc(bx, r, .05, -PI * .48, PI * .48, 5)], .074, .02, WHITE, COAT); drive(k, bb[0], bb[1], bx, r, 1, true);
  // mudguards, and the skirt on both sides of the back wheel
  guard(k, fx, r, r + .036, .034, .42, 2.62, 8, '#1a1b1c', MATT); guard(k, bx, r, r + .036, .036, -.30, 2.72, 9, '#1a1b1c', MATT); k.both(() => frame([[fx, r, .066], [fx + (r + .03) * cos(.5), r + (r + .03) * sin(.5), .036]], .004, 4, STEEL, CHROME));
  k.both(() => { const a0 = -.02, a1 = 1.50, n = 8; for (let i = 0; i < n; i++) { const a = a0 + (a1 - a0) * i / n, b = a0 + (a1 - a0) * (i + 1) / n, p = (q, t, z) => [bx + q * cos(t), r + q * sin(t), z], lo = () => .19; k.face([p(lo(a), a, .041), p(r + .034, a, .039), p(r + .034, b, .039), p(lo(b), b, .041)], '#d9dcdf', COAT, [bx, r, 0]); } }); k.both(() => { for (let i = 0; i < 4; i++) { const a = .16 + .29 * i, b = a + .29, p = (q, t) => [bx + q * cos(t), r + q * sin(t), .044]; k.face([p(.255, a), p(.30, a), p(.30, b), p(.255, b)], '#b9bdc0', MATT, [bx, r, 0]); } });   /* a pale band where a sponsor's name would be: made up, no name */
  k.box(bx + r + .034, bx + r + .05, r - .02, r + .05, -.028, .028, '#b0161a', LENS, 'x'); k.box(bx + r + .028, bx + r + .036, r - .035, r + .065, -.034, .034, BLACK, MATT);
  // the carrier in front: a tray, a wall towards the bars with a lamp, two bent rails and a strap
  const fy = .835; k.box(X(-.285), X(.045), fy - .022, fy, -.135, .135, '#4b4f52', MATT); k.loft([[[X(-.30), fy - .02, .15], [X(-.30), fy - .02, -.15], [X(-.275), fy - .02, -.15], [X(-.275), fy - .02, .15]], [[X(-.335), fy + .17, .165], [X(-.335), fy + .17, -.165], [X(-.31), fy + .17, -.165], [X(-.31), fy + .17, .165]]], '#5f6366', MATT, 'ab', false, [X(-.30), fy + .08, 0]);
  k.both(() => { frame([[X(-.325), fy + .165, .158], [X(-.20), fy + .15, .160], [X(-.02), fy + .09, .150], [X(.05), fy + .0, .135]], .011, 6, '#5f6366', MATT, 'b'); frame([[X(-.30), fy - .015, .142], [X(.045), fy - .015, .142]], .011, 5, '#5f6366', MATT, 'ab'); });
  frame([[X(-.30), fy + .10, .16], [X(-.12), fy + .02, .05], [X(.03), fy + .0, -.12]], .006, 4, '#5d6163', RUBBER); k.box(X(-.345), X(-.336), fy + .03, fy + .075, -.07, .07, '#f4f1e3', SIGN, 'X'); k.box(X(-.34), X(-.33), fy + .015, fy + .09, -.085, .085, '#0f1011', MATT, 'X');
  k.box(X(-.34), X(-.05), .615, .66, -.03, .03, '#8b9093', METAL); frame([[X(-.06), .64], [X(.09), .76]], .016, 6, '#1d1f21', METAL);   // the wedge that goes into the dock
  // bars: bent back, a housing in the middle, grey grips, two brake levers, a bell
  k.both(() => { frame([[bars[0], bars[1], 0], [bars[0] + .01, bars[1] + .005, .10], [bars[0] + .07, bars[1] + .025, .22], [bars[0] + .16, bars[1] + .02, .29]], .0125, 7, '#232527', METAL); frame([[bars[0] + .135, bars[1] + .021, .272], [bars[0] + .25, bars[1] + .012, .305]], [.019, .0175], 8, '#74797c', RUBBER, 'ab'); frame([[bars[0] + .09, bars[1] + .012, .235], [bars[0] + .085, bars[1] - .02, .26], [bars[0] + .17, bars[1] - .03, .30]], .005, 4, '#2a2c2e', METAL, 'b'); });
  k.loft([[[bars[0] - .05, bars[1] - .03, .075], [bars[0] - .05, bars[1] - .03, -.075], [bars[0] + .045, bars[1] - .03, -.075], [bars[0] + .045, bars[1] - .03, .075]], [[bars[0] - .04, bars[1] + .03, .06], [bars[0] - .04, bars[1] + .03, -.06], [bars[0] + .04, bars[1] + .04, -.06], [bars[0] + .04, bars[1] + .04, .06]]], '#1b1c1e', MATT, 'ab', false, [bars[0], bars[1], 0]); k.face([[bars[0] - .03, bars[1] + .031, .04], [bars[0] + .03, bars[1] + .039, .04], [bars[0] + .03, bars[1] + .039, -.04], [bars[0] - .03, bars[1] + .031, -.04]], '#3a4d5c', MADE.GLASS, [bars[0], 0, 0]);
  k.turned(bars[0] + .05, -.15, [[.022, bars[1] + .02], [.022, bars[1] + .035], [.012, bars[1] + .047]], 8, STEEL, CHROME, 'b');
  saddle(k, X(.80), .975, .105, .29); frame([[X(.792), .93], [X(.80), .955]], .02, 6, '#1d1f21', METAL);
  k.pipe([[bb[0] + .09, bb[1] - .02, -.06], [bb[0] + .13, .16, -.13], [bb[0] + .15, .012, -.19]], .009, 5, '#2a2c2e', METAL, 'b');   // the stand
}

/** An ordinary city bike: a frame of thin tubes, a chain, brakes, a lamp and a reflector, a lock round frame and rack. */
function city(k, loaded) {
  const r = .345, fx = .18 + r, bx = fx + 1.02, X = x => fx + x, bb = [X(.60), .285], seat = [X(.745), .97], headLo = [X(.085), .60], headHi = [X(.13), .82], bars = [X(.155), .99], tube = (p, w, n = 7, c = WHITE, m = PAINT, lids = '') => k.pipe(p.map(v => v.length < 3 ? [...v, 0] : v), w, n, c, m, lids);
  wheel(k, fx, r, r, loaded ? .028 : .016, .022, 20); wheel(k, bx, r, r, loaded ? .028 : .016, loaded ? .075 : .026, 20);
  k.both(() => tube([[fx, r, .052], [X(.025), .44, .05], [headLo[0], headLo[1] - .02, .03]], [.009, .011, .013], 6, WHITE, PAINT, 'a')); tube([[headLo[0], headLo[1] - .03], headHi, [headHi[0] + .006, headHi[1] + .03]], .019, 8);
  tube([[headHi[0] - .004, headHi[1] - .02], [X(.70), .80]], .0145); tube([[headLo[0] + .008, headLo[1] + .02], bb], .017); tube([bb, [X(.705), .82]], .0155); tube([[X(.705), .80], seat], .0125, 7, STEEL, CHROME); tube([[X(.70), .805], [X(.712), .845]], .019, 7, '#222426', METAL, 'ab');
  k.both(() => { tube([[bb[0], bb[1], .035], [bx, r, .062]], [.011, .008], 6, WHITE, PAINT); tube([[X(.70), .78, .016], [X(.84), .58, .05], [bx, r, .062]], [.008, .0075, .007], 6, WHITE, PAINT); });
  tube([headHi, [X(.145), .93], bars], .011, 7, STEEL, CHROME); tube([[bars[0], bars[1], -.03], [bars[0] - .06, bars[1] - .0, 0], [bars[0], bars[1], .03]], .011, 5, '#222426', METAL);
  k.both(() => { tube([[bars[0] - .055, bars[1], 0], [bars[0] - .05, bars[1] + .005, .12], [bars[0] - .01, bars[1] + .025, .23], [bars[0] + .07, bars[1] + .03, .285]], .0105, 7, STEEL, CHROME); tube([[bars[0] + .02, bars[1] + .029, .262], [bars[0] + .13, bars[1] + .028, .30]], .016, 7, '#1c1d1e', RUBBER, 'ab'); tube([[bars[0] - .0, bars[1] + .018, .235], [bars[0] + .0, bars[1] - .012, .25], [bars[0] + .08, bars[1] - .018, .29]], .0045, 4, STEEL, CHROME, 'b'); });
  saddle(k, seat[0] + .01, seat[1] + .03, .075, .27, '#2a211b'); drive(k, bb[0], bb[1], bx, r, 1, false);
  // brakes with their cables, lamp, reflectors, a short mudguard behind the seat, a bottle cage
  for (const [x, y, s] of [[X(.03), r + .365, 1], [X(.80), .665, 1]]) { k.both(() => tube([[x, y, .018], [x - .008 * s, y - .03, .034], [x - .012, y - .075, .022]], .006, 4, STEEL, CHROME, 'b')); }
  tube([[bars[0] + .0, bars[1] - .012, .25], [X(.02), .95, .13], [X(.035), r + .37, .0]], .0028, 3, '#151617', MATT); tube([[bars[0] + .0, bars[1] - .012, -.25], [X(.10), .90, -.06], [X(.30), .815, -.02], [X(.68), .815, -.02], [X(.80), .68, .0]], .0028, 3, '#151617', MATT);
  k.pipe([[X(.045), .90, 0], [X(.0), .90, 0]], [.02, .026], 8, '#1c1d1e', MATT, 'a'); k.face(arc(0, 0, .024, 0, 2 * PI, 8).slice(0, 8).map(([a, b]) => [X(-.001), .90 + b, a]), '#f6f2df', SIGN, [X(.1), .9, 0]); k.box(X(.775), X(.785), .70, .74, -.025, .025, '#b0161a', LENS, 'x');
  guard(k, bx, r, r + .028, .024, .95, 2.5, 6, '#1d1e20', MATT); tube([[X(.34), .52, 0], [X(.40), .62, 0]], .036, 8, '#c8d2d6', MADE.CLEAR, 'b'); tube([[X(.40), .62, 0], [X(.415), .65, 0]], .016, 6, '#22313c', MATT, 'b');
  k.pipe([[bb[0] + .10, bb[1] - .0, -.05], [bb[0] + .17, .012, -.17]], .007, 5, '#8f9497', CHROME, 'b');
  if (!loaded) return;
  // What somebody who delivers food adds: a battery on the frame, a rack with a box that keeps food warm, mitts over the grips, a chain round the seat post, tape on the frame.
  k.put(X(.33), .50, 0, 0, () => k.loft([[[-.19, .215, .034], [-.19, .215, -.034], [-.13, .25, -.034], [-.13, .25, .034]], [[.13, -.19, .034], [.13, -.19, -.034], [.19, -.155, -.034], [.19, -.155, .034]]].map(q => q.reverse()), '#1b1c1e', MATT, 'ab', false, [0, .02, 0])); k.box(X(.25), X(.29), .64, .655, -.02, .02, '#58d17c', SIGN);
  const ry = r + .40; k.box(X(.72), bx + .22, ry, ry + .012, -.085, .085, '#222426', METAL); k.both(() => { tube([[bx, r, .07], [bx + .02, ry, .08]], .006, 4, '#222426', METAL); tube([[bx, r, .07], [bx + .17, ry, .08]], .006, 4, '#222426', METAL); tube([[X(.72), ry + .005, .08], [X(.71), .76, .02]], .006, 4, '#222426', METAL); });
  const b0 = X(.74), b1 = bx + .24, top = ry + .43; k.box(b0, b1, ry + .012, top, -.21, .21, WHITE, PAINT, 'y'); k.box(b0 - .006, b1 + .006, top - .05, top + .012, -.216, .216, '#18191a', MATT); for (const z of [-.2105, .2105]) k.box(b0 + .04, b1 - .04, ry + .10, ry + .14, z - .001, z + .001, '#d9dcdc', LENS, z > 0 ? 'z' : 'Z'); k.box(b1, b1 + .002, ry + .10, ry + .14, -.17, .17, '#d9dcdc', LENS, 'x'); k.box(b1 + .001, b1 + .012, ry + .03, ry + .07, -.04, .04, '#b0161a', LENS, 'x');
  k.both(() => k.loft([[[bars[0] + .20, bars[1] - .05, .25], [bars[0] + .20, bars[1] + .09, .25], [bars[0] + .20, bars[1] + .09, .37], [bars[0] + .20, bars[1] - .05, .37]], [[bars[0] + .03, bars[1] - .06, .21], [bars[0] + .03, bars[1] + .08, .21], [bars[0] + .03, bars[1] + .08, .37], [bars[0] + .03, bars[1] - .06, .37]], [[bars[0] - .04, bars[1] - .02, .24], [bars[0] - .04, bars[1] + .04, .24], [bars[0] - .04, bars[1] + .04, .33], [bars[0] - .04, bars[1] - .02, .33]]], '#17181a', RUBBER, 'ab', false, [bars[0] + .08, bars[1], .3]));
  for (const [a, b] of [[.22, .30], [.50, .56]]) { const at = t => [headHi[0] - .004 + (X(.70) - headHi[0]) * t, headHi[1] - .02 + (.80 - headHi[1] + .02) * t, 0]; k.pipe([at(a), at(b)], .0165, 7, a < .4 ? '#c9302a' : '#e8e4d8', MATT); }
  k.pipe([[X(.70), .70, .03], [X(.76), .62, .05], [X(.80), .70, .0], [X(.74), .78, -.04], [X(.70), .70, .03]], .011, 5, '#3a3d40', METAL);
}
/** A lock of the heavy U kind, hanging through the frame and round the rack. */
function lock(k) { k.pipe([[.02, .70, .10], [-.04, .68, .02], [-.07, .56, -.02], [.0, .50, -.03]], .0085, 5, '#222427', METAL); k.pipe([[.02, .70, .10], [.06, .58, .08], [.0, .50, -.03]], .0085, 5, '#222427', METAL); k.pipe([[.035, .725, .13], [.005, .675, .07]], .02, 6, '#d9a013', MATT, 'ab'); }

/** One place to lock a bike for rent: a plate on the ground, and a rounded post with the slot that holds the wedge of the bike, a slot for a key and two small lights. */
function dock(k) {
  const W = .36, grey = '#9da2a5', dark = '#24272a'; k.box(-.36, .55, 0, .04, -W, W, '#6d7174', METAL, 'y'); for (const z of [-W + .02, W - .02]) k.box(-.35, .54, .04, .047, z - .014, z + .014, '#55595c', MATT, 'y'); for (const [x, z] of [[-.3, -.3], [-.3, .3], [.48, -.3], [.48, .3]]) k.turned(x, z, [[.016, .04], [.016, .05], [.008, .054]], 6, '#8f9497', CHROME, 'b');
  const cut = (y, a, b, w) => { const c = .028; return [[b - c, y, w], [b, y, w - c], [b, y, -w + c], [b - c, y, -w], [a + c, y, -w], [a, y, -w + c], [a, y, w - c], [a + c, y, w]]; };
  k.loft([cut(.04, -.215, .14, .082), cut(.10, -.205, .15, .078), cut(.36, -.165, .155, .074), cut(.60, -.125, .13, .068), cut(.70, -.095, .085, .062), cut(.735, -.06, .04, .05)], grey, METAL, 'b', false, [0, .4, 0]);
  k.box(.152, .158, .58, .68, -.034, .034, dark, MATT, 'x'); k.box(.158, .162, .60, .66, -.022, .022, '#050505', MATT, 'x'); k.box(.153, .159, .40, .52, -.045, .045, dark, MATT, 'x');   // where the wedge goes in, and a dark panel under it
  k.face([[-.05, .737, .034], [.03, .737, .034], [.03, .737, -.034], [-.05, .737, -.034]], '#1d5fa8', MATT, [0, 0, 0]); k.box(-.035, -.015, .737, .742, .008, .022, '#58d17c', SIGN, 'y'); k.box(-.035, -.015, .737, .742, -.022, -.008, '#c9302a', LENS, 'y'); k.box(.0, .02, .737, .741, -.02, .02, '#0c0d0e', MATT, 'y');
  k.loft([cut(.0, -.24, .17, .10), cut(.045, -.235, .165, .095)], '#55595c', METAL, 'b', false, [0, -.4, 0]);
}

/** Its number in the data and lists. */
export const DELIVERY = KINDS.length; KINDS.push({ name: 'delivery bike', draw: (k, fine) => { const from = k.list.length; if (fine === 2) { city(k, true); for (const f of k.list.slice(from)) f.t = f.t.map(([x, y, z]) => [x - .52, y, z + .11]); } else KINDS[LOCKED].draw(k, fine ? 1 : 0); } });
const chance = i => { const v = Math.sin(i * 12.9898 + 4.1) * 43758.5453; return v - Math.floor(v); };
/** What stands on the sidewalk where goods are moved: a stack of empty pallets and one with a wrapped load (its tone is the thing's own). Made up. Its number in the data and lists. */
export const PALLETS = KINDS.length; KINDS.push({ name: 'pallets', draw: (k, fine) => {
  const W = ['#9c8a6c', '#8d7b5c', '#a8987c', '#80705a'], one = (y, tone) => { if (!fine) return; k.box(-.5, .5, y + .118, y + .142, -.6, .6, tone, MATT, 'y'); k.box(-.5, .5, y, y + .02, -.6, .6, tone, MATT, 'Y'); for (const z of [-.55, 0, .55]) k.box(-.5, .5, y + .02, y + .118, z - .045, z + .045, '#756650', MATT, 'yY'); };
  const n = 6; if (!fine) k.box(-.5, .5, 0, n * .144, -1.33, -.13, W[0], MATT, 'y'); else for (let i = 0; i < n; i++) k.put((chance(i) - .5) * .07, 0, -.73 + (chance(i + 7) - .5) * .08, (chance(i + 3) - .5) * .12, () => one(i * .144, W[i % 4]));
  k.put(.02, 0, .68, .05, () => { one(0, W[1]); if (!fine) k.box(-.5, .5, 0, .142, -.6, .6, W[1], MATT, 'y'); k.box(-.47, .47, .142, 1.12, -.56, .56, WHITE, PAINT, 'y'); if (fine) { k.box(-.42, .42, 1.12, 1.36, -.50, .34, WHITE, PAINT, 'y'); for (const z of [-.3, .3]) k.box(-.478, .478, .142, 1.125, z - .012, z + .012, '#1c1d1f', MATT, 'y'); k.box(-.475, -.47, .62, .86, -.2, .2, '#f1eee2', SIGN, 'X'); } });
} });
/** A wooden utility pole, as along nearly every street of New Jersey: a crossarm with three wires on top, two thicker cables lower down, a grey can on some, and the street's lamp on an arm.
 *  The wires hang from the pole half a lamp's distance to either side (lamps stand every 38 m, street-shapes.js), so those of one pole meet those of the next. All made up: no list says where poles stand. */
export const WOOD = KINDS.length; for (const ends of [0, 1, 2, 3]) KINDS.push({ name: 'wooden pole ' + ends, draw: (k, fine) => {   // WOOD + 1 with wires ahead (z > 0), + 2 with wires behind, + 3 with both: things.js hangs wires only towards a pole that is there, so none end in mid-air at a crossing
  const wood = '#5d4c3b', dark = '#1b1c1d', grey = '#878b8d', H = 10.6, L = 19, n = fine ? 6 : 2, wire = (x, y, sag, r) => { for (const d of [1, -1]) if (ends & (d > 0 ? 1 : 2)) k.pipe(Array.from({ length: n + 1 }, (_, i) => { const z = i / n * L * d; return [x, y - sag * (z / L) ** 2, z]; }), r, 3, dark, MATT); };
  k.turned(0, 0, [[.16, 0], [.11, H]], fine ? 8 : 4, wood, MATT, 'b'); k.box(-1.15, 1.15, H - .62, H - .50, -.05, .05, wood, MATT);
  for (const x of [-1.05, -.35, 1.05]) { if (fine) k.turned(x, 0, [[.04, H - .5], [.05, H - .38], [.02, H - .34]], 5, '#b9b6ab', MATT, 'b'); wire(x, H - .34, .55, fine ? .012 : .02); }
  wire(.14, 7.7, .7, fine ? .03 : .04); wire(.14, 6.9, .8, fine ? .022 : .03);
  if (fine) { k.turned(-.42, 0, [[.24, 8.3], [.24, 9.2], [.1, 9.3]], 8, grey, MATT, 'ab'); k.box(-.3, 0, 8.6, 8.7, -.03, .03, grey, MATT); }
  const arm = [[.1, 7.95, 0], [.9, 8.75, 0], [2.15, 9.03, 0]]; k.pipe(arm, .035, fine ? 6 : 3, grey, MATT); k.box(1.92, 2.74, 8.98, 9.08, -.14, .14, '#8d9193', MATT); k.face([[2.14, 8.955, -.10], [2.62, 8.94, -.115], [2.62, 8.94, .115], [2.14, 8.955, .10]], '#e9e4d4', MADE.LAMP);
} });
/** Stickers, as cover every box and pole in the city after a year: small slanted labels on the upright face at z (seen from that side) or, with `front`, at x. [along, height, width, tall, slant, colour]. Invented, with nothing written on them. */
export const stickers = (k, at, list, front) => { for (const [a, y, w, h, t, colour] of list) { const c = cos(t), n = sin(t), d = Math.sign(at) || 1, p = [[-w, -h], [w, -h], [w, h], [-w, h]].map(([u, v]) => [a + (u * c - v * n) / 2, y + (u * n + v * c) / 2]), q = p.map(([u, v]) => front ? [at, v, -u * d] : [u * d, v, at]); k.face(q, colour, SIGN); } };
/** Wheeled bins put out at the curb, as the city has asked of small houses since 2024: dark for trash, a blue lid for metal, glass and plastic, a brown one for food scraps. Sizes after the common 240 litre bin, 0.58 m wide and 1.07 m high;
 *  that they stand at a lamp, and how many, is made up. Last in the list, so that the numbers of the others stay. */
export const BINS = KINDS.length; KINDS.push({ name: 'wheeled bins', draw: (k, fine) => {
  const bin = (z, x, turn, body, lid, open) => k.put(x, 0, z, turn, () => {
    const ring = (y, a, b, o = 0) => [[o - a, y, b], [o + a, y, b], [o + a, y, -b], [o - a, y, -b]]; if (!fine) { k.loft([ring(.05, .25, .22), ring(1.0, .36, .29)], body, MATT, 'b'); k.box(-.38, .38, 1.0, 1.05, -.30, .30, lid, MATT, 'y'); return; }
    k.loft([ring(.05, .25, .22), ring(.16, .27, .235), ring(.92, .345, .28), ring(.94, .365, .295), ring(1.0, .365, .295)], body, COAT, 'a'); k.box(-.40, -.345, .93, .985, -.26, .26, body, MATT);   // the rim, and the bar the truck's lift takes
    const up = open ? .07 : 0; k.loft([[[-.385, 1.0, .31], [.385, 1.0 + up, .31], [.385, 1.0 + up, -.31], [-.385, 1.0, -.31]], [[-.385, 1.035, .31], [.385, 1.035 + up, .31], [.385, 1.035 + up, -.31], [-.385, 1.035, -.31]], [[-.33, 1.065, .26], [.33, 1.065 + up, .26], [.33, 1.065 + up, -.26], [-.33, 1.065, -.26]]], lid, COAT, 'ab', false, [0, 1.03, 0]); k.box(.385, .41, 1.005 + up, 1.03 + up, -.12, .12, lid, MATT, 'x');
    k.pipe([[-.40, 1.0, -.20], [-.47, .985, -.20], [-.47, .985, .20], [-.40, 1.0, .20]], .014, 5, body, MATT); for (const d of [-1, 1]) k.pipe([[-.27, .10, d * .225], [-.27, .10, d * .275]], .10, 8, '#17181a', RUBBER, 'ab');   /* not both(): that mirrors after put() has moved the bin */ k.pipe([[-.27, .10, -.225], [-.27, .10, .225]], .012, 4, '#55595c', METAL);
    k.box(.3, .318, .52, .66, -.10, .10, '#e9e6da', MATT, 'x'); for (const y of [.30, .42]) k.box(.262, .29, y, y + .012, -.2, .2, '#1d1f21', MATT, 'x');
  });
  bin(-.36, 0, .06, '#2c2e30', '#2c2e30'); bin(.34, .03, -.09, '#2f3133', '#1f4f8f', true); bin(1.02, -.02, .2, '#4a3524', '#5a3d26');
} });
/** Steel barriers of the kind that line a busy curb for a parade or a queue: two hooked together, the second a little out of line. 2.3 m long and 1.1 m high as they commonly are; where they stand is made up. */
export const CROWD = KINDS.length; KINDS.push({ name: 'crowd barriers', draw: (k, fine) => {
  const steel = '#9da2a5', L = 1.15, one = () => { if (!fine) { for (const y of [.20, 1.09]) k.box(-.02, .02, y - .02, y + .02, -L, L, steel, METAL, 'zZ'); for (let i = 0; i < 5; i++) { const z = -L + i * L / 2; k.box(-.015, .015, i % 4 ? .2 : 0, 1.09, z - .015, z + .015, steel, METAL, 'yY'); } return; }   /* from afar the frame and a few bars: a whole sheet would be a wall */
    k.pipe([[0, .16, -L], [0, 1.08, -L], [0, 1.1, -L + .03], [0, 1.1, L - .03], [0, 1.08, L], [0, .16, L]], .019, 5, steel, METAL); k.pipe([[0, .20, -L], [0, .20, L]], .016, 4, steel, METAL);
    for (let i = 1; i < 16; i++) { const z = -L + i * 2 * L / 16; k.box(-.007, .007, .20, 1.09, z - .007, z + .007, steel, METAL, 'yY'); }
    for (const z of [-L + .28, L - .28]) { k.box(-.28, .28, 0, .012, z - .03, z + .03, '#7d8285', METAL, 'y'); k.box(-.012, .012, .012, .2, z - .02, z + .02, '#7d8285', METAL, 'yY'); } k.box(-.004, .004, .62, .80, -.16, .16, '#e8e5d8', SIGN); };
  k.put(0, 0, -1.19, 0, one); k.put(.05, 0, 1.17, -.07, one);
} });
/** The olive green box that stands beside some mailboxes: carriers pick up their bundles from it, nobody posts a letter there. The body of the mailbox without a slot, with one door and its lock in front. Which mailboxes have one is made up. */
export const RELAY = KINDS.length; KINDS.push({ name: 'relay box', draw: (k, fine) => {
  const w = .265, D = .25, y0 = .14, y1 = .98, green = '#4d573a', dark = '#333b27', n = fine ? 10 : 4, side = [[D, y0], ...Array.from({ length: n + 1 }, (_, i) => { const a = i / n * PI; return [D * cos(a), y1 + D * sin(a)]; }), [-D, y0]];
  for (let i = 1; i < side.length; i++) k.face([[...side[i - 1], w], [...side[i - 1], -w], [...side[i], -w], [...side[i], w]], green, PAINT); for (const d of [1, -1]) k.face(side.map(p => [...p, d * w]), green, PAINT, [0, .6, 0]); k.face([[-D, y0, -w], [D, y0, -w], [D, y0, w], [-D, y0, w]], dark, MATT);
  for (const x of [-D + .03, D - .03]) for (const z of [-w + .03, w - .03]) k.box(x - .025, x + .025, 0, y0, z - .025, z + .025, dark, MATT, 'yY'); if (!fine) return;
  k.box(D, D + .008, .24, .94, -w + .04, w - .04, '#566141', PAINT, 'x'); k.box(D + .008, D + .02, .56, .62, w - .12, w - .07, '#8d9499', METAL, 'x'); k.box(D + .02, D + .024, .58, .60, w - .10, w - .09, '#15171a', MATT, 'x'); for (const y of [.30, .86]) k.box(D + .008, D + .016, y, y + .05, -w + .04, -w + .07, '#8d9499', METAL, 'x');
  k.box(-D - .008, D + .008, y0, y0 + .035, -w - .008, w + .008, green, PAINT); for (const x of [-D + .03, D - .03]) for (const z of [-w + .03, w - .03]) k.box(x - .05, x + .05, 0, .012, z - .05, z + .05, '#5e6468', METAL, 'y');

  stickers(k, w + .004, [[-.08, .78, .11, .07, .12, '#e9e4d0'], [.09, .62, .07, .07, -.2, '#d8372e'], [-.02, .47, .13, .05, .05, '#1b1b1b'], [.12, .86, .06, .09, .3, '#f0c419']]); stickers(k, -w - .004, [[.05, .70, .12, .08, -.1, '#2f6fb5'], [-.1, .52, .08, .08, .25, '#e9e4d0'], [.02, .88, .09, .04, 0, '#3fa35c']]); stickers(k, D + .011, [[-.05, .74, .1, .06, .1, '#e9e4d0'], [.08, .40, .07, .1, -.15, '#c9c22a']], true);
} });
/** A parked moped of the step-through kind that delivers much of the city's food: small wheels, a leg shield, a long seat and a box on the tail. Its paint is the thing's own tone. 1.8 m long; sizes by eye, no maker's design, and where they stand is made up. */
export const MOPED = KINDS.length; KINDS.push({ name: 'moped', draw: (k, fine) => k.put(0, 0, 0, PI / 2, () => {
  const dark = '#1b1c1e', grey = '#6d7275'; if (!fine) { k.box(-.7, .45, .28, .78, -.15, .15, WHITE, PAINT, 'y'); k.box(-.95, -.6, .82, 1.12, -.2, .2, dark, MATT, 'y'); for (const x of [-.62, .62]) k.box(x - .2, x + .2, 0, .44, -.05, .05, dark, MATT, 'y'); k.box(.40, .50, .44, 1.05, -.05, .05, grey, MATT, 'y'); return; }
  for (const x of [-.62, .62]) { k.pipe([[x, .22, -.055], [x, .22, .055]], .22, 12, '#17181a', RUBBER, 'ab'); k.pipe([[x, .22, -.062], [x, .22, .062]], .10, 8, '#9a9fa2', METAL, 'ab'); }
  const ring = (x, y, Y, w) => [[x, y, w], [x, Y, w], [x, Y, -w], [x, y, -w]]; k.loft([ring(-.74, .52, .70, .10), ring(-.60, .40, .74, .16), ring(-.10, .30, .72, .17), ring(-.02, .24, .40, .16)], WHITE, COAT, 'ab', false, [-.4, .5, 0]); k.box(-.04, .38, .24, .31, -.16, .16, WHITE, COAT);   // the body under the seat, and the floor for the feet
  k.loft([ring(.34, .26, .60, .20), ring(.44, .34, .98, .17), ring(.50, .50, .98, .13)], WHITE, COAT, 'ab', false, [.42, .6, 0]); k.box(.50, .535, .80, .92, -.07, .07, '#f3f1e6', LENS, 'x'); k.box(.50, .76, .44, .49, -.07, .07, WHITE, COAT);   // the leg shield with the headlamp, the front mudguard
  for (const d of [-1, 1]) { k.pipe([[.47, .95, d * .075], [.62, .22, d * .075]], .016, 5, grey, METAL); k.pipe([[.44, 1.06, d * .08], [.42, 1.07, d * .33]], .014, 5, dark, RUBBER, 'b'); k.pipe([[.43, 1.07, d * .22], [.40, 1.24, d * .27]], .006, 4, dark, MATT); k.box(.385, .395, 1.21, 1.28, d * .27 - .05, d * .27 + .05, dark, MATT); k.box(.395, .398, 1.215, 1.275, d * .27 - .045, d * .27 + .045, '#b9c4cc', CHROME, 'x'); }
  k.pipe([[.46, .98, 0], [.44, 1.06, 0]], .022, 6, dark, MATT); k.box(.36, .46, 1.04, 1.10, -.08, .08, dark, MATT); k.box(-.56, -.03, .72, .80, -.15, .15, '#232426', RUBBER, 'y'); k.box(-.86, -.44, .455, .49, -.07, .07, dark, MATT);   // the stem and the dials, the seat, the rear mudguard
  k.box(-.76, -.735, .58, .65, -.07, .07, '#9c1f1c', MADE.TAIL, 'X'); k.box(-.875, -.87, .50, .59, -.08, .08, '#f2efe4', SIGN, 'X'); k.box(-.97, -.60, .82, 1.13, -.21, .21, dark, MATT); k.box(-.975, -.97, .90, .94, -.16, .16, '#c9c22a', SIGN, 'X'); k.box(-.90, -.66, .78, .82, -.12, .12, grey, METAL, 'yY');   // tail lamp, plate, the box and its rack
  k.pipe([[-.2, .26, .12], [-.26, .0, .26]], .012, 4, grey, METAL); k.box(-.32, -.20, 0, .012, .22, .30, grey, METAL, 'y');
}) });
/** The orange bin for food scraps that the city has put at street corners since 2023: a steel box with a sloping top, a drawer one pulls open and a panel that tells what goes in (blank here). 0.65 m wide and 1.2 m high by eye; which corners have one is made up. */
export const SCRAPS = KINDS.length; KINDS.push({ name: 'food scrap bin', draw: (k, fine) => {
  const o = '#e2701d', dark = '#2a2c2e', w = .325, d = .28, side = [[d, .06], [d, .98], [d - .12, 1.2], [-d, 1.2], [-d, .06]]; for (const z of [w, -w]) k.face(side.map(p => [...p, z]), o, fine ? COAT : PAINT, [0, .6, 0]); for (let i = 1; i < side.length; i++) k.face([[...side[i - 1], w], [...side[i - 1], -w], [...side[i], -w], [...side[i], w]], o, fine ? COAT : PAINT, [0, .6, 0]);
  k.box(-d + .02, d - .02, 0, .06, -w + .02, w - .02, dark, MATT, 'yY'); if (!fine) return;
  k.box(d, d + .012, .62, .94, -w + .05, w - .05, '#c9601a', COAT, 'x'); k.pipe([[d + .012, .86, -.14], [d + .05, .855, -.12], [d + .05, .855, .12], [d + .012, .86, .14]], .011, 5, dark, MATT); k.box(d, d + .006, .14, .54, -w + .06, w - .06, '#f1ede0', SIGN, 'x'); k.box(d + .006, d + .008, .44, .50, -w + .09, w - .09, '#3f8f4f', SIGN, 'x'); for (let i = 0; i < 3; i++) k.box(d + .006, d + .008, .20 + i * .07, .235 + i * .07, -w + .09, w - .14 - i * .04, '#6f7780', SIGN, 'x');
  k.box(-.10, .10, 1.2, 1.215, -.12, .12, dark, MATT, 'y'); k.box(d - .11, d - .09, 1.19, 1.21, -w + .04, w - .04, dark, MATT); stickers(k, w + .004, [[-.03, .80, .1, .07, .1, '#e9e4d0'], [.06, .45, .07, .07, -.25, '#1b1b1b']]);
} });
/** Is a place, in the map's metres, in New Jersey, and not in the middle of Hoboken, Jersey City or Newark, where the wires lie under the street? The line follows the middle of the Hudson, the Kill van Kull and the Arthur Kill roughly. */
export function wired(x, y) {
  const lon = -73.95 + x / 84478, lat = 40.73 + y / 111049, line = [[40.5, -74.25], [40.64, -74.2], [40.645, -74.045], [40.7, -74.045], [40.7, -74.027], [40.75, -74.015], [40.8, -73.984], [40.85, -73.954], [41., -73.89]]; let west = -74.3;
  for (let i = 0; i < line.length - 1; i++) { const [a, p] = line[i], [b, q] = line[i + 1]; if (lat >= a && lat <= b) west = b > a ? p + (q - p) * (lat - a) / (b - a) : q; }
  if (lat > 41. || lon > west) return false; return !(lat > 40.708 && lat < 40.758 && lon > -74.05) && !(lat > 40.728 && lat < 40.746 && lon > -74.182 && lon < -74.158);
}
/** From how many metres each kind shows its finest shape, the third one (things.js): what `draw(k, 2)` gives. Few kinds have one, and never more than 96 of a kind are drawn so. */
export const BEST = [];
const finest = (kind, from, fresh, more) => { const old = KINDS[kind].draw; BEST[kind] = from; KINDS[kind].draw = (k, fine) => { if (fine === 2) fresh(k, old); else { old(k, fine); if (!fine) more?.(k); } }; };
/** What the far form of a bike for rent needs so that it does not change when one comes near: the carrier and the skirt. */
function hint(k) {
  const r = .33, fx = .18 + r, bx = fx + 1.10; k.box(fx - .33, fx + .04, .82, 1.0, -.15, .15, '#6a6e71', MATT, 'Y'); k.both(() => { const p = arc(bx, r, r + .03, 0, 1.5, 2), q = arc(bx, r, .19, 1.5, 0, 1); k.face([...p, ...q].map(v => [...v, .04]), '#d9dcdf', COAT, [bx, r, 0]); });
}
BEST[DELIVERY] = 11; finest(SHARED, 11, rental, hint); finest(LOCKED, 11, k => { const from = k.list.length; city(k); for (const f of k.list.slice(from)) f.t = f.t.map(([x, y, z]) => [x - .52, y, z + .11]); lock(k); }); finest(DOCK, 14, dock);

// --- what stands at every corner ------------------------------------------------------------------------------------------
/** A hydrant of the city's usual kind: a round barrel with a bonnet, three outlets with caps on chains, bolts round the flanges. */
function hydrant(k) {
  const iron = '#1f2123', cap = '#a3a7a8', n = 18;
  k.turned(0, 0, [[.17, 0], [.17, .04], [.128, .048], [.118, .09], [.108, .14], [.104, .44], [.112, .475], [.118, .50]], n, iron, MATT); k.turned(0, 0, [[.152, .50], [.156, .522], [.152, .545]], n, iron, MATT, 'ab');
  k.turned(0, 0, [[.13, .545], [.129, .585], [.118, .63], [.096, .668], [.066, .692], [.034, .703]], n, cap, PAINT, 'b'); k.turned(0, 0, [[.03, .70], [.03, .72], [.024, .765]], 5, cap, METAL, 'b', .3);
  for (let i = 0; i < 8; i++) { const a = (i + .5) / 8 * 2 * PI; k.turned(.139 * cos(a), .139 * sin(a), [[.011, .545], [.011, .562]], 6, '#4d5052', METAL, 'b'); k.turned(.15 * cos(a), .15 * sin(a), [[.012, .04], [.012, .058]], 6, '#3a3c3e', METAL, 'b'); }
  const spout = (turn, y, r, out) => k.put(0, 0, 0, turn, () => { const ring = (q, d, m = 12) => Array.from({ length: m }, (_, i) => { const a = i / m * 2 * PI; return [d, y + q * sin(a), -q * cos(a)]; }); k.loft([ring(r, .08), ring(r, out - .05), ring(r * 1.16, out - .05)], iron, MATT);
    k.loft([ring(r * 1.25, out - .055, 8), ring(r * 1.25, out - .012, 8), ring(r * 1.05, out, 8)], cap, PAINT, 'b'); k.loft([ring(r * .40, out, 5), ring(r * .40, out + .032, 5)], cap, METAL, 'b');
    k.pipe([[out - .03, y - r * 1.2, 0], [out - .05, y - r * 1.9, .01], [.125, y - r * 2.0, .02], [.108, y - r * 1.2, .01]], .0035, 3, '#3b3d3f', METAL); });
  spout(0, .395, .064, .22); spout(PI / 2, .41, .043, .195); spout(-PI / 2, .41, .043, .195);
  for (let i = 0; i < 3; i++) k.put(0, 0, 0, PI + (i - 1) * .7, () => k.box(.104, .109, .16, .30, -.012, .012, '#2a2c2e', MATT, 'x'));   // raised letters and ribs at the back
}
/** What a lamp post or the mast of a signal shows from a step away: a round foot with nuts, a small door, a strap with the remains of stickers and tape. `r`: the radius of the post at knee height. */
function footing(k, base, pole, seed, door) {
  const n = 16, grey = '#7d8284', wide = 1.05, top = base.at(-1)[1], r = pole(1.5) * wide; k.turned(0, 0, [...base.map(([q, y]) => [q * wide, y]), [pole(top + .04) * wide, top + .04], [pole(2.4) * wide, 2.4], [pole(2.42) * .99, 2.42]], n, grey, MATT, '', PI / 8);
  for (let i = 0; i < 4; i++) { const a = i * PI / 2 + PI / 4, q = base[0][0] * .9; k.turned(q * cos(a), q * sin(a), [[.019, base[1][1] * wide], [.019, base[1][1] * wide + .027], [.009, base[1][1] * wide + .033]], 6, '#5b5f61', METAL, 'b'); }
  if (door) k.put(0, 0, 0, PI * .5, () => { k.box(.15, .168, .25, .50, -.055, .055, '#6c7072', MATT, 'x'); k.box(.168, .173, .36, .39, .03, .045, '#3f4244', METAL, 'x'); });
  const tones = ['#c8c5ba', '#b33a2c', '#d7b23a', '#2d5d8a', '#e6e3d8', '#3c7d4c']; for (let i = 0; i < 4; i++) { const a = seed + i * 1.9, y = 1.15 + ((seed * 7 + i * 3) % 5) * .17, w = .028 + (i % 2) * .014, h = .05 + (i % 3) * .022, q = pole(y) * wide * 1.012; k.put(0, 0, 0, a, () => k.face([[q, y, w], [q, y, -w], [q, y + h, -w], [q, y + h, w]], tones[(i + seed * 3 | 0) % 6], MATT)); }
  k.turned(0, 0, [[pole(2.05) * wide * 1.03, 2.05], [pole(2.075) * wide * 1.03, 2.075]], n, '#b9bdbd', CHROME, '', PI / 8); return r;
}
const stand = r => [[r * 2.1, 0], [r * 2.1, .08], [r * 1.55, .18], [r * 1.4, .75], [r * 1.02, .92]], taper = (r0, y0, r1, y1) => y => r0 + (r1 - r0) * Math.min(1, Math.max(0, (y - y0) / (y1 - y0)));
/** The button for those who wait to cross, with its plate. */
function button(k, r, turn) { k.put(0, 0, 0, turn, () => { k.box(r - .01, r + .07, 1.02, 1.20, -.055, .055, '#d9a013', MATT, 'x'); k.pipe([[r + .07, 1.08, 0], [r + .084, 1.08, 0]], .022, 8, STEEL, CHROME, 'b'); k.box(r + .004, r + .012, 1.24, 1.44, -.065, .065, '#e9e7dc', MATT, 'x'); k.box(r + .012, r + .014, 1.34, 1.40, -.04, .04, '#1d1e20', MATT, 'x'); k.box(r + .012, r + .014, 1.27, 1.31, -.02, .03, '#1d1e20', MATT, 'x'); }); }
finest(3, 13, hydrant); finest(0, 14, (k, old) => { old(k, 1); footing(k, [[.215, 0], [.215, .10], [.165, .20], [.15, .55], [.108, .72]], taper(.105, .5, .052, 8.05), 1.3, true); });
finest(1, 14, (k, old) => { old(k, 1); const p = taper(.10, .8, .075, 6.75); footing(k, stand(.105), p, 2.1); button(k, p(1.1) * 1.05, -PI / 2); }); finest(2, 14, (k, old) => { old(k, 1); const p = taper(.075, .7, .06, 3.95); footing(k, stand(.078), p, .4); button(k, p(1.1) * 1.05, PI * .75); });
finest(BAGS, 12, (k, old) => old(k, 2)); finest(BOXES, 12, (k, old) => old(k, 2));
