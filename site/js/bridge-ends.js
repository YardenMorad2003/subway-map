// What stands under the roads that lead onto the great bridges (round six, job 152). The city's plan gives these approaches only as raised decks, which bridge-shapes.js sets on steel posts like any raised highway.
// Here the approaches of the Brooklyn Bridge and the Manhattan end of the Queensboro become what they are, walls of stone with a row of arches, and the steel of the others takes the paint of its bridge.
//
// Measured (bridge-ends-data.js, by tools/bridges/ends.py): where the deck runs, how wide and how high it is, and the streets of the plan that pass below; an arch over such a street is open.
// By eye, after the survey's photographs (Library of Congress, HAER NY-18, NY-127, NY-19): that there are arches, their rhythm of about 11 m, piers, cornice and parapet. Which arches are closed is not known:
// all others are shown closed with a dark wall set back, so a street the plan does not know ends at such a wall.
import { MEASURED } from './bridge-ends-data.js';
const { min, max, abs, round, hypot, sqrt } = Math;

/** What each approach is: `stone` from s to s (in the bridge's coordinates) with its colours, `steel` with the paint of the posts and girders there. `glass`: arches closed with windows, as the market below the Queensboro. */
const KIND = {
  'Brooklyn-1': { stone: [-940, -547], tones: ['#79716a', '#8e867c', '#3b3733'], more: [-585, -690, -745, -905] },   // more: streets that pass below and that the plan lacks there, from memory of the place: Water, Rose, William Street, Park Row's lanes
  'Brooklyn1': { stone: [547, 830], tones: ['#79716a', '#8e867c', '#3b3733'], more: [575, 700] },   // Front or York Street, Washington Street
  'Manhattan-1': { steel: [-830, -460], paint: '#42525f', stone: [-1040, -830], tones: ['#8f8a80', '#a39d92', '#3d3a36'] },
  'Manhattan1': { steel: [460, 900], paint: '#42525f' },
  'Williamsburg-1': { steel: [-900, -430], paint: '#727a7f' }, 'Williamsburg1': { steel: [430, 900], paint: '#727a7f' },
  'Queensboro-1': { stone: [-790, -568], tones: ['#9a8f7f', '#aea392', '#2a3134'], glass: [-668, -568], bay: 12.5 },
  'Queensboro1': { steel: [570, 1100], paint: '#6d675d' },
};
const LIST = MEASURED.map(m => ({ ...m, ...KIND[m.name + m.side] })).filter(m => m.stone || m.steel);
const so = (m, x, y) => [(x - m.at[0]) * m.way[0] + (y - m.at[1]) * m.way[1], -(x - m.at[0]) * m.way[1] + (y - m.at[1]) * m.way[0]];
/** The deck of an approach at s: [one edge, the other, height]. Where a ramp joins, the plan's outline bulges; the narrower of the neighbours is the road itself. */
function deck(m, s) {
  const r = m.rows, x = max(0, min(r.length - 1.001, (s - r[0][0]) / 10)), i = Math.floor(x), t = x - i, a = r[i], b = r[i + 1], lo = k => max(...[k - 1, k, k + 1].map(j => r[max(0, min(r.length - 1, j))][1])), hi = k => min(...[k - 1, k, k + 1].map(j => r[max(0, min(r.length - 1, j))][2]));
  return [lo(i) + (lo(i + 1) - lo(i)) * t, hi(i) + (hi(i + 1) - hi(i)) * t, a[3] + (b[3] - a[3]) * t];
}

/** The Manhattan Bridge's entrance at the Bowery: an arch of pale granite through which the road passes, and a colonnade that curves forward from it on both sides and ends in two pylons.
 *  Where it stands is read from the deck's landing (ARCH: s, o). Its sizes are by eye after photographs, not measured: the arch about 24 m wide and 17 m high, columns of 9.5 m. */
