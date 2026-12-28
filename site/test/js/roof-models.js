// The shapes of what stands on roofs, one for each kind, made to fit any size: every corner is given as a share of the thing's size plus some metres, so that a door stays a door on a wide lift house.
export const PATCH = 50, SPARE = 6, SIDE = 40 + 2 * SPARE;   // metres to a patch, patches kept around a square for buildings that reach over its edge, and patches on a side
export const SORT = { HOUSE: 0, UNIT: 1, COOLER: 2, CONDENSER: 3, SKYLIGHT: 4, CHIMNEY: 5, TANK: 6, PIPE: 7, CAP: 8, RUN: 9, DISH: 10 }, MADE_UP = 7;   // kinds from here on are never measured
export const OF = { WALL: 0, SLAB: 1, PANEL: 2, GRILLE: 3, FANS: 4, WOOD: 5, STEEL: 6, CONE: 7, DOOR: 8, GLASS: 9, BLACK: 10, WHITE: 11, BRICK: 12, CLAY: 13, LAMP: 14, ZINC: 15 };

/** Collects corners: share of the size (x, y, z), metres added, and a share of its smaller half for round parts; then what it is made of. A place is [share, metres]. */
class Model {
  constructor() { this.share = []; this.plus = []; this.of = []; }
  corner([x, y, z], of, ring = [0, 0]) { this.share.push(x[0], y[0], z[0]); this.plus.push(x[1], y[1], z[1]); this.of.push(ring[0], ring[1], of); }
  face(a, b, c, d, of) { for (const p of [a, b, c, a, c, d]) this.corner(p, of); return this; }
  /** Without "all" the bottom, which nobody sees, is left out. */
  box([x0, y0, z0], [x1, y1, z1], of, top = of) {
    const p = (i, j, k) => [i ? x1 : x0, j ? y1 : y0, k ? z1 : z0]; for (const [a, b] of [[[0, 0], [1, 0]], [[1, 0], [1, 1]], [[1, 1], [0, 1]], [[0, 1], [0, 0]]]) this.face(p(a[0], 0, a[1]), p(b[0], 0, b[1]), p(b[0], 1, b[1]), p(a[0], 1, a[1]), of);
    return top < 0 ? this : this.face(p(0, 1, 0), p(1, 1, 0), p(1, 1, 1), p(0, 1, 1), top);
  }
  /** A tube or cone: radii as shares of the size, or with `mid` around a place, of the smaller half. */
  tube(n, r0, r1, y0, y1, of, mid) {
    const at = (i, r, y) => { const a = i / n * 2 * Math.PI, x = Math.cos(a) * r, z = Math.sin(a) * r; return mid ? [[mid[0], y, mid[1]], [x, z]] : [[[x, 0], y, [z, 0]], [0, 0]]; }, put = v => this.corner(v[0], of, v[1]);
    for (let i = 0; i < n; i++) { const a = at(i, r0, y0), b = at(i + 1, r0, y0), c = at(i + 1, r1, y1), d = at(i, r1, y1); if (r0) [a, b, r1 ? c : d].forEach(put); if (r1) [a, c, d].forEach(put); } return this;
  }
}
const s = v => [v, 0], m = v => [0, v], full = [1, 0], both = (v, plus = 0) => [[-v, -plus], [v, plus]];
/** A box around the middle line: half width and depth as [share, metres], from y0 to y1. */
const block = (g, w, d, y0, y1, of, top) => g.box([[-w[0], -w[1]], y0, [-d[0], -d[1]]], [w, y1, d], of, top);
const rungs = (g, x, from, to, n) => { for (const z of [-.23, .19]) g.box([[x, .10], from, m(z)], [[x, .14], to, m(z + .04)], OF.STEEL); for (let i = 1; i < n; i++) { const y = [from[0] + (to[0] - from[0]) * i / n, from[1] + (to[1] - from[1]) * i / n], z = [y[0], y[1] + .03]; g.face([[x, .12], y, m(-.2)], [[x, .12], y, m(.2)], [[x, .12], z, m(.2)], [[x, .12], z, m(-.2)], OF.STEEL); } };

