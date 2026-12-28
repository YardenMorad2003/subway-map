// The Flatiron Building (1902). Its outline is measured; heights and what is carved where are read from photographs of 1902 and later (Library of Congress). Nine bays on each long side, one great rounded prow.
import { PROFILE } from './famous-kit.js';

export const FIGURES = { flatiron: ['bust/1'] };   // from data/figures.json

const FLOOR = 3.87, W5 = 21.25, TOP = 67.7;   // the shaft: sill of the fifth floor's windows, height of a floor, sill of the seventeenth's
export function flatiron(m) {
  const base = m.look('limestone', { colour: '#c6bcaa', skin: 1, blocks: [1.35, .54, .055, .62], vary: 1.1, dirt: 1.3 }), smooth = m.look('plain limestone', { colour: '#c6bcaa', blocks: [1.5, .62, .012, .45], dirt: 1.2 }), terra = m.look('terracotta', { colour: '#d8d2c5', skin: 4, grain: .7, relief: .5, blocks: [.92, .387, .040, .55], vary: 1., dirt: 1. }), clay = m.look('carved terracotta', { colour: '#d6cfc1', skin: 4, grain: .6, relief: .4, dirt: 1.2, carve: 1.1 }), ledge = m.look('ledges', { colour: '#cdc4b2', skin: 1, blocks: [1.4, 9, .012, .4], dirt: 1.3 });
  const iron = m.look('shop iron', { colour: '#23272a', skin: 5, grain: .5, relief: .4, shine: .22, rough: .5, dirt: .4 }), copper = m.look('copper', { colour: '#6f8f80', skin: 5, dirt: 1.6 }), sash = m.look('sash', { kind: 'window', colour: '#26241f', panes: [1, 2], bar: .055, frame: .075, blinds: .55, lit: .36 }), shop = m.look('shop', { kind: 'shop', colour: '#1d2022', panes: [1, 1], bar: .05, frame: .06, lit: .9, deep: 5 }), light = m.look('transom', { kind: 'window', colour: '#1d2022', panes: [4, 1], bar: .05, frame: .06, blinds: 0, lit: .6, deep: 5 });
  const A = 23.5, walls = m.around([{ x: 21.25, y: -23.55, r: 3.2, a0: -90, a1: A }, { x: -.45, y: 24.85, r: 3.8, a0: A, a1: 180 }, { x: -1.05, y: -23.5, r: 3.2, a0: 180, a1: 270 }]), [se, broadway, prow, fifth, sw, south] = walls;

  /** Where windows go on one storey: [middle, width] each, one wide or two narrow ones to a bay. */
  const bays = (w, n) => { const p = w.L / n; return Array.from({ length: n }, (_, i) => (i + .5) * p); }, pairs = (w, n, wide, apart) => bays(w, n).flatMap(u => [[u - apart / 2, wide], [u + apart / 2, wide]]);
  const nose = prow.L / 2, small = [[nose - 2.72, .78], [nose, 1.55], [nose + 2.72, .78]], one = w => [[w.L / 2, 1.3]], holes = (l, z0, z1, arch) => l.map(([u, w]) => ({ u0: u - w / 2, u1: u + w / 2, z0, z1, arch }));
  const long = [[broadway, 9], [fifth, 9], [south, 4]], all = (wide, apart) => [...long.map(([w, n]) => [w, pairs(w, n, wide, apart)]), [prow, small], [se, one(se)], [sw, one(sw)]], ring = (z, outline, look, o) => { for (const w of walls) w.mould(0, w.L, z, outline, look, o); }, carved = (z0, z1, orn, look = clay, o = {}) => { for (const w of walls) w.panel(0, w.L, z0, z1, look, { orn, d: .05, ...o }); };

  // Ground floor: banded piers, tall shop windows with a glazed band above, two porches with columns.
  for (const [w, n] of long) {
    const p = w.L / n, wide = 3.75, l = bays(w, n), porch = w === south ? -1 : w === broadway ? 3 : 5; w.pierce(0, w.L, 0, 6.45, l.map(u => ({ u0: u - wide / 2, u1: u + wide / 2, z0: .001, z1: 6.1 })), base);
    for (const [i, u] of l.entries()) {
      const a = u - wide / 2, b = u + wide / 2; if (i === porch) w.fill({ u0: a, u1: b, z0: 0, z1: 6.1 }, shop, base, { deep: 1.7, count: 3, floor: false }); else {
        w.fill({ u0: a, u1: b, z0: 0, z1: 6.1 }, shop, base, { deep: .7, glazed: false, floor: false }); w.panel(a, b, 0, .55, iron, { d: -.38 }); w.quad([[a, .55, -.38], [b, .55, -.38], [b, .55, -.6], [a, .55, -.6]], [0, 1, 0], iron); w.fill({ u0: a, u1: b, z0: .55, z1: 4.05 }, shop, iron, { d: -.38, deep: .14, count: 2 }); w.mould(a, b, 4.05, [[0, 0], [.10, .04], [.10, .30], [.18, .36], [.18, .46], [0, .48]], iron, { d0: -.42, caps: true }); w.fill({ u0: a, u1: b, z0: 4.53, z1: 6.1 }, light, iron, { d: -.38, deep: .12 });
      }
    }
    if (porch >= 0) { const u = l[porch], s = p / 2; for (const q of [u - s, u + s]) { const [x, y] = w.at(q, 1.15); m.solid(() => { m.lathe(x, y, .7, [[.86, 0], [.86, 5.3]], base, { n: 20, top: false }); m.box(x, y, 2., 2., 0, .7, smooth, { turn: w.way() + 90 }); m.lathe(x, y, 5.95, [[.86, 0], [.98, .12], [1.02, .3], [.9, .34]], smooth, { n: 20 }); }); w.fins.push([q - .8, 0, 6.2, 2, -1], [q + .8, 0, 6.2, 2, 1]); }
      m.solid(() => { w.block(u - s - 1.05, u + s + 1.05, 6.3, 7.25, 2.1, smooth); w.mould(u - s - 1.05, u + s + 1.05, 7.25, PROFILE.cornice(.85, .55), ledge, { d0: 2.1, caps: true }); w.block(u - s - 1.05, u + s + 1.05, 7.25, 8.05, 2.1, smooth, { shade: false }); });
      for (const i of [-1, 1]) m.solid(() => { const q = u + i * 1.5, [x, y] = w.at(q, 1.25), [fx, fy] = w.at(q, .75); w.block(q - .5, q + .5, 8.05, 8.5, 2.05, smooth); m.scroll(x, y, 9.2, .72, .84, (w.way() + 90) * Math.PI / 180, clay); w.block(q - .42, q + .42, 8.5, 9.75, 1.0, clay); m.statue('bust/1', fx, fy, 9.7, w.way(), clay, { scale: .85 }); }); }
  }
  for (const w of [prow, se, sw]) { const l = w === prow ? [[nose - 3.1, 1.5], [nose, 2.1], [nose + 3.1, 1.5]] : [[w.L / 2, 2.4]]; w.pierce(0, w.L, 0, 6.45, holes(l, .001, 6.1), base); for (const h of holes(l, .001, 6.1)) { w.fill({ ...h, z0: .55, z1: 6.1 }, shop, base, { deep: .5, rows: 2 }); w.panel(h.u0, h.u1, 0, .55, iron, { d: -.1 }); } }
  ring(6.45, [[0, 0], [.06, .02], [.06, .62], [.12, .68]], smooth, { lid: false }); m.solid(() => ring(7.13, PROFILE.cornice(.97, .72), ledge, { orn: { 3: 'egg_dart' }, motif: .28 }));

  // Second and third floor: wide openings between piers of deep-cut blocks.
  for (const [z0, z1] of [[8.2, 10.95], [12.45, 15.]]) for (const [w, l] of [...long.map(([w, n]) => [w, bays(w, n).map(u => [u, 3.5])]), [prow, small], [se, one(se)], [sw, one(sw)]]) w.openings(0, w.L, z0 - (z0 < 9 ? .1 : .05), z1, holes(l, z0, z1), base, sash, { deep: .62, count: w === prow || w === se || w === sw ? 1 : 2, side: base });
  for (const w of walls) w.panel(0, w.L, 10.95, 12.4, smooth, { d: 0 }); ring(12.18, PROFILE.sill(.26, .16), ledge); ring(11., PROFILE.band(.14, .07), ledge, { lid: false });
  carved(15.02, 15.95, 'guilloche', clay, { motif: .8 }); ring(14.98, PROFILE.band(.08, .09), ledge); ring(15.92, PROFILE.cornice(.82, .62), ledge, { orn: { 3: 'leaf_dart' } }); if (m.fine > 1) for (const w of walls) w.dentils(0, w.L, 15.98, 16.12, .2, .16, .32, ledge);

  // Fourth floor: carved piers, cartouches between the pairs of windows, and a frieze of pointed loops.
  for (const [w, l] of all(1.35, 1.95)) {
    const h = holes(l, 16.95, 19.35); w.openings(0, w.L, 16.74, 19.45, h, clay, sash, { deep: .5 }); const n = long.find(v => v[0] === w)?.[1];
    if (n) { const p = w.L / n; for (let i = 0; i <= n; i++) { const u = i * p, c = p - 1.95 - 1.35 - .34, a = Math.max(.04, u - c / 2), b = Math.min(w.L - .04, u + c / 2); if (b - a > c * .7) w.block(a, b, 16.8, 19.4, .10, clay, { orn: 'cartouche' }); } for (const u of bays(w, n)) w.block(u - .24, u + .24, 16.8, 19.4, .09, clay, { orn: 'drop' }); }
    else for (let i = 0; i + 1 < l.length; i++) { const a = l[i][0] + l[i][1] / 2 + .14, b = l[i + 1][0] - l[i + 1][1] / 2 - .14; w.block(a, b, 16.8, 19.4, .10, clay, { orn: 'cartouche' }); }
  }
  carved(19.45, 20.45, 'loops', clay, { motif: .52 }); ring(19.40, PROFILE.band(.09, .10), ledge); ring(20.42, PROFILE.cornice(.78, .5), ledge, { orn: { 3: 'egg_dart' } });

  // The shaft, twelve floors alike. Three shallow oriels swell out of each long side from the seventh to the fourteenth floor.
  const oriel = w => w === broadway || w === fifth ? [1, 4, 7] : [], low = 2, high = 9;
  for (let f = 0; f < 12; f++) {
    const z = W5 + f * FLOOR, tall = f === 11 ? 2.62 : 2.38, end = f === 11 ? TOP - .3 : z + FLOOR;
    for (const [w, l] of all(1.32, 1.95)) {
      const n = long.find(v => v[0] === w)?.[1], p = w.L / (n || 1), skip = f >= low && f <= high ? oriel(w) : [], keep = l.filter(([u]) => !skip.includes(Math.floor(u / p))); let from = 0;
      for (const i of [...skip, n]) { const to = n ? i * p + (i < n ? .55 : 0) : w.L, part = keep.filter(([u]) => u > from && u < to); if (!n && i !== n) continue; w.openings(from, to, z - .04, end, holes(part, z, z + tall, f === 11 ? 'round' : undefined), terra, sash, { deep: .42 }); from = to + (n && i < n ? p - 1.1 : 0); if (!n) break; }
      if (m.fine && f < 11) { let from = 0; for (const i of [...skip, n || 1]) { const to = i === (n || 1) ? w.L : i * p + .55; w.panel(from, to, z + tall + .42, z + tall + 1.02, clay, { d: .035, orn: f % 2 ? 'greek_key' : 'anthemion', motif: f % 2 ? .5 : .95 }); for (const q of m.fine > 1 ? [.34, 1.02] : [.34]) w.mould(from, to, z + tall + q, PROFILE.torus(.09, .075), ledge, { lid: false }); from = to + p - 1.1; } }
    }
  }
  for (const w of [broadway, fifth]) for (const i of oriel(w)) {   // each oriel is a small wall of its own, bent twice, with the pair of windows on its face
    const p = w.L / 9, a = i * p + .55, b = a + p - 1.1, out = .72, z0 = W5 + low * FLOOR - .04, z1 = W5 + (high + 1) * FLOOR - .04, o = m.around([w.at(a), w.at(a + .85, out), w.at(b - .85, out), w.at(b)], false);
    o.forEach((v, k) => { for (let f = low; f <= high; f++) { const z = W5 + f * FLOOR, e = z + FLOOR - .04, mid = v.L / 2; v.openings(0, v.L, z - .04, e, k === 1 ? holes([[mid - .84, 1.32], [mid + .84, 1.32]], z, z + 2.38) : [], terra, sash, { deep: .42 }); if (!m.fine) continue; v.panel(0, v.L, z + 2.80, z + 3.40, clay, { d: .03, orn: f % 2 ? 'greek_key' : 'anthemion', motif: f % 2 ? .5 : .95 }); for (const q of m.fine > 1 ? [2.72, 3.40] : [2.72]) v.mould(0, v.L, z + q, PROFILE.torus(.09, .07), ledge, { lid: false }); } });
    m.solid(() => { o.forEach(v => { v.mould(0, v.L, z0 - .9, [[-.7, 0], [-.45, .12], [-.2, .38], [-.05, .7], [.08, .78], [.08, .9]], clay, { lid: false }); v.mould(0, v.L, z1, [[0, 0], [.16, .1], [.22, .3], [.05, .36], [-.12, .62], [-.45, .8]], ledge, { lid: false }); }); }); w.lids.push([a, b, z0 - .5, out]); w.fins.push([a, z0, z1, out * .8, -1], [b, z0, z1, out * .8, 1]);
  }

  // The crown: a ledge, small windows between medallions, tall arches two floors high, an attic, and the great cornice.
  ring(TOP - .34, PROFILE.cornice(.62, .55), ledge, { orn: { 3: 'bead_reel' } });
  for (const [w, l] of all(1.2, 1.95)) { w.openings(0, w.L, TOP + .26, 70.45, holes(l, TOP + .4, 70.3), terra, sash, { deep: .45 }); const n = long.find(v => v[0] === w)?.[1]; if (n) for (let i = 0; i <= n; i++) { const u = Math.max(.7, Math.min(w.L - .7, i * w.L / n)); w.block(u - .62, u + .62, TOP + .3, 71.5, .22, clay, { orn: i % 2 ? 'cartouche' : 'trophy' }); w.block(u - .5, u + .5, 70.4, 71.5, .42, clay, { orn: 'lion' }); } else if (w === prow) for (const u of [nose - 1.4, nose + 1.4]) w.block(u - .42, u + .42, 70.42, 71.32, .12, clay, { orn: 'rosette' }); }
  carved(70.45, 71.5, 'flutes', clay, { motif: .22, d: .03 }); ring(71.45, PROFILE.cornice(.75, .62), ledge, { orn: { 3: 'egg_dart' } });
  for (const [w, l] of all(1.42, 2.05)) {
    const n = long.find(v => v[0] === w)?.[1]; if (w === prow) { w.openings(0, w.L, 72.2, 80.4, holes([[nose, 1.5], [nose - 2.85, 1.15], [nose + 2.85, 1.15]], 72.7, 79.9), terra, sash, { deep: 1., rows: 2 }); for (const u of [nose - 1.42, nose + 1.42]) { const [x, y] = w.at(u, .22); m.solid(() => { m.column(x, y, 72.2, 76.1, .44, 'corinthian', clay, { n: 14 }); m.column(x, y, 76.1, 80.4, .42, 'corinthian', clay, { n: 14 }); }); w.block(u - .6, u + .6, 75.5, 76.4, .75, clay, { orn: 'mask' }); } w.block(nose - .8, nose + .8, 75.3, 76.7, .3, clay, { orn: 'cartouche' }); continue; }
    w.openings(0, w.L, 72.2, 80.4, holes(l, 72.7, 79.5, 'round'), terra, sash, { deep: .8, rows: 2 }); if (!n) continue; const p = w.L / n; for (let i = 0; i <= n; i++) { const u = Math.max(.62, Math.min(w.L - .62, i * p)); w.pilaster(u, 1.05, 72.2, 80.4, .2, 'corinthian', clay, { base: false }); w.panel(u - .42, u + .42, 73.2, 75., clay, { d: .23, orn: 'cartouche' }); w.panel(u - .42, u + .42, 76., 77.8, clay, { d: .23, orn: 'trophy' }); } if (m.fine) for (const u of bays(w, n)) w.block(u - .2, u + .2, 72.2, 79., .14, clay, { orn: 'drop' });
  }
  ring(80.4, [[0, 0], [.12, .03], [.12, .3], [.18, .34], [.18, .62], [.24, .68]], ledge, { lid: false }); carved(81.05, 81.55, 'guilloche', clay, { d: .14, motif: .5 }); ring(81.5, PROFILE.sill(.24, .3), ledge);
  for (const [w, l] of all(1.15, 1.95)) { w.openings(0, w.L, 81.7, 83.6, holes(l, 81.85, 83.35), terra, sash, { deep: .4 }); }
  ring(83.5, [[0, 0], [.16, .04], [.16, .3], [.34, .4], [.34, .8], [.5, .9]], ledge, { orn: { 1: 'leaf_dart' }, lid: false }); if (m.fine) for (const w of walls) { if (m.fine > 1) w.dentils(0, w.L, 83.92, 84.26, .52, .26, .5, ledge); m.solid(() => w.row(0, w.L, 1.34, u => w.bracket(u, 85.1, .5, .82, 1.75, clay))); }
  for (const w of walls) w.panel(0, w.L, 84.3, 85.1, clay, { d: .34, orn: 'coffer', open: .6 }); m.solid(() => ring(85.08, [[.34, 0], [1.95, 0], [1.95, .28], [2.05, .34], [2.12, .62], [2.35, .95], [2.4, 1.1], [2.4, 1.2], [1.2, 1.5], [.3, 1.6], [.3, 2.12], [0, 2.12]], ledge, { orn: { 4: 'anthemion' } }));
  if (m.fine > 1) for (const w of walls) w.row(0, w.L, 1.6, u => w.block(u - .2, u + .2, 86.2, 86.75, 2.2, clay, { d0: 2., shade: false }));

  // The glass shop at the prow, the "cowcatcher", of iron with a crest along its roof.
  const nook = m.around([[.7, 28.5], [-1.75, 34.5], { x: -2.55, y: 34.35, r: .82, a0: 20, a1: 172 }, [-3.35, 34.4], [-3.15, 27.6]], false);
  for (const w of nook) { const n = Math.max(1, Math.round(w.L / 1.5)), p = w.L / n, l = Array.from({ length: n }, (_, i) => ({ u0: i * p + .07, u1: (i + 1) * p - .07, z0: .5, z1: 3.55 })); if (w.L < .2) continue; w.openings(0, w.L, 0, 4.1, l, iron, shop, { deep: .07 }); for (const h of l) w.fill({ ...h, z0: 3.68, z1: 4.0 }, light, iron, { deep: .05, d: .01 }); w.mould(0, w.L, 4.08, PROFILE.cornice(.5, .32), iron, {}); if (m.fine) w.row(0, w.L, .3, u => w.panel(u - .11, u + .11, 4.55, 4.86, copper, { d: .28, orn: 'drop' })); }
  m.poly([[.9, 28.1, 4.6], [-1.75, 34.6, 4.6], [-2.5, 35.1, 4.6], [-3.4, 34.5, 4.6], [-3.3, 27.2, 4.6]], copper);
}