const ARCH = [-1052, 1];
function entrance(g, fine, { STONE }) {
  const [S, M] = ARCH, stone = '#a39c8f', light = '#b0a99c', shade = '#8d867a'; g.color(stone, STONE);
  g.wall([[M - 12, -.3], [M + 12, -.3], [M + 12, 13.4], [M - 12, 13.4]], [g.arch(M, 5.6, .03, 6.6, 12.0, false, fine ? 12 : 6)], S, 8.4);
  g.color(light, STONE); g.block(S, M, 13.4, 14.2, 9.6, 25.4); g.block(S, M, 14.2, 17, 7.6, 16, 7.2, 15.4); g.block(S, M, 17, 17.5, 8.2, 16.8);   // cornice and attic
  for (const e of [-1, 1]) for (const o of [-10.4, -7.2, 7.2, 10.4]) { g.color(light, STONE); g.block(S + e * 4.5, M + o, 1.6, 12.6, .95, .95, .8, .8, false); g.color(shade, STONE); g.block(S + e * 4.5, M + o, -.3, 1.6, 1.4, 1.4); g.block(S + e * 4.5, M + o, 12.6, 13.4, 1.3, 1.3); }   // columns before both faces
  for (const q of [-1, 1]) {
    const at = t => [S - 4 - 25 * (1 - Math.cos(t * 1.5)), M + q * (13.2 + 20 * Math.sin(t * 1.5))], n = 7, top = 9.5; let was = at(0);
    for (let k = 0; k <= n; k++) {
      const p = at(k / n); if (k) { g.color(light, STONE); g.beam([was[0], was[1], top + .75], [p[0], p[1], top + .75], 1.5, 1.5, null, false); if (fine) { g.color(stone, STONE); g.beam([was[0], was[1], top + 1.95], [p[0], p[1], top + 1.95], .5, .9, null, false); } }
      for (const e of fine ? [-.5, .5] : [0]) { const dx = p[0] - S + 22, dy = (p[1] - M), l = hypot(dx, dy) || 1, c = [p[0] + dx / l * e, p[1] + dy / l * e]; g.color(light, STONE); g.block(c[0], c[1], .9, top, .8, .8, .68, .68, false); g.color(shade, STONE); g.block(c[0], c[1], -.3, .9, 1.15, 1.15); }   // a pair of columns, one behind the other
      was = p;
    }
    const end = at(1); g.color(stone, STONE); g.block(end[0] - 1.5, end[1] + q * .5, -.3, top + 2.4, 4.4, 4.4); g.color(light, STONE); g.block(end[0] - 1.5, end[1] + q * .5, top + 2.4, top + 3.1, 5, 5);   // the pylon at its end
  }
}

/** Raised roads that are no approach of a great bridge and have a structure of their own. path: the road's middle as [x, y, height of the deck] on the map, read from the lanes in bridges.json; wide: metres across.
 *  `arches`: Riverside Drive's viaduct over the valley of 125th Street, a row of steel arches on steel towers (1901). Known: its line and height. By eye after photographs: spans of about 20 m, the arches' rise, the paint.
 *  The others only take a paint: the Henry Hudson Parkway's steel viaduct below it is dark green. */
const ROADS = [
  { arches: 19.8, paint: '#78827c', wide: 17, path: [[-938, 9655, 21], [-922, 9683, 24], [-903, 9719, 24], [-875, 9769, 24], [-826, 9857, 23], [-788, 9926, 21], [-749, 9996, 18], [-736, 10020, 13.5]] },
  { paint: '#4c5852', wide: 27, path: [[-990, 9756, 6], [-925, 9841, 8], [-845, 9958, 10], [-801, 10021, 9], [-758, 10090, 9], [-715, 10165, 10]] },
];
/** The swing bridges over the Harlem River: a truss on each side of the road that turns on a round pier in the middle of the river. a, b: the ends of the turning span on the map, from the lanes and river piers of bridges.json;
 *  h: the deck, half: from the road's middle to a truss. Known: place, length, height of the deck. By eye and from memory of each bridge: the outline of the truss (`top`: metres above the deck at the ends and in the middle;
 *  `curve`: a bowed top chord instead of a peaked one) and its paint. The trusses do not turn. */