/** `fine` is for close by; the other one, for further off, has the outline and little more. */
export function model(kind, fine) {
  const g = new Model();
  if (kind === SORT.HOUSE) {   // the head of a staircase or a lift
    block(g, full, full, m(0), [1, -.12], OF.WALL, -1); block(g, [1, .10], [1, .10], [1, -.16], full, OF.SLAB); if (!fine) return g;
    g.box([m(-.54), m(0), full], [m(.54), m(2.16), [1, .05]], OF.STEEL); g.box([m(-.46), m(.05), full], [m(.46), m(2.08), [1, .08]], OF.DOOR); g.box([m(-.65), m(0), full], [m(.65), m(.12), [1, .6]], OF.SLAB); g.box([m(-.11), m(2.24), full], [m(.11), m(2.38), [1, .2]], OF.LAMP);
    g.box([[-1, -.06], [1, -1.15], m(-.5)], [s(-1), [1, -.45], m(.5)], OF.GRILLE); rungs(g, 1, m(.3), [1, .75], 9); g.tube(8, .10, .10, full, [1, .5], OF.ZINC, [s(-.45), s(-.4)]); g.tube(8, .20, .05, [1, .45], [1, .66], OF.ZINC, [s(-.45), s(-.4)]);
  } else if (kind === SORT.UNIT) {   // a packaged air conditioner on steel rails
    if (!fine) return block(g, full, full, m(0), full, OF.PANEL, OF.FANS);
    for (const z of [-.7, .7]) g.box([s(-1), m(0), [z, -.08]], [full, m(.26), [z, .08]], OF.STEEL); block(g, full, full, m(.26), [1, -.07], OF.PANEL, -1); block(g, [1, .04], [1, .04], [1, -.09], full, OF.ZINC, OF.FANS);
    const y = [[1, -.25], [.45, 0]], x = [s(-1), [-1, -.42]]; g.face([x[0], y[0], s(-.7)], [x[1], y[1], s(-.7)], [x[1], y[1], s(.5)], [x[0], y[0], s(.5)], OF.ZINC); g.face([x[0], y[1], s(-.7)], [x[1], y[1], s(-.7)], [x[1], y[1], s(.5)], [x[0], y[1], s(.5)], OF.GRILLE); for (const z of [-.7, .5]) g.face([x[0], y[0], s(z)], [x[1], y[1], s(z)], [x[0], y[1], s(z)], [x[0], y[1], s(z)], OF.ZINC);
    g.box([full, [.32, 0], s(-.45)], [[1, .5], [.8, 0], s(.25)], OF.ZINC); g.box([[1, .12], m(0), s(-.40)], [[1, .45], [.4, 0], s(.20)], OF.ZINC, -1);
  } else if (kind === SORT.COOLER) {   // a cooling tower: air goes in through its sides and out through the fans
    if (!fine) { block(g, full, full, m(0), [.55, 0], OF.GRILLE, -1); return block(g, full, full, [.55, 0], full, OF.PANEL, OF.FANS); }
    for (const x of [-.95, .95]) for (const z of [-.9, .9]) g.box([[x, -.09], m(0), [z, -.09]], [[x, .09], m(.6), [z, .09]], OF.STEEL); block(g, full, full, m(.5), [.5, 0], OF.GRILLE, -1); block(g, [1, .03], [1, .03], [.5, 0], [1, -.75], OF.PANEL, OF.ZINC);
    for (const x of [-.5, .5]) { g.tube(18, .94, .82, [1, -.75], full, OF.PANEL, [s(x), m(0)]); g.tube(18, .82, 0, [1, -.12], [1, -.12], OF.FANS, [s(x), m(0)]); } rungs(g, 1, m(.3), [1, .1], 9);
    for (const z of [-1, 1]) g.box([s(-1), [1, -.02], [z, -.02]], [full, [1, .02], [z, .02]], OF.STEEL); for (const x of [-1, 0, 1]) for (const z of [-1, 1]) g.box([[x, -.02], [1, -.75], [z, -.02]], [[x, .02], full, [z, .02]], OF.STEEL);
  } else if (kind === SORT.CONDENSER) {
    if (fine) for (const z of [-.7, .7]) g.box([[-1, -.12], m(0), [z, -.06]], [[1, .12], m(.12), [z, .06]], OF.STEEL); block(g, full, full, m(fine ? .12 : 0), [1, -.05], OF.GRILLE, -1); block(g, [1, .015], [1, .015], [1, -.06], full, OF.PANEL, OF.FANS);
    if (fine) g.box([[-.6, 0], m(.02), full], [[-.6, .07], m(.09), [1, 1.1]], OF.BLACK);
  } else if (kind === SORT.SKYLIGHT) {   // glass on a curb, sloping to four sides
    const y0 = [.45, 0], e = [1, .03], n = [-1, -.03], r = [s(.62), s(-.62)]; block(g, full, full, m(0), y0, OF.ZINC, -1); const a = [n, y0, n], b = [e, y0, n], c = [e, y0, e], d = [n, y0, e], p = [r[0], full, m(0)], q = [r[1], full, m(0)];
    g.face(a, b, p, q, OF.GLASS).face(c, d, q, p, OF.GLASS).face(b, c, p, p, OF.GLASS).face(d, a, q, q, OF.GLASS);
  } else if (kind === SORT.CHIMNEY) {
    block(g, full, full, m(0), [1, -.42], OF.BRICK, -1); block(g, [1, .07], [1, .07], [1, -.42], [1, -.27], OF.SLAB); for (const x of [-.45, .45]) if (fine) { g.tube(8, .42, .34, [1, -.27], full, OF.CLAY, [s(x), m(0)]); g.tube(8, .34, 0, [1, -.03], [1, -.03], OF.BLACK, [s(x), m(0)]); } else g.box([[x, -.13], [1, -.27], m(-.13)], [[x, .13], full, m(.13)], OF.CLAY);
  } else if (kind === SORT.TANK) {   // a wooden tank on a steel frame, held together by hoops
    const n = fine ? 24 : 12, low = [.34, 0], high = [.8, 0]; g.tube(n, 1, .96, low, high, OF.WOOD); g.tube(n, 1.09, 0, [.79, 0], full, OF.CONE); for (const x of [-.566, .566]) for (const z of [-.566, .566]) { const w = fine ? .09 : .13; g.box([[x, -w], m(0), [z, -w]], [[x, w], low, [z, w]], OF.STEEL, -1); } if (!fine) return g;
    g.tube(n, 1.09, .95, [.79, 0], [.79, 0], OF.CONE); g.tube(n, 1.02, 0, [.34, -.02], [.34, -.02], OF.WOOD); for (const z of [-.566, 0, .566]) g.box([s(-.95), [.34, -.30], [z, -.07]], [s(.95), [.34, -.02], [z, .07]], OF.STEEL); g.tube(8, .12, .12, m(0), low, OF.BLACK); g.tube(8, .10, .02, full, [1, .22], OF.CONE);
    for (const k of [-.566, .566]) for (const t of [-1, 1]) { const a = -.566 * t, b = .566 * t, y0 = m(.15), y1 = [.34, -.35]; g.face([[a, 0], [0, .11], s(k)], [[b, 0], [.34, -.39], s(k)], [[b, 0], y1, s(k)], [[a, 0], y0, s(k)], OF.STEEL).face([s(k), [0, .11], [a, 0]], [s(k), [.34, -.39], [b, 0]], [s(k), y1, [b, 0]], [s(k), y0, [a, 0]], OF.STEEL); } rungs(g, 1, m(.1), [.8, .1], 16);
  } else if (kind === SORT.PIPE) { g.tube(7, 1, 1, m(0), full, OF.BLACK).tube(7, 1, 0, [1, -.02], [1, -.02], OF.BLACK).tube(7, 2.6, 1, m(.01), m(.14), OF.ZINC); }
  else if (kind === SORT.CAP) { g.tube(9, .55, .55, m(0), [.62, 0], OF.ZINC).tube(9, 1, 1, [.55, 0], [.78, 0], OF.GRILLE).tube(9, 1.06, 0, [.78, 0], full, OF.ZINC); }
  else if (kind === SORT.RUN) { block(g, full, full, [.45, 0], full, OF.ZINC); for (const x of [-.95, -.48, 0, .48, .95]) g.box([[x, -.06], m(0), [-1, -.12]], [[x, .06], [.46, 0], [1, .12]], OF.STEEL); }
  else if (kind === SORT.DISH) { g.box([m(-.03), m(0), m(-.03)], [m(.03), [.6, 0], m(.03)], OF.STEEL); g.box([m(-.3), m(0), m(-.3)], [m(.3), m(.08), m(.3)], OF.SLAB); const at = (i, r, z) => { const a = i / 12 * 2 * Math.PI, y = Math.sin(a) * r; return [m(Math.cos(a) * r), [.68, y * .8], m(z - y * .55)]; }; for (let i = 0; i < 12; i++) g.face(at(i, 0, -.02), at(i, .38, .12), at(i + 1, .38, .12), at(i + 1, 0, -.02), OF.WHITE); }
  return g;
}