const SWING = [
  { name: 'Willis Avenue', a: [1756, 8145], b: [1850, 8207], h: 11, half: 10.5, top: [7.5, 15], curve: 1, paint: '#7c8a90' },
  { name: 'Third Avenue', a: [1420, 8581], b: [1534, 8647], h: 10.5, half: 11.5, top: [8, 12], curve: 1, paint: '#6e7a84' },
  { name: 'Madison Avenue', a: [1366, 9345], b: [1462, 9342], h: 9.6, half: 10.5, top: [7.5, 17], paint: '#878c84' },
  { name: '145th Street', a: [1378, 9939], b: [1496, 9940], h: 10.6, half: 11.5, top: [8, 13], curve: 1, paint: '#6b7e8e' },
  { name: 'University Heights', a: [2915, 14771], b: [2987, 14731], h: 9.9, half: 8.4, top: [7, 16], paint: '#7f8a86' },
  // lift bridges: the span between two towers goes up. `lift`: the towers' height above the water. The Triborough's span over the Harlem River and the Broadway Bridge, whose upper deck with the subway is the truss's top.
  { name: 'Triborough, Harlem River', a: [1795, 7854], b: [1877, 7808], h: 19.8, half: 13.6, top: [11, 11], lift: 64, paint: '#79838a' },
  { name: 'Lincoln Highway, Hackensack River', a: [-12629, -272.5], b: [-12548.5, -303.5], h: 8.2, half: 12.4, top: [10, 10], lift: 50, clear: 1, paint: '#6f7f78' },   // in raised.json; `clear`: no plain piers between the towers
  { name: 'Ninth Street, Gowanus Canal', a: [-3942.6, -6195.8], b: [-3909.4, -6215.7], h: 3.2, half: 8, top: [1.3, 1.3], lift: 21, deck: 1, paint: '#7d8f96' },   // under the subway's viaduct; the street is flat in the data, so the span's deck is drawn here (`deck`). Place read off a top view of the map
  { name: 'Third Street, Gowanus Canal', tile: '-4_-7', a: [-3324.2, -5753], b: [-3292.1, -5765.3], h: 3.4, half: 7.5, top: [1.2, 1.2], plain: 1, deck: 1, paint: '#5d7a66' },   // `tile`: its own square has no raised road, so a neighbour's draws it; `plain`: low girders only
  { name: 'Carroll Street, Gowanus Canal', tile: '-4_-7', a: [-3254.7, -5610], b: [-3226.1, -5621.9], h: 3.2, half: 5.5, top: [1.2, 1.2], plain: 1, deck: 1, wood: 1, paint: '#3f6f8a' },   // the old sliding bridge: a wooden deck between low blue girders
  { name: 'Union Street, Gowanus Canal', tile: '-4_-7', a: [-3182.9, -5447.7], b: [-3151, -5462.8], h: 3.3, half: 7, top: [1.2, 1.2], plain: 1, deck: 1, paint: '#4f7f6a' },
  { name: 'Broadway', a: [3255, 15918], b: [3321, 15984], h: 8.6, half: 14.4, top: [9.5, 9.5], lift: 42, clear: 1, paint: '#737d78' },
  // drawbridges of two leaves: `leaf` marks them. Heavy concrete piers on both sides of the channel with the keepers' houses, deep girders that thin toward the middle, wooden fenders in the water.
  { name: 'Pulaski', a: [-225, 1012], b: [-213, 1057], h: 16.3, half: 12.8, leaf: 1, paint: '#8c4a40', house: '#b9b2a2', roof: '#5d7f73' },
  { name: 'Greenpoint Avenue', a: [788, 352], b: [836, 374], h: 11, half: 10.4, leaf: 1, paint: '#5f7a8a', house: '#a9a59b', roof: '#4a5560' },
  { name: 'Macombs Dam', a: [1300, 10888], b: [1428, 10901], h: 10.5, half: 8.6, top: [8, 20], paint: '#8c897f' },
];
function swing(g, r, fine, { STEEL, CONCRETE }, P, X, Y) {
  const L = hypot(r.b[0] - r.a[0], r.b[1] - r.a[1]), tx = (r.b[0] - r.a[0]) / L, ty = (r.b[1] - r.a[1]) / L, n = 2 * max(3, round(L / (fine ? 16 : 26))), spot = (s, o, h) => P(r.a[0] - X + tx * s - ty * o, r.a[1] - Y + ty * s + tx * o, h), side = [-ty, 0, -tx], fwd = [tx, 0, -ty];
  if (g.lights) { for (let s = 6; s < L - 3; s += 22) for (const q of [-1, 1]) g.lights.push(...spot(s, q * (r.half - .6), r.h + 6.5), 1);   // lamps at night, and red lights on top of lift towers
    if (r.lift) for (const s of [-5, L + 5]) g.lights.push(...spot(s, 0, r.lift + 6), 3); }
  if (r.deck) { g.color(r.wood ? '#6e5a44' : '#4b4b49', CONCRETE); g.bar(spot(-3, 0, r.h - .4), spot(L + 3, 0, r.h - .4), r.half * 2, .7, null, true, false); }
  if (r.leaf) {
    const box = (s, o, lo, hi, w, d, c, made, shade) => { g.color(c, made, shade); g.bar(spot(s, o, lo), spot(s, o, hi), w, d, fwd, true, false); };
    for (const [s0, q] of [[0, -1], [L, 1]]) { const s = s0 + q * 5.5, W = r.half * 2 + 7;
      box(s, 0, -1, r.h - 1.2, W, 13, '#a39e93', CONCRETE); box(s, 0, r.h - 2.4, r.h - 1.2, W + 1.2, 14.2, '#b3aea3', CONCRETE);   // the pier that holds the leaf's tail and its weight
      for (const e of [-1, 1]) { const o = e * (r.half + 1.4); box(s, o, r.h - 1.2, r.h + 6.4, 4.6, 5.6, r.house, CONCRETE); box(s, o, r.h + 6.4, r.h + 6.9, 5.8, 6.8, r.roof, STEEL); box(s, o, r.h + 6.9, r.h + 7.6, 3.4, 4.4, r.roof, STEEL, .9);
        if (fine) { box(s, o, r.h + 3.6, r.h + 5.4, 4.7, 4.2, '#2c3a44', STEEL); box(s, o, r.h + 3.6, r.h + 5.4, 3.4, 5.7, '#2c3a44', STEEL); } }   // the keeper's windows, a dark band on all four sides
      g.color('#6b5a48', CONCRETE); for (const e of [-1, 1]) { g.bar(spot(s0 - q * 1.5, e * (r.half + 6), .7), spot(s0 + q * 13, e * (r.half + 6), .7), .8, 2.2, null, true, false); g.bar(spot(s0 - q * 1.5, -e * (r.half + 6), .7), spot(s0 - q * 1.5, -e * 2, .7), .8, 2.2, null, true, false); } }
    g.color(r.paint, STEEL); const m = fine ? 8 : 4;
    for (const e of [-1, 1]) for (const o of fine ? [e * r.half, e * (r.half - 5)] : [e * r.half]) for (let k = 0; k < m; k++) { const z = L * k / m, s = L * (k + 1) / m, d = u => 1.3 + 3.2 * (abs(2 * u / L - 1)) ** 1.6; g.bar(spot(z, o, r.h - .9 - d(z) / 2), spot(s, o, r.h - .9 - d(s) / 2), .5, (d(z) + d(s)) / 2, null, false, false); }
    if (fine) for (let k = 1; k < 8; k++) g.bar(spot(L * k / 8, -r.half, r.h - 1.6), spot(L * k / 8, r.half, r.h - 1.6), .4, .9, fwd, false, false);
    for (const e of [-1, 1]) for (const hh of [1.15, .6]) g.bar(spot(-11, e * (r.half + .15), r.h + hh), spot(L + 11, e * (r.half + .15), r.h + hh), .12, .12, null, false, false);   // the railing in the bridge's colour
    return;
  }
  const top = s => { const u = abs(2 * s / L - 1); return r.h + r.top[0] + (r.top[1] - r.top[0]) * (r.curve ? 1 - u * u : 1 - u); }, low = r.h - .5, at = Array.from({ length: n + 1 }, (_, k) => L * k / n); g.color(r.paint, STEEL);
  for (const q of [-1, 1]) for (let k = 0; k <= n; k++) {
    const s = at[k], o = q * r.half; g.bar(spot(s, o, low), spot(s, o, top(s)), .55, .55, fwd, false, !fine); if (!k) continue; const z = at[k - 1];
    g.bar(spot(z, o, top(z)), spot(s, o, top(s)), .6, .8, null, false, false); g.bar(spot(z, o, low), spot(s, o, low), .6, 1.1, null, false, false);
    if (k <= n / 2) g.bar(spot(z, o, low), spot(s, o, top(s)), .4, .4, null, false); else g.bar(spot(z, o, top(z)), spot(s, o, low), .4, .4, null, false);   // diagonals lean to the middle, where the span hangs from its tower
    if (fine && top(s) - r.h > 9 && top(z) - r.h > 9) { if (k <= n / 2) g.bar(spot(z, o, top(z)), spot(s, o, low), .3, .3, null, false); else g.bar(spot(z, o, low), spot(s, o, top(s)), .3, .3, null, false); }
  }
  for (let k = 0; k <= n; k++) { const s = at[k]; if (top(s) - r.h < 6.2) continue; g.bar(spot(s, -r.half, top(s)), spot(s, r.half, top(s)), .45, .6, fwd, false, false); if (fine && k) { const z = at[k - 1]; g.bar(spot(z, k % 2 ? -r.half : r.half, top(z)), spot(s, k % 2 ? r.half : -r.half, top(s)), .3, .3, null, false); }
    if (k === 0 || k === n || k === n / 2) for (const q of [-1, 1]) g.bar(spot(s, q * r.half, top(s)), spot(s, q * (r.half - 3), top(s) - 2.6), .4, .4, fwd, false); }   // struts across the top, and knee braces at the portals
  if (r.lift) {   // two towers of four legs each, braced, with the wheels' house on top and the weight that balances the span
    for (const [s0, q] of [[0, -1], [L, 1]]) { const legs = [s0 + q * 1.2, s0 + q * 9], T = r.lift, steps = max(2, round((T - r.h) / 9)); g.color(r.paint, STEEL);
      for (const s of legs) for (const e of [-1, 1]) g.bar(spot(s, e * r.half, .5), spot(s, e * r.half, T), 1.1, 1.1, fwd, false, false);
      for (let k = 0; k < steps; k++) { const y0 = r.h + 6 + (T - r.h - 6) * k / steps, y1 = r.h + 6 + (T - r.h - 6) * (k + 1) / steps; for (const e of [-1, 1]) { g.bar(spot(legs[0], e * r.half, y0), spot(legs[1], e * r.half, y1), .4, .4, null, false); g.bar(spot(legs[1], e * r.half, y0), spot(legs[0], e * r.half, y1), .4, .4, null, false); g.bar(spot(legs[0], e * r.half, y1), spot(legs[1], e * r.half, y1), .5, .5, null, false, false); }
        if (fine) for (const s of legs) { g.bar(spot(s, -r.half, y0), spot(s, r.half, y1), .35, .35, fwd, false); g.bar(spot(s, r.half, y0), spot(s, -r.half, y1), .35, .35, fwd, false); } for (const s of legs) g.bar(spot(s, -r.half, y1), spot(s, r.half, y1), .5, .5, fwd, false, false); }
      g.color(r.paint, STEEL, .9); g.bar(spot(s0 + q * 5.1, 0, T + 1.6), spot(s0 + q * 5.1, 0, T + 5), r.half * 2 + 1.5, 10.5, fwd, true, false);   // the house of the wheels
      g.color('#8e8a80', CONCRETE); g.bar(spot(s0 + q * 5.1, 0, T - 16), spot(s0 + q * 5.1, 0, T - 9), r.half * 2 - 3, 4.2, fwd, true, false);   // the weight, up while the span is down
      g.bar(spot(s0 + q * 5.1, 0, -1), spot(s0 + q * 5.1, 0, min(4, r.h - 2)), r.half * 2 + 5, 13, fwd, true, false); }
    return;
  }
  if (r.plain) return;
  g.color('#8d887d', CONCRETE); const m = 8, R = min(r.half, 8.5); for (let k = 0; k < m; k++) { const a = k / m * 2 * Math.PI, b = (k + 1) / m * 2 * Math.PI, c = (u, h) => spot(L / 2 + R * Math.cos(u), R * Math.sin(u), h), v = (a + b) / 2; g.face([c(a, -1), c(b, -1), c(b, low - 1.2), c(a, low - 1.2)], [tx * Math.cos(v) - ty * Math.sin(v), 0, -(ty * Math.cos(v) + tx * Math.sin(v))], [[a * R, 0], [b * R, 0], [b * R, low], [a * R, low]], low); }   // the round pier it turns on
  g.color(r.paint, STEEL, .8); g.bar(spot(L / 2 - R, 0, low - .9), spot(L / 2 + R, 0, low - .9), R * 1.6, .7, side, true, false);
}

/** How far x, y lies from the middle of a road of ROADS. */
const off = (r, x, y) => { let d = 1e9; for (let i = 1; i < r.path.length; i++) { const a = r.path[i - 1], b = r.path[i], dx = b[0] - a[0], dy = b[1] - a[1], k = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy))); d = min(d, hypot(a[0] + dx * k - x, a[1] + dy * k - y)); } return d; };
/** Places every `step` metres along a path, the ends included: [x, y, h, tx, ty]. */
function along(path, step) {
  let L = 0; for (let i = 1; i < path.length; i++) L += hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]); const n = max(1, round(L / step)), out = [];
  for (let k = 0; k <= n; k++) { let d = L * k / n; for (let i = 1; i < path.length; i++) { const a = path[i - 1], b = path[i], l = hypot(b[0] - a[0], b[1] - a[1]); if (d <= l + 1e-6 || i === path.length - 1) { const t = min(1, d / l); out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, (b[0] - a[0]) / l, (b[1] - a[1]) / l]); break; } d -= l; } }
  return out;
}
function arches(g, r, fine, { STEEL, CONCRETE }, P, X, Y) {
  const at = along(r.path, r.arches), half = r.wide / 2 - 1.3, spot = (p, o, h) => P(p[0] - X - p[4] * o, p[1] - Y + p[3] * o, h), mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
  for (let i = 0; i < at.length; i++) {
    const p = at[i], side = [-p[4], 0, -p[3]], fwd = [p[3], 0, -p[4]]; g.color(r.paint, STEEL);
    for (const q of [-1, 1]) { g.bar(spot(p, q * half, .6), spot(p, q * half, p[2] - 1.5), 1.0, 1.0, side, false, false); if (fine) { g.color('#8d8a83', CONCRETE); g.bar(spot(p, q * half, -.3), spot(p, q * half, .7), 1.9, 1.9, side, true, false); g.color(r.paint, STEEL); } }   // a tower of two columns, braced
    g.bar(spot(p, -half, p[2] - 2.1), spot(p, half, p[2] - 2.1), .5, 1.2, fwd, false, false); const low = p[2] - 11.5;
    if (low > 3) { g.bar(spot(p, -half, low), spot(p, half, low), .4, .6, fwd, false, false); if (fine) for (let y = 1; y + 3 < low; y += 7) { const top = min(low, y + 7); g.bar(spot(p, -half, y), spot(p, half, top), .3, .3, fwd, false); g.bar(spot(p, half, y), spot(p, -half, top), .3, .3, fwd, false); } }
    if (!i) continue; const a = at[i - 1], n = fine ? 8 : 4;
    for (const q of [-1, 1]) {
      g.bar(spot(a, q * half, a[2] - 1.3), spot(p, q * half, p[2] - 1.3), .45, 1.5, null, false, false);   // the girder under the road's edge
      const rise = min(9.6, min(a[2], p[2]) - 5.5); if (rise < 4) continue; let was = null;
      for (let k = 0; k <= n; k++) { const t = k / n, m = mix(a, p, t), h = m[2] - 2 - rise + rise * Math.sin(Math.PI * t), c = spot([m[0], m[1], 0, p[3], p[4]], q * half, h); if (was) g.bar(was, c, .5, .9, null, false, false); if (fine && k && k < n) g.bar(c, spot([m[0], m[1], 0, p[3], p[4]], q * half, m[2] - 2), .28, .28, null, false); was = c; }   // the arch and the posts that stand on it
    }
  }
}

export const ends = {
  /** True where a post of a raised deck would stand inside a stone approach. x, y in metres on the map. */
  solid(x, y) { for (const r of SWING) if (r.leaf || r.clear) { const L = hypot(r.b[0] - r.a[0], r.b[1] - r.a[1]), s = ((x - r.a[0]) * (r.b[0] - r.a[0]) + (y - r.a[1]) * (r.b[1] - r.a[1])) / L; if (s > (r.clear ? 8 : -12) && s < (r.clear ? L - 8 : L + 12) && hypot(x - r.a[0] - (r.b[0] - r.a[0]) * s / L, y - r.a[1] - (r.b[1] - r.a[1]) * s / L) < 9) return true; } for (const r of ROADS) if (r.arches && off(r, x, y) < r.wide / 2 + 4) return true; for (const m of LIST) if (m.stone) { const [s, o] = so(m, x, y); if (s > m.stone[0] - 4 && s < m.stone[1] + 4 && abs(o) < 34) { const d = deck(m, s); if (o > d[0] - 3 && o < d[1] + 3) return true; } } return false; },
  /** The paint of the steel under a raised deck at x, y where that is the approach of a great bridge. */
  paint(x, y) { for (const r of ROADS) if (off(r, x, y) < r.wide / 2 + 2) return r.paint; for (const m of LIST) if (m.steel) { const [s, o] = so(m, x, y); if (s > m.steel[0] && s < m.steel[1] && abs(o) < 30) return m.paint; } return null; },
  /** The same for a whole deck with the corners `all`, X and Y from the map's origin: the paint, if a third of the deck lies in such an approach. */
  tint(all, X, Y) { let hit = 0, n = 0, c = null; for (let i = 0; i < all.length; i += max(1, all.length >> 4)) { n++; const v = ends.paint(X + all[i][0], Y + all[i][1]); if (v) { hit++; c = v; } } return hit * 3 >= n ? c : null; },
  /** What stands under the raised roads of ROADS that begin in the square `key` of X, Y. P turns x, y, h of that square into a place. */
  under(g, key, fine, MADE, P, X, Y) { for (const r of ROADS) if (r.arches && Math.floor(r.path[0][0] / 1000) + '_' + Math.floor(r.path[0][1] / 1000) === key) arches(g, r, fine, MADE, P, X, Y);
    for (const r of SWING) if ((r.tile || Math.floor(r.a[0] / 1000) + '_' + Math.floor(r.a[1] / 1000)) === key) swing(g, r, fine, MADE, P, X, Y); },
  /** The stone approaches of the bridge that g builds, into its frame. MADE: the materials of bridge-shapes.js. */
  build(g, fine, MADE) {
    const { STONE, STEEL } = MADE;
    if (g.b.name === 'Manhattan') entrance(g, fine, MADE);
    for (const m of LIST) if (m.stone && m.name === g.b.name) {
      const [a, c] = m.stone, [stone, light, dark] = m.tones, n = max(1, round((c - a) / (m.bay || 11.5))), l = (c - a) / n, open = [...m.under.map(u => u[0]), ...(m.more || [])], H = s => deck(m, s)[2];
      for (let k = 0; k < n; k++) {
        const s0 = a + k * l, s1 = s0 + l, sm = (s0 + s1) / 2, d = deck(m, sm), h0 = H(s0), h1 = H(s1), low = min(h0, h1), half = min(4.4, l / 2 - 1.5), crown = low - 1.9, spring = max(2.4, crown - half), arched = low > 6.4, through = arched && open.some(s => abs(s - sm) <= l / 2), glass = m.glass && sm > m.glass[0] && sm < m.glass[1], wide = d[1] - d[0], mid = (d[0] + d[1]) / 2;
        for (const q of [-1, 1]) {
          const o = (q < 0 ? d[0] : d[1]) + q * .25; g.color(stone, STONE);
          g.wall([[s0, -.3], [s1, -.3], [s1, h1 + 1], [s0, h0 + 1]], arched ? [g.arch(sm, half, .03, spring, crown, false, fine ? 10 : 5)] : [], o, .9, false);
          if (arched && !through) { g.color(glass ? '#27343a' : dark, glass ? STEEL : STONE); g.block(sm, o - q * 1.2, 0, crown, half * 2 + .5, .3, half * 2 + .5, .3, false);   // the wall that closes the arch, set back; glass with bars for the market
            if (glass && fine) { g.color('#8b8578', STEEL); for (const e of [-.5, 0, .5]) g.beam([sm + e * half, o - q * 1.0, 0], [sm + e * half, o - q * 1.0, spring + (crown - spring) * sqrt(1 - e * e)], .14, .14, g.O, false); for (const y of [.35, .7]) g.beam([sm - half, o - q * 1.0, spring * y * 1.2], [sm + half, o - q * 1.0, spring * y * 1.2], .14, .14, g.O, false); } }
          g.color(light, STONE); g.block(s0, o + q * .5, -.3, h0 - .9, 2.3, .7, 1.9, .5, true);   // a pier between two arches
          if (k === n - 1) g.block(s1, o + q * .5, -.3, h1 - .9, 2.3, .7, 1.9, .5, true);
          if (fine) { g.beam([s0, o + q * .5, h0 - .55], [s1, o + q * .5, h1 - .55], .6, .5, g.O, false); g.beam([s0, o + q * .1, h0 + 1.08], [s1, o + q * .1, h1 + 1.08], 1.1, .18, g.O, false); }   // cornice, and the stone that covers the parapet
        }
        g.color(stone, STONE, .8); if (through) for (const s of [s0 + .8, s1 - .8]) g.block(s, mid, -.3, H(s) - .6, 1.6, wide - .6, 1.6, wide - .6, false);   // the sides of the way through
      }
      g.color(stone, STONE); for (const s of [a, c]) { const d = deck(m, s); if (abs(s) > abs(a + c) / 2) g.block(s, (d[0] + d[1]) / 2, -.3, d[2] + 1, .9, d[1] - d[0] + .5, .9, d[1] - d[0] + .5, false); }   // the low end is closed
    }
  },
};
