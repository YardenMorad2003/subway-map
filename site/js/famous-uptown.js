// Famous buildings uptown and elsewhere, drawn in detail for famous.js with the tools of famous-kit.js (round six, job 230). What is measured and what is by memory: README, "Famous buildings from the street".
import { PROFILE } from './famous-kit.js';

/** Apollo Theater, 253 West 125th Street (1914): only its narrow front on the street. White glazed terracotta, five bays between flat columns, the marquee and the upright sign with the name on both sides. Bays, floors and sign by memory of photographs; depths by eye. */
export function apollo(m) {
  const fine = m.fine, tile = m.look('glazed terracotta', { colour: '#d9d4c6', skin: 4, blocks: [.9, .42, .008, .3], dirt: 1.2, vary: .6, night: .25 }), trim = m.look('mouldings', { colour: '#dcd7ca', skin: 4, grain: .6, relief: .6, dirt: 1.2, night: .2 }), base = m.look('dark stone', { colour: '#3a3835', skin: 6, shine: .3 }), red = m.look('sign red', { colour: '#b3241c', skin: 5, grain: .2, dirt: .3, night: 1.1 }), white = m.look('marquee', { colour: '#efece2', skin: 5, grain: .1, dirt: .2, night: 2.2 }), lamp = m.look('lamps', { colour: '#f4e7b8', skin: 4, night: 3 }), neon = m.look('letters', { kind: 'cutout', colour: '#f6d04a', skin: 5, night: 3 }), ink = m.look('red letters', { kind: 'cutout', colour: '#b3241c', skin: 5, night: 1.5 }), brass = m.look('brass', { colour: '#8a6c35', skin: 5, shine: .4, gold: .4 });
  const sash = m.look('sash', { kind: 'window', colour: '#e4dfd2', panes: [2, 2], bar: .04, frame: .08, blinds: .5, lit: .35 }), doors = m.look('doors', { kind: 'shop', colour: '#8a6c35', panes: [2, 1], bar: .05, frame: .07, glass: '#2c2a26', lit: 1 }), shop = m.look('show cases', { kind: 'shop', colour: '#8a6c35', panes: [1, 1], bar: .03, frame: .06, glass: '#3a3228', lit: 1 });
  const y = -37.1, x0 = -13.75, w = m.wall([x0, y], [1.28, y]), L = w.L, G = 4.3, M = 5.4, E = 15.7, T = 18.4, mids = [1.85, 4.9, L / 2, L - 4.9, L - 1.85], piers = [.42, 3.38, L - 3.38, L - .42];
  // The ground floor: doors in the middle, a show case with posters on either side.
  w.openings(0, L, 0, G, [{ u0: .7, u1: 3.0, z0: .7, z1: 3.3, glass: shop }, { u0: 3.9, u1: L - 3.9, z0: .05, z1: 3.1, glass: doors, count: 4 }, { u0: L - 3.0, u1: L - .7, z0: .7, z1: 3.3, glass: shop }], base, doors, { deep: .25 }); w.block(0, L, G - .5, G, .08, trim, { shade: false });
  if (fine) for (const u of [3.9, 5.72, L / 2, L - 5.72, L - 3.9]) w.block(u - .06, u + .06, .05, 3.1, .05, brass, { shade: false });
  // The marquee: a lit box over the sidewalk with the name on three sides and rows of lamps below.
  const [south, east, , west] = m.around([[x0 + 1.1, y - 3.5], [.2, y - 3.5], [.2, y], [x0 + 1.1, y]]); m.solid(() => { for (const v of [south, east, west]) { v.panel(0, v.L, G - .15, M, white); v.block(0, v.L, M - .12, M, .05, red, { shade: false }); v.block(0, v.L, G - .15, G - .03, .05, red, { shade: false }); v.text('APOLLO', v.L / 2, G + .32, v === south ? .62 : .5, ink, { d: .02, wide: 1.1 }); }
    m.poly([[x0 + 1.1, y - 3.5, M], [.2, y - 3.5, M], [.2, y, M], [x0 + 1.1, y, M]], base); m.poly([[x0 + 1.1, y, G - .15], [.2, y, G - .15], [.2, y - 3.5, G - .15], [x0 + 1.1, y - 3.5, G - .15]], white); });
  if (fine > 1) for (let i = 0; i < 12; i++) for (let j = 0; j < 4; j++) m.box(x0 + 1.7 + i * 1.03, y - .5 - j * .85, .12, .12, G - .21, G - .15, lamp, { top: false });
  // Above: five bays of three windows each between four flat columns, a cornice, and a parapet with a raised middle.
  const holes = mids.flatMap((u, i) => { const h = i === 0 || i === 4 ? .62 : .95; return [[M + 1.3, M + 3.7], [M + 4.6, M + 7.0], [M + 7.8, M + 9.5]].map(([a, b]) => ({ u0: u - h, u1: u + h, z0: a, z1: b })); }); w.openings(0, L, G, E, holes, tile, sash, { deep: .22, sill: { h: .12, d: .08, look: trim } });
  for (const u of piers) w.pilaster(u, .62, M + .5, E, .14, 'corinthian', trim); w.mould(0, L, M, PROFILE.cornice(.5, .3), trim); if (fine) for (const h of holes) { w.surround(h, .16, .05, trim); if (h.z0 > M + 7) w.block(h.u0 - .2, h.u1 + .2, h.z1 + .16, h.z1 + .3, .1, trim, { shade: false }); }
  w.panel(0, L, E, E + .9, trim, { d: .04 }); if (fine > 1) w.dentils(.2, L - .2, E + .9, E + 1.08, .1, .12, .26, trim); m.solid(() => w.mould(0, L, E + 1.05, PROFILE.cornice(.75, .7), trim)); w.panel(0, L, E + 1.8, T - .25, tile); w.block(0, L, T - .25, T, .06, trim, { shade: false });
  w.block(L / 2 - 3.2, L / 2 + 3.2, T, T + 1.1, .06, tile, { d0: -.3 }); w.block(L / 2 - 3.4, L / 2 + 3.4, T + 1.1, T + 1.32, .12, trim, { d0: -.36 }); w.panel(L / 2 - 2.4, L / 2 + 2.4, T + .2, T + .9, trim, { d: .08, orn: 'swags' });
  // The upright sign: a red blade from above the marquee to over the roof, the six letters one below the other on both sides.
  const bx = x0 + L / 2 - .2, z0 = M + 1.2, z1 = T + 1.6, out = 3.3, thick = .46; m.solid(() => { m.box(bx, y - out / 2 - .15, thick, out - .3, z0, z1, red); m.lathe(bx, y - out / 2 - .15, z1, [[.5, 0], [.62, .25], [.4, .6], [.12, .8]], red, { n: 8 }); });
  for (const [a, b] of [[[bx + thick / 2 + .01, y - out], [bx + thick / 2 + .01, y - .3]], [[bx - thick / 2 - .01, y - .3], [bx - thick / 2 - .01, y - out]]]) { const v = m.wall(a, b), one = (z1 - z0 - .8) / 6; [...'APOLLO'].forEach((c, i) => v.text(c, v.L / 2, z1 - .75 - (i + .62) * one, one * .62, neon, { d: .012, wide: 1.25 })); if (fine > 1) for (const u of [.22, v.L - .22]) for (let k = 0; k < 24; k++) v.panel(u - .05, u + .05, z0 + .3 + k * (z1 - z0 - .6) / 23 - .05, z0 + .3 + k * (z1 - z0 - .6) / 23 + .05, lamp, { d: .01 }); }
  for (const z of [z0 + 1.5, z1 - 2.5]) m.bar([bx, y, z + 1.6], [bx, y - out + .4, z], .03, base, 4);
}

/** The lower floors of a large house along its measured outline: on every long wall bays `bay` metres wide with an arched opening below and a window above, all in banded stone; short walls (round corners) are banded stone with a window. Returns the walls. `plain(i)`: walls without openings (party walls). `door`: { wall, glass } puts doors in the middle bay of one wall. */
function foot(m, outline, { bay = 4, G = 5.2, T = 9.3, stone, trim, shop, sash, plain = () => false, door, arch = true }) {
  const walls = m.around(outline), fine = m.fine; walls.forEach((w, i) => {
    const L = w.L; if (plain(i)) { w.panel(0, L, 0, T, stone); return; }
    if (L < 2 * bay) { const h = L > 1.2 ? [{ u0: L / 2 - .42, u1: L / 2 + .42, z0: G + .9, z1: T - 1.1 }] : []; w.openings(0, L, 0, T, [...(L > 1.2 ? [{ u0: L / 2 - .42, u1: L / 2 + .42, z0: 1.1, z1: G - 1.2 }] : []), ...h], stone, sash, { deep: .3 }); }
    else { const n = Math.max(1, Math.round((L - 1.6) / bay)), one = (L - 1.6) / n, holes = []; for (let k = 0; k < n; k++) { const u = .8 + (k + .5) * one, mid = door && door.wall === i && k === (n >> 1); holes.push({ u0: u - one * .34, u1: u + one * .34, z0: mid ? .05 : .55, z1: G - .75, arch: arch ? 'round' : undefined, glass: mid ? door.glass : shop }, { u0: u - one * .22, u1: u + one * .22, z0: G + .85, z1: T - 1.05, glass: sash }); }
      w.openings(0, L, 0, T, holes, stone, shop, { deep: .38 }); if (fine) for (const h of holes) if (h.glass === sash) { w.surround(h, .18, .06, trim); w.block(h.u0 - .3, h.u1 + .3, h.z0 - .16, h.z0, .12, trim, { shade: false }); } else if (fine > 1) w.surround(h, .22, .07, trim, { key: true }); }
    w.mould(0, L, 0, [[0, 0], [.12, 0], [.12, .45], [.06, .52], [0, .52]], trim, { lid: false }); w.mould(0, L, G - .25, PROFILE.cornice(.42, .22), trim);
  }); return walls;
}

/** The Ansonia, Broadway from 73rd to 74th Street (1904): its two lowest floors in banded limestone with arched shop fronts, the round corner towers, and the long balcony with its iron railing; above that the plain shape goes on. Outline measured; bays, arches and balcony by memory of photographs, depths by eye. */
export function ansonia(m) {
  const fine = m.fine, stone = m.look('banded limestone', { colour: '#cfc8b6', skin: 1, blocks: [1.4, .42, .035, .8], bond: .5, dirt: 1.3, vary: .9, night: .2 }), trim = m.look('mouldings', { colour: '#d3ccbb', skin: 1, grain: .7, relief: .6, dirt: 1.3, night: .15 }), iron = m.look('iron', { colour: '#1f201e', skin: 5, shine: .2, rough: .5 }), lace = m.look('balcony railing', { kind: 'cutout', colour: '#1f201e', skin: 5 }), shop = m.look('shop glass', { kind: 'shop', colour: '#2a2723', panes: [2, 1], bar: .04, frame: .07, glass: '#2f3a3c', lit: 1 }), sash = m.look('sash', { kind: 'window', colour: '#3a3833', panes: [2, 2], bar: .04, frame: .08, blinds: .55, lit: .45 }), doors = m.look('doors', { kind: 'shop', colour: '#6f5a35', panes: [3, 1], bar: .06, frame: .1, glass: '#2a2622', lit: 1 }), cloth = m.look('canopy', { colour: '#2c3a31', skin: 4, dirt: .4 });
  const T = 9.3, outline = [[-32.94, -32.25], [32.39, -31.03], [33.9, -30.87], [35.23, -30.07], [36.16, -28.87], [36.54, -27.39], [36.38, -25.88], [35.62, -24.53], [34.46, -23.57], [18.08, 25.02], [18.86, 26.49], [19.01, 28.18], [18.53, 29.74], [17.47, 31.04], [16, 31.82], [14.35, 31.99], [12.74, 31.49], [-35.08, 30.62], [-34.5, -1.32], [-34.42, -4.54], [-35.96, -4.55], [-35.5, -29.33], [-34.74, -31.19]];
  const walls = foot(m, outline, { bay: 4.1, T, stone, trim, shop, sash, plain: i => i >= 17, door: { wall: 0, glass: doors } });
  // The balcony all around the streets: a deep shelf on brackets and a railing of iron scrolls.
  walls.forEach((w, i) => { if (i >= 17) return; const L = w.L; m.solid(() => w.mould(0, L, T - .55, [[0, 0], [.1, .04], [.16, .2], [.85, .26], [.85, .5], [.9, .55], [0, .55]], trim)); if (fine > 1 && L > 8) w.row(.8, L - .8, 2.05, u => w.bracket(u, T - .5, .26, .5, .6, trim));
    w.quad([[0, T, .84], [L, T, .84], [L, T + 1.02, .84], [0, T + 1.02, .84]], [0, 0, 1], lace, { orn: 'grille', uv: [[0, 0], [w.strip('grille', L, 1.02, 1.1), 0], [w.strip('grille', L, 1.02, 1.1), 1], [0, 1]], open: .9 }); w.block(0, L, T + 1.0, T + 1.06, .87, iron, { d0: .81, shade: false }); });
  // The entrance on 73rd Street: a canopy over the doors in the middle.
  const s = walls[0], u = .8 + (Math.round((s.L - 1.6) / 4.1) >> 1) * ((s.L - 1.6) / Math.round((s.L - 1.6) / 4.1)) + (s.L - 1.6) / Math.round((s.L - 1.6) / 4.1) / 2; m.solid(() => { s.block(u - 2.4, u + 2.4, 4.15, 4.4, 3.2, cloth); }); for (const o of [-2.3, 2.3]) { const [x, y] = s.at(u + o, 3.1); m.bar([x, y, 0], [x, y, 4.15], .04, iron, 5); }
}

/** A buttress on a wall in stages that step back, each [top, how far out], with a sloped cap on each and a small spire on the last. */
function buttress(m, w, u0, u1, stages, look, trim, spire = 0) {
  let z = 0; m.solid(() => { for (const [top, d] of stages) { w.block(u0, u1, z, top, d, look, { skip: z ? 'b' : 'b' }); w.quad([[u0, top, d], [u1, top, d], [u1, top + d * .9, 0], [u0, top + d * .9, 0]], [0, .7, .7], trim); z = top; } });
  if (spire) { const [top, d] = stages.at(-1), [x, y] = w.at((u0 + u1) / 2, d / 2), r = Math.min(u1 - u0, d) * .62; m.solid(() => { m.lathe(x, y, top, [[r, 0], [r, spire * .3], [r * 1.15, spire * .32], [r * .8, spire * .4], [.05, spire]], trim, { n: 4, smooth: false, from: 45, to: 405 }); }); }
}
/** A round window on a wall: a disc of coloured glass, a moulded rim, `n` spokes and two rings of stone bars. */
function rose(m, w, u, z, r, d, glass, trim, n = 12) {
  const k = m.fine > 1 ? 32 : 16, p = (a, q, e = d) => [u + Math.cos(a) * q, z + Math.sin(a) * q, e], at = (a, q, e) => { const [c, h, o] = p(a, q, e); return [...w.at(c, o), h]; };
  for (let i = 0; i < k; i++) { const a = i / k * 2 * Math.PI, b = (i + 1) / k * 2 * Math.PI; w.quad([[u, z, d], p(a, r), p(b, r), [u, z, d]], [0, 0, 1], glass, { uv: [[.5, 1], [.5 + Math.cos(a) / 2, 1 + Math.sin(a)], [.5 + Math.cos(b) / 2, 1 + Math.sin(b)], [.5, 1]], seed: 9 });
    w.quad([p(a, r, d), p(b, r, d), p(b, r * 1.04, d + .5), p(a, r * 1.04, d + .5)], [-Math.cos(a), -Math.sin(a), .3], trim, { open: .6 }); w.quad([p(a, r * 1.04, d + .5), p(b, r * 1.04, d + .5), p(b, r * 1.16, d + .5), p(a, r * 1.16, d + .5)], [0, 0, 1], trim); w.quad([p(a, r * 1.16, d + .5), p(b, r * 1.16, d + .5), p(b, r * 1.2, d + .15), p(a, r * 1.2, d + .15)], [Math.cos(a), Math.sin(a), .4], trim); }
  if (!m.fine) return; for (let i = 0; i < n; i++) { const a = (i + .5) / n * 2 * Math.PI, b = (i + 1.5) / n * 2 * Math.PI; m.bar(at(a, r * .2, d + .12), at(a, r, d + .12), r * .017, trim, 4); for (const q of [.2, .62]) m.bar(at(a, r * q, d + .12), at(b, r * q, d + .12), r * .017, trim, 4); if (m.fine > 1) { const c = (i + 1) / n * 2 * Math.PI; m.bar(at(a, r * .62, d + .12), at(c, r * .86, d + .12), r * .012, trim, 4); m.bar(at(c, r * .86, d + .12), at(b, r * .62, d + .12), r * .012, trim, 4); } }
}

/** Cathedral of St. John the Divine, Amsterdam Avenue at 112th Street: its west front (1920s to 1982, never finished). Five doorways under gables, the great rose window, a gallery of small arches, the bases of the two towers with their tall windows and buttresses. Widths of the three parts and heights are measured; the doorways, windows and buttresses are placed by memory of photographs, their depths by eye. No figures in the doorways. */
export function stJohn(m) {
  const fine = m.fine, stone = m.look('granite', { colour: '#cbc1aa', skin: 6, blocks: [1.25, .5, .014, .5], bond: .5, dirt: 1.25, vary: 1.2, night: .2 }), trim = m.look('limestone', { colour: '#d8d0bd', skin: 1, grain: .8, relief: .7, dirt: 1.3, night: .3 }), carved = m.look('carving', { colour: '#d2cab7', skin: 1, grain: .7, carve: 1.4, dirt: 1.4, night: .3 }), bronze = m.look('bronze doors', { colour: '#5a4a30', skin: 5, grain: .6, shine: .3, rough: .5, gold: .4, night: .2 }), glass = m.look('stained glass', { kind: 'window', colour: '#3a362e', panes: [2, 6], bar: .06, frame: .1, blinds: 0, glass: '#1c2440', lit: .7 }), wheel = m.look('rose glass', { kind: 'window', colour: '#3a362e', panes: [1, 1], bar: .0, frame: .0, blinds: 0, glass: '#232a52', lit: 1 }), wood = m.look('oak doors', { colour: '#4d3a26', skin: 5, grain: .8 });
  const N = m.wall([-87, 18], [-87, 5.5]), C = m.wall([-86, 5.5], [-86, -21.5]), S = m.wall([-87, -21.5], [-87, -36]), door = (w, u, half, top, o = {}) => ({ u0: u - half, u1: u + half, z0: .9, z1: top, arch: 'pointed', glass: o.glass || wood, deep: o.deep ?? 1.3 });
  // The towers' bases: a doorway, a tall window of two lights above it, a smaller one on top; buttresses at both corners.
  for (const [w, top] of [[N, 47], [S, 47.4]]) { const L = w.L, c = L / 2, holes = [door(w, c, 2.2, 10.5), { u0: c - 2.5, u1: c + 2.5, z0: 23, z1: 37, arch: 'pointed', glass, deep: .9, count: 2 }, { u0: c - 1.6, u1: c + 1.6, z0: 39.5, z1: 44.6, arch: 'pointed', glass, deep: .7 }];
    w.openings(0, L, 0, top, holes, stone, glass, { side: trim }); if (fine) for (const h of holes) w.surround(h, h.z0 < 2 ? .5 : .32, .16, trim); m.solid(() => w.pediment(c - 3.4, c + 3.4, 11.2, 5.2, .5, trim, { orn: 'tracery', thick: .5 })); w.panel(0, L, 17.6, 20.4, carved, { d: .06, orn: 'gothic_arcade', motif: 1.1 });
    for (const z of [17.3, 20.4, 38.2]) w.mould(0, L, z, PROFILE.sill(.4, .3), trim); w.mould(0, L, top - .6, PROFILE.cornice(.6, .4), trim); if (fine) { w.block(c - .12, c + .12, 23, 33.5, -.55, trim, { d0: -.75, shade: false }); w.panel(c - 1.2, c + 1.2, 33.6, 36, carved, { d: -.7, orn: 'quatrefoil' }); }
    m.poly([[-87, w.at(0)[1], .9], [-87 - 2.6, w.at(0)[1], .9], [-87 - 2.6, w.at(L)[1], .9], [-87, w.at(L)[1], .9]].reverse(), trim);
    for (const u of [0, L]) buttress(m, w, u - 1.3, u + 1.3, [[14, 1.6], [26, 1.25], [38, .95], [top + 3, .7]], stone, trim, 6);
  }
  // Between them: the great doorway with two smaller ones, the gallery, the rose in its pointed frame, and the plain wall where the gable was to rise.
  { const w = C, L = w.L, c = L / 2, holes = [door(w, c - 9.2, 1.9, 9.6), door(w, c, 4.3, 14.6, { glass: bronze, deep: 2.2 }), door(w, c + 9.2, 1.9, 9.6)]; w.openings(0, L, 0, 21, holes, stone, bronze, { side: trim, d: 0 }); for (const h of holes) if (fine) w.surround(h, h === holes[1] ? .9 : .45, .22, trim);
    m.solid(() => { w.pediment(c - 6.2, c + 6.2, 15.4, 7.6, .7, trim, { orn: 'tracery', thick: .6 }); for (const s of [-1, 1]) w.pediment(c + s * 9.2 - 2.9, c + s * 9.2 + 2.9, 10.2, 4.6, .5, trim, { orn: 'tracery', thick: .45 }); });
    if (fine) { w.block(c - .35, c + .35, .9, 9.2, -1.6, trim, { d0: -2.2, shade: false }); w.panel(c - 4.2, c + 4.2, 9.3, 9.9, carved, { d: -2.15, orn: 'rinceau', motif: 1.4 }); }
    w.panel(0, L, 21, 24.4, carved, { d: .08, orn: 'gothic_arcade', motif: 1.25 }); for (const z of [20.7, 24.4]) w.mould(0, L, z, PROFILE.sill(.45, .32), trim);
    w.panel(0, L, 24.85, 50, stone); const R = 6.1, Z = 33.4; rose(m, w, c, Z, R, .05, wheel, trim, 12); if (fine) { const pts = [[c - 9.4, 25.2], [c - 9.4, 36], [c - 6.5, 43], [c, 47.2], [c + 6.5, 43], [c + 9.4, 36], [c + 9.4, 25.2]]; for (let i = 0; i + 1 < pts.length; i++) m.bar([...w.at(pts[i][0], .2), pts[i][1]], [...w.at(pts[i + 1][0], .2), pts[i + 1][1]], .32, trim, 5); }
    w.mould(0, L, 49.4, PROFILE.cornice(.6, .4), trim); m.poly([[-86, 5.5, .9], [-89.6, 5.5, .9], [-89.6, -21.5, .9], [-86, -21.5, .9]], trim);
    for (const s of [-1, 1]) buttress(m, w, c + s * 5.9 - .7, c + s * 5.9 + .7, [[19, 1.1], [24.6, .6]], stone, trim, 4.5);
  }
  // Steps the whole width of the front.
  const front = m.wall([-89.6, 19.3], [-89.6, -37.3]); front.steps(0, front.L, .9, 5, .36, trim, { wrap: true }); for (const [a, b] of [[[-87, 19.3], [-89.6, 19.3]], [[-89.6, -37.3], [-87, -37.3]]]) m.wall(a, b).panel(0, 2.6, 0, .9, trim);
  m.poly([[-87, 19.3, .9], [-89.6, 19.3, .9], [-89.6, -37.3, .9], [-87, -37.3, .9]], trim);
}

/** James A. Farley Building, the General Post Office on Eighth Avenue (1912): only the front on the avenue. The flight of steps a block wide, twenty Corinthian columns, the wall with doors and windows behind them, the entablature with the inscription, and the two end pavilions. Lengths, heights and the places of the columns are measured; doors, windows and mouldings by memory of photographs, depths by eye. */
export function farley(m) {
  const fine = m.fine, stone = m.look('granite', { colour: '#cfc9be', skin: 6, blocks: [2.2, .75, .012, .4], bond: .5, dirt: 1.15, vary: 1, night: .3 }), smooth = m.look('columns', { colour: '#d3cdc2', skin: 6, blocks: [30, 1.5, .008, .3], bond: 0, dirt: 1.1, night: .5 }), trim = m.look('mouldings', { colour: '#d2ccc1', skin: 6, grain: .7, relief: .6, dirt: 1.2, night: .3 }), tread = m.look('steps', { colour: '#bdb8ae', skin: 6, dirt: .9, night: .1 }), cut = m.look('cut letters', { colour: '#c9c3b8', skin: 6, grain: .4, relief: .4, carve: 2 }), bronze = m.look('bronze', { colour: '#4a4030', skin: 5, grain: .6, shine: .3, rough: .5, gold: .3 }), grille = m.look('grilles', { kind: 'cutout', colour: '#3a3428', skin: 5 }), sash = m.look('sash', { kind: 'window', colour: '#3c3a34', panes: [3, 4], bar: .05, frame: .1, blinds: .2, lit: .6 }), doors = m.look('doors', { kind: 'shop', colour: '#4a4030', panes: [2, 1], bar: .08, frame: .12, glass: '#2a2824', lit: 1 }), lamp = m.look('lamps', { colour: '#f1e6c4', skin: 4, night: 3 });
  const F = 4.42, B = 16.7, E = 21.2, A = 23.7, y0 = -44.3, y1 = 45.2, X = 113.7, cols = Array.from({ length: 20 }, (_, i) => -42.3 + i * (84.9 / 19));
  // The steps, as wide as the colonnade, and the floor of the porch.
  const w0 = m.wall([115.6, y0], [115.6, y1]); w0.steps(0, w0.L, F, 22, .5, tread); m.poly([[X, y0, F + .01], [115.62, y0, F + .01], [115.62, y1, F + .01], [X, y1, F + .01]], tread);
  m.solid(() => { for (const y of [y0 - .55, y1 + .55]) { m.box(121.15, y, 11.1, 1.1, 0, F * .55, stone, { top: trim }); m.box(117.1, y, 3, 1.1, 0, F + 1, stone, { top: trim }); } });
  // The wall behind the columns: a door or a window in every bay, a square window above each, under a band of carving.
  const w = m.wall([X, y0], [X, y1]), holes = []; for (let i = 0; i < 19; i++) { const u = (cols[i] + cols[i + 1]) / 2 - y0, d = i > 5 && i < 13; holes.push({ u0: u - 1.15, u1: u + 1.15, z0: F + (d ? .05 : 1.1), z1: F + 5.6, glass: d ? doors : sash, deep: .6 }, { u0: u - 1.15, u1: u + 1.15, z0: F + 7.4, z1: F + 10.2, glass: sash, deep: .5 }); }
  w.openings(0, w.L, F, B, holes, stone, sash); if (fine) for (const h of holes) { w.surround(h, .28, .1, trim); if (h.z0 < F + 2) w.mould(h.u0 - .4, h.u1 + .4, h.z1 + .34, PROFILE.cornice(.34, .3), trim, { caps: true }); if (fine > 1 && h.glass === sash && h.z0 > F + 1 && h.z0 < F + 2) w.panel(h.u0, h.u1, h.z0, h.z1, grille, { d: -.2, orn: 'grille', open: .9 }); }
  w.panel(0, w.L, B - 1.1, B, trim, { d: .04, orn: 'greek_key', motif: .9 }); m.poly([[X, y1, B], [118.2, y1, B], [118.2, y0, B], [X, y0, B]], trim, { open: .45 });
  m.solid(() => { for (const y of cols) m.column(116.9, y, F, B, .76, 'corinthian', smooth, { flutes: fine > 1 ? 24 : 0, n: fine > 1 ? 16 : 10 }); });
  // The entablature over them, with the words about the couriers, and the attic.
  const e = m.wall([117.75, y0], [117.75, y1]), L = e.L; e.panel(0, L, B, B + 1.5, trim); for (const z of [B + .5, B + 1.0]) e.block(0, L, z, z + .04, .03, trim, { shade: false }); e.mould(0, L, B + 1.5, PROFILE.band(.16, .1), trim, { lid: false }); e.panel(0, L, B + 1.66, B + 3.1, stone);
  e.text('NEITHER SNOW NOR RAIN NOR HEAT NOR GLOOM OF NIGHT STAYS THESE COURIERS FROM THE SWIFT COMPLETION OF THEIR APPOINTED ROUNDS', L / 2, B + 2.15, .52, cut, { d: .012, wide: 1.02 });
  if (fine > 1) e.dentils(.1, L - .1, B + 3.1, B + 3.34, .14, .16, .34, trim); e.mould(0, L, B + 3.3, PROFILE.cornice(E - B - 3.3, 1.1), trim); e.panel(0, L, E, A, stone, { d: -.5 }); e.mould(0, L, A - .3, PROFILE.band(.3, .12), trim, { d0: -.5, lid: false });
  // The pavilions at both ends: a great niche with a window between pairs of flat columns.
  for (const s of [-1, 1]) { const a = s < 0 ? -58.6 : y1, b = s < 0 ? y0 : 59, p = m.wall([114.4, a], [114.4, b]), l = p.L, c = l / 2, h = { u0: c - 2.3, u1: c + 2.3, z0: F + 1.4, z1: F + 11, arch: 'round', glass: sash, deep: .9, count: 2 };
    p.openings(0, l, 0, B, [h], stone, sash); if (fine) p.surround(h, .5, .16, trim, { key: true }); for (const u of [.9, c - 3.6, c + 3.6, l - .9]) p.pilaster(u, 1.3, F, B, .22, 'corinthian', trim); p.mould(0, l, F - .4, PROFILE.cornice(.4, .25), trim);
    p.panel(0, l, B, B + 3.1, stone, { d: .1 }); p.mould(0, l, B + 3.3, PROFILE.cornice(E - B - 3.3, 1.1), trim); if (fine > 1) p.dentils(.1, l - .1, B + 3.1, B + 3.34, .14, .16, .34, trim); p.panel(0, l, E, 27.6, stone); p.mould(0, l, 27, PROFILE.cornice(.6, .35), trim); p.panel(c - 2.6, c + 2.6, E + 1.2, E + 4.6, trim, { d: .06, orn: 'wreath' });
    for (const [q, r] of [[[114.4, s < 0 ? b : a], [X, s < 0 ? b : a]]]) { const side = s < 0 ? m.wall(q, r) : m.wall(r, q); side.panel(0, side.L, 0, 27.6, stone); } }
  // Two lamp posts on the steps.
  if (fine) for (const y of [cols[6] + 2.2, cols[12] + 2.2]) { m.lathe(121, y, 2.2, [[.32, 0], [.2, .3], [.09, .6], [.07, 3.2], [.16, 3.4]], bronze, { n: 8 }); m.lathe(121, y, 5.6, [[.12, 0], [.34, .2], [.34, .7], [.1, .95]], lamp, { n: 8 }); }
}

/** A temple front that looks towards the building's own -x (turn the building's axes in famous-list.js until it does): steps, a row of columns, the wall behind them with doors and windows, an entablature on three sides and a pediment.
 * o: X the wall, C the line of the columns, y0 to y1 the width, F floor, B top of the columns, E top of the cornice, cols their places, r their thickness, order; steps: [x of the top edge, y from, y to, how many, tread], cheeks: blocks beside them;
 * doors: which bays have one, rows: [[sill, head], ...] of the windows above the floor, text and size, ped: height of the pediment (0 for a flat top with an attic `attic` high), orn: what fills it, colour and blocks of the stone. */
function portico(m, o) {
  const fine = m.fine, c = o.colour || '#cdc8be', stone = m.look('stone', { colour: c, skin: 6, blocks: o.blocks || [1.9, .7, .012, .4], bond: .5, dirt: 1.15, vary: 1, night: .3 }), smooth = m.look('columns', { colour: o.shaft || c, skin: 6, blocks: [30, 1.6, .008, .3], bond: 0, dirt: 1.1, night: .5 }), trim = m.look('mouldings', { colour: o.trim || c, skin: 6, grain: .7, relief: .6, dirt: 1.2, night: .3 }), tread = m.look('steps', { colour: o.tread || '#bcb7ad', skin: 6, dirt: .9, night: .1 }), cut = m.look('cut letters', { colour: c, skin: 6, grain: .4, relief: .4, carve: 2 }), sash = m.look('sash', { kind: 'window', colour: '#3c3a34', panes: o.panes || [3, 5], bar: .05, frame: .1, blinds: .2, lit: .5 }), doors = m.look('bronze doors', { kind: 'shop', colour: o.door || '#4f4330', panes: [2, 3], bar: .09, frame: .14, glass: '#2a2824', lit: 1 }), roof = m.look('roof', { colour: o.roof || '#7f8a80', skin: 5, grain: .5 });
  const { X, C, y0, y1, F, B, E, cols, r } = o, order = o.order || 'corinthian', mid = (y0 + y1) / 2, [sx, sa, sb, sn, st] = o.steps || [0, mid, mid, 0, 0], P = C - r * 1.9, front = C - r * 1.1, over = o.over ?? .3, half = o.half || 1.2;
  // The steps and the floor of the portico.
  const s = m.wall([sx, sb], [sx, sa]); if (sn) s.steps(0, s.L, F, sn, st, tread); if (sn) m.solid(() => { if (o.cheeks) for (const y of [sb + o.cheeks / 2, sa - o.cheeks / 2]) { m.box(sx - sn * st / 2, y, sn * st, o.cheeks, 0, F * .55, stone, { top: trim }); m.box(sx - o.cheeks / 2, y, o.cheeks, o.cheeks, 0, F + .9, stone, { top: trim }); } });
  m.poly([[P, y0, F], [X, y0, F], [X, y1, F], [P, y1, F]], tread); for (const [a, b] of [[[X, y1], [P, y1]], [[P, y1], [P, sb]], [[P, sa], [P, y0]], [[P, y0], [X, y0]]]) { const w = m.wall(a, b); if (w.L > .05 && !(o.open && a[0] === b[0])) w.panel(0, w.L, 0, F, stone); }
  // The wall behind the columns.
  const w = m.wall([X, y1], [X, y0]), holes = []; for (let i = 0; i + 1 < cols.length; i++) { const u = y1 - (cols[i] + cols[i + 1]) / 2, d = o.doors.includes(i); holes.push({ u0: u - half, u1: u + half, z0: F + (d ? .05 : 1.3), z1: F + (o.head || 5.4), glass: d ? doors : sash, deep: .6, arch: d ? o.arch : undefined }); for (const [a, b] of o.rows || []) holes.push({ u0: u - half + .1, u1: u + half - .1, z0: F + a, z1: F + b, glass: sash, deep: .5 }); }
  w.openings(0, w.L, F, B, holes, stone, sash); if (fine) for (const h of holes) { w.surround(h, .26, .1, trim); if (h.z0 < F + 2 && !h.arch) w.mould(h.u0 - .4, h.u1 + .4, h.z1 + .32, PROFILE.cornice(.34, .3), trim, { caps: true }); }
  for (const u of [.9, w.L - .9]) w.pilaster(u, r * 1.7, F, B, .3, order, trim); m.poly([[front, y1, B], [X, y1, B], [X, y0, B], [front, y0, B]], trim, { open: .45 });
  m.solid(() => { for (const y of cols) m.column(C, y, F, B, r, order, smooth, { flutes: fine > 1 && o.flutes !== 0 ? 24 : 0, n: fine > 1 ? 16 : 10 }); for (const [x, y] of o.more || []) m.column(x, y, F, B, r, order, smooth, { flutes: fine > 1 && o.flutes !== 0 ? 24 : 0, n: fine > 1 ? 16 : 10 }); });
  // The entablature on three sides, and the pediment or the attic.
  const k = (E - B) / 3.9, e = m.wall([front, y1 + over], [front, y0 - over]), L = e.L, sides = [m.wall([X, y1 + over], [front, y1 + over]), m.wall([front, y0 - over], [X, y0 - over])];
  for (const q of [e, ...sides]) { q.panel(0, q.L, B, B + 1.5 * k, trim); for (const z of [B + .5 * k, B + 1.0 * k]) q.block(0, q.L, z, z + .04, .03, trim, { shade: false }); q.mould(0, q.L, B + 1.5 * k, PROFILE.band(.16 * k, .1), trim, { lid: false }); q.panel(0, q.L, B + 1.66 * k, B + 3.1 * k, stone); if (fine > 1) q.dentils(.1, q.L - .1, B + 3.1 * k, B + 3.34 * k, .14, .16, .34, trim); q.mould(0, q.L, B + 3.3 * k, PROFILE.cornice(E - B - 3.3 * k, .9 * k), trim); if (o.attic) { q.panel(0, q.L, E, E + o.attic, stone, { d: -.4 }); q.mould(0, q.L, E + o.attic - .3, PROFILE.band(.3, .12), trim, { d0: -.4, lid: false }); } }
  if (o.text) e.text(o.text, L / 2, B + 2.12 * k, o.size || .62, cut, { d: .012, wide: 1.02 });
  if (o.ped) { m.solid(() => e.pediment(0, L, E, o.ped, .9 * k, trim, { orn: o.orn, thick: .7 * k })); if (fine && o.blocksOn !== 0) for (const u of [.5, L / 2, L - .5]) { const [x, y] = e.at(u, .2); m.box(x, y, 1, 1, u === L / 2 ? E + o.ped : E, (u === L / 2 ? E + o.ped : E) + 1.1, trim); }
    m.poly([[front, y0 - over, E], [X, y0 - over, E], [X, mid, E + o.ped], [front, mid, E + o.ped]], roof); m.poly([[front, mid, E + o.ped], [X, mid, E + o.ped], [X, y1 + over, E], [front, y1 + over, E]], roof);
  } else m.poly([[front, y0 - over, E + (o.attic || 0)], [X, y0 - over, E + (o.attic || 0)], [X, y1 + over, E + (o.attic || 0)], [front, y1 + over, E + (o.attic || 0)]], roof);
}

/** New York County Courthouse on Foley Square (1927): the portico. The wide flight of steps, ten Corinthian columns, the wall with three doors behind them, the entablature with its sentence and the pediment. Its own axes are turned so that the portico is straight. Lengths, the columns' places and heights are measured; doors, windows and mouldings by memory of photographs; the figures in the pediment and on its top are left out, leaves stand in for them. */
export function countyCourt(m) {
  portico(m, { X: -38.75, C: -50.45, y0: -24.2, y1: 19.4, F: 6.2, B: 22.2, E: 26.1, cols: Array.from({ length: 10 }, (_, i) => 16.4 - i * (37.6 / 9)), r: .98, steps: [-52.3, -21.5, 16.7, 34, .288], cheeks: 2.2, doors: [3, 4, 5], rows: [[7.2, 10.4], [11.9, 14.3]], text: 'THE TRUE ADMINISTRATION OF JUSTICE IS THE FIRMEST PILLAR OF GOOD GOVERNMENT', ped: 5.6, orn: 'foliage' });
}

/** Tweed Courthouse behind City Hall (1881): the portico on Chambers Street, with its steep flight of steps, four Corinthian columns and the pediment. The places of the columns, the width and the heights are measured; doors, windows and mouldings by memory. */
export function tweed(m) {
  portico(m, { X: -27.75, C: -30.8, y0: -7.9, y1: 9.6, F: 5.2, B: 20.4, E: 24.05, cols: [8.2, 3.35, -1.45, -6.3], r: .72, steps: [-32.15, -7.9, 9.6, 28, .2], cheeks: 0, doors: [0, 1, 2], arch: 'round', head: 5.2, rows: [[7, 10.3], [11.4, 13.9]], ped: 3.6, orn: 'foliage', colour: '#cfcdc6', blocks: [1.6, .6, .01, .35], blocksOn: 0, half: 1.35 });
}

/** Low Memorial Library of Columbia University (1897): the front towards the campus. The great steps, ten Ionic columns, the wall behind them with the doors, and the attic over the cornice. The columns' places, widths and the heights of the floor and the roof are measured; the height of the columns, doors and windows by memory; the long inscription of the attic is left out. */
export function low(m) {
  portico(m, { X: -29.72, C: -31.72, y0: -17.2, y1: 17.2, F: 4.6, B: 16.2, E: 19.05, cols: Array.from({ length: 10 }, (_, i) => 12.98 - i * 2.884), r: .68, order: 'ionic', steps: [-33, -20, 20, 26, .35], cheeks: 0, doors: [3, 4, 5], head: 6, rows: [], attic: 2.2, text: 'THE LIBRARY OF COLUMBIA UNIVERSITY', size: .5, colour: '#d2cbbb', blocks: [1.5, .55, .01, .35], half: .85, over: 0 });
}

/** Brooklyn Museum (1897): the portico over the glass entrance. Six Ionic columns on their podium, the wall behind them, the entablature and the pediment. The columns' places, the width and the heights are measured; doors, windows and mouldings by memory; leaves stand in for the figures in the pediment. The glass pavilion below stays the plain shape. */
export function brooklynMuseum(m) {
  portico(m, { X: -46.2, C: -50.85, y0: -23.6, y1: 6.5, F: 8.9, B: 25.5, E: 29, cols: Array.from({ length: 6 }, (_, i) => 5.35 - i * 5.55), r: .9, order: 'ionic', doors: [1, 2, 3], head: 6.2, rows: [[8.6, 12.4]], ped: 4.6, orn: 'foliage', colour: '#d5cfc1', blocks: [1.7, .6, .01, .35], half: 1.5, blocksOn: 0 });
}

/** New-York Historical Society on Central Park West (1908): the middle of the front, six Ionic columns standing on the ground floor before the wall, with the attic over them. The columns' places and the heights are measured; windows and mouldings by memory. */
export function historical(m) {
  portico(m, { X: -26.62, C: -27.42, y0: -13.7, y1: 13.7, F: 7, B: 17.2, E: 19.4, cols: Array.from({ length: 6 }, (_, i) => 12 - i * 4.8), r: .66, order: 'ionic', doors: [], head: 5.6, rows: [[6.7, 8.9]], attic: 4.75, open: true, colour: '#c9c5bb', blocks: [1.5, .55, .012, .4], half: 1.25, over: 0 });
  const stone = m.look('ground floor', { colour: '#c4c0b6', skin: 6, blocks: [1.6, .5, .03, .6], bond: .5, dirt: 1.2, night: .3 }), doors = m.look('doors', { kind: 'shop', colour: '#4f4330', panes: [2, 3], bar: .09, frame: .14, glass: '#2a2824', lit: 1 }), sash = m.look('low windows', { kind: 'window', colour: '#3c3a34', panes: [2, 3], bar: .05, frame: .1, blinds: .2, lit: .5 });
  const w = m.wall([-28.67, 13.7], [-28.67, -13.7]), holes = [-12, -7.2, -2.4, 2.4, 7.2, 12].map(y => ({ u0: 13.7 - y - 1.1, u1: 13.7 - y + 1.1, z0: 1.4, z1: 5.2, glass: sash, deep: .5 })); holes.push({ u0: 13.7 - 1.5, u1: 13.7 + 1.5, z0: .05, z1: 5.4, glass: doors, deep: .8 });
  w.openings(0, w.L, 0, 7, holes.filter(h => h.glass === doors || Math.abs((h.u0 + h.u1) / 2 - 13.7) > 3), stone, sash); w.mould(0, w.L, 6.6, PROFILE.cornice(.4, .3), m.look('mouldings'));
}

/** Metropolitan Opera House at Lincoln Center (1966): the front on the plaza. Five round arches of travertine as high as the house, the glass wall set back in them, the balcony across it. The width and the height are measured; the arches' width, the balcony and the glass by memory; the two great paintings behind the glass are left out. */
export function opera(m) {
  const fine = m.fine, stone = m.look('travertine', { colour: '#e2dbca', skin: 6, blocks: [1.4, 2.8, .006, .25], bond: 0, dirt: 1.05, vary: .6, night: .6 }), glass = m.look('glass wall', { kind: 'shop', colour: '#6b6250', panes: [5, 9], bar: .05, frame: .08, glass: '#3a3026', lit: 2.2 }), brass = m.look('balcony', { colour: '#d9d2c2', skin: 6, night: .8 }), floor = m.look('plaza steps', { colour: '#cfc8b8', skin: 6, dirt: .9 });
  const w = m.wall([68.45, -20.75], [68.45, 30.95]), L = w.L, bay = L / 5, T = 34.35, holes = Array.from({ length: 5 }, (_, i) => ({ u0: i * bay + 1.15, u1: (i + 1) * bay - 1.15, z0: .05, z1: 30.6, arch: 'round', glass, deep: 2.4 }));
  w.openings(0, L, 0, T, holes, stone, glass, { side: stone }); w.mould(0, L, T - .25, PROFILE.band(.25, .12), stone);
  for (const h of holes) { w.block(h.u0, h.u1, 9.6, 10.1, -1.2, brass, { d0: -2.4, shade: false }); if (fine) { w.block(h.u0, h.u1, 10.1, 11.1, -1.2, brass, { d0: -1.28, shade: false }); for (const u of [h.u0 + (h.u1 - h.u0) / 3, h.u0 + (h.u1 - h.u0) * 2 / 3]) w.block(u - .09, u + .09, .05, 26, -2.2, stone, { d0: -2.4, shade: false }); } }
  w.steps(-1, L + 1, .3, 2, .5, floor);
}

/** Bowery Savings Bank at 130 Bowery (1895): the temple front. Two Corinthian columns between the corner piers, the arched doorway, the entablature and the pediment. The columns' places, the width and the heights are measured; the doorway, the window and the mouldings by memory; leaves stand in for the figures of the pediment. */
export function bowerySavings(m) {
  portico(m, { X: -31.3, C: -32, y0: -10.86, y1: 4.45, F: .5, B: 13.2, E: 15.6, cols: [-.6, -5.9], r: .75, steps: [-33.43, -7.4, .9, 3, .3], doors: [0], arch: 'round', head: 7.6, rows: [[9.3, 11.7]], ped: 3.3, orn: 'foliage', colour: '#cfc8b8', blocks: [1.5, .55, .012, .4], half: 1.9, over: 0, blocksOn: 0 });
}

/** Gould Memorial Library on the old University Heights campus in the Bronx (1899): the portico, six Corinthian columns under a pediment at the head of its steps. The columns' places, the width and the heights are measured; the doors and mouldings by memory. */
export function gould(m) {
  portico(m, { X: -23.8, C: -26.5, y0: -9.4, y1: 7.7, F: 1.6, B: 11, E: 12.9, cols: Array.from({ length: 6 }, (_, i) => 6.12 - i * 2.76), r: .68, steps: [-27.8, -9.4, 7.7, 9, .32], doors: [2], head: 4.6, rows: [], ped: 2.3, orn: 'wreath', colour: '#d8cfb6', shaft: '#d2ccc0', blocks: [.9, .28, .01, .5], half: .8, blocksOn: 0 });
}

/** Macy's at Herald Square: its two lowest floors all round the block, show windows between stone piers with a row of windows over them, and a canopy with the store's name over the entrances on 34th Street, Broadway and Seventh Avenue. The outline is measured; the bays, the heights of the two floors and the canopies are by eye, not from a drawing of the store. Above them the plain shape goes on. */
export function macys(m) {
  const fine = m.fine, stone = m.look('limestone', { colour: '#cbc3b0', skin: 1, blocks: [1.5, .5, .012, .5], bond: .5, dirt: 1.3, vary: .9, night: .25 }), trim = m.look('mouldings', { colour: '#d0c8b6', skin: 1, grain: .7, relief: .6, dirt: 1.3, night: .2 }), shop = m.look('show windows', { kind: 'shop', colour: '#2b2a27', panes: [2, 1], bar: .05, frame: .09, glass: '#3a3630', lit: 1.6 }), sash = m.look('sash', { kind: 'window', colour: '#34322e', panes: [3, 2], bar: .04, frame: .08, blinds: .4, lit: .5 }), doors = m.look('doors', { kind: 'shop', colour: '#8a6c35', panes: [4, 1], bar: .06, frame: .1, glass: '#2c2a26', lit: 1.4 }), metal = m.look('canopy', { colour: '#26241f', skin: 5, shine: .3, rough: .5 }), under = m.look('canopy lights', { colour: '#f1e6c4', skin: 4, night: 2.6 }), white = m.look('white letters', { kind: 'cutout', colour: '#f3efe6', skin: 5, night: 2.5 }), red = m.look('red star', { colour: '#c8201c', skin: 5, night: 1.5 });
  const G = 6, T = 10.8, outline = [[-109.3, 22.87], [-109.25, -27.98], [-107.41, -30.45], [96.84, -30.19], [96.56, -24.28], [109.31, -20.23], [89.63, 30.18], [84.73, 28.29], [83.88, 30.51], [8.43, 29.47], [-91.56, 29.37], [-91.5, 22.81]];
  const walls = foot(m, outline, { bay: 6.4, G, T, stone, trim, shop, sash, plain: i => [3, 4, 6, 7, 10].includes(i), arch: false });
  walls.forEach((w, i) => { if (![3, 4, 6, 7, 10].includes(i)) w.mould(0, w.L, T - .5, PROFILE.cornice(.5, .35), trim); });
  // The entrances: doors in place of a show window, under a dark canopy with the name on its edge and a red star.
  const canopy = (w, u, half) => { w.panel(u - half + .4, u + half - .4, .05, 3.3, doors, { d: -.3 }); m.solid(() => w.block(u - half, u + half, 4.2, 4.95, 3.4, metal)); w.quad([[u - half + .2, 4.19, .2], [u + half - .2, 4.19, .2], [u + half - .2, 4.19, 3.2], [u - half + .2, 4.19, 3.2]], [0, -1, 0], under);
    const [ax, ay] = w.at(u - half, 3.42), [bx, by] = w.at(u + half, 3.42), f = m.wall([ax, ay], [bx, by]); f.text("MACY'S", half + .5, 4.4, .42, white, { d: .01, wide: 1.1 }); if (fine) { const pts = []; for (let k = 0; k < 10; k++) { const a = Math.PI / 2 + k * Math.PI / 5, r = k % 2 ? .13 : .3; pts.push([half - 1.9 + Math.cos(a) * r, 4.58 + Math.sin(a) * r, .012]); } for (let k = 0; k < 10; k++) f.quad([[half - 1.9, 4.58, .012], pts[k], pts[(k + 1) % 10], [half - 1.9, 4.58, .012]], [0, 0, 1], red); } };
  canopy(walls[2], 150, 6); canopy(walls[2], 52, 5); canopy(walls[5], walls[5].L / 2, 6); canopy(walls[0], walls[0].L / 2, 5); canopy(walls[8], 38, 4);
}

/** The two lowest floors of a house in relief along its measured outline, with the looks made from a few words: o.colour and o.blocks of the stone, o.frame of the windows, o.arch for round-headed openings, o.bay, o.G, o.T, o.plain (walls left blank), o.door: [wall, colour]. Returns the walls and the looks. */
function lower(m, outline, o) {
  let a = 0; for (let i = 0; i < outline.length; i++) { const p = outline[i], q = outline[(i + 1) % outline.length]; a += p[0] * q[1] - q[0] * p[1]; } if (a < 0) outline = [...outline].reverse();
  const stone = m.look('stone', { colour: o.colour, skin: o.skin ?? 1, blocks: o.blocks || [1.5, .5, .012, .5], bond: .5, dirt: 1.3, vary: o.vary ?? .9, night: .25 }), trim = m.look('mouldings', { colour: o.trim || o.colour, skin: o.skin ?? 1, grain: .7, relief: .6, dirt: 1.3, night: .2 }), shop = m.look('ground floor glass', { kind: o.grille ? 'window' : 'shop', colour: o.frame || '#2b2a27', panes: o.panes || [2, 1], bar: o.grille ? .07 : .05, frame: .09, glass: o.glass || '#3a3630', blinds: 0, lit: o.lit ?? 1.4 }), sash = m.look('sash', { kind: 'window', colour: o.frame || '#34322e', panes: o.upper || [2, 2], bar: .04, frame: .08, blinds: .4, lit: .5 }), doors = m.look('doors', { kind: 'shop', colour: o.door?.[1] || '#8a6c35', panes: [3, 1], bar: .06, frame: .1, glass: '#2c2a26', lit: 1.4 });
  const plain = o.plain || [], walls = foot(m, outline, { bay: o.bay, G: o.G, T: o.T, stone, trim, shop, sash, plain: i => plain.includes(i), arch: !!o.arch, door: o.door ? { wall: o.door[0], glass: doors } : undefined });
  walls.forEach((w, i) => { if (!plain.includes(i)) w.mould(0, w.L, o.T - .5, PROFILE.cornice(.5, o.ledge ?? .35), trim); }); return { walls, stone, trim, doors };
}

/** Federal Reserve Bank of New York on Liberty Street (1924): its two lowest floors, great blocks of stone with round-headed barred windows, as on a palace of Florence. The outline is measured; the bays and heights are by eye. */
export function fed(m) { lower(m, [[52.74, -42.22], [54.53, -41.1], [56.79, -19.55], [55.22, -17.57], [-50.87, 41.54], [-55, 39.69], [-65.04, -3.17]], { colour: '#b3a892', blocks: [1.7, .62, .05, 1.2], vary: 1.6, arch: true, grille: true, panes: [3, 6], glass: '#23262a', lit: .4, frame: '#1f1f1d', bay: 6.6, G: 7.4, T: 13.9, ledge: .5, door: [4, '#3a342a'] }); }

/** Cooper Union's Foundation Building on Cooper Square (1859): its two lowest floors of brownstone with round arches all round. The outline is measured; the bays and heights are by eye. */
export function cooperUnion(m) { lower(m, [[8.92, 29.41], [-13.8, 22.81], [-12.69, 19.08], [-20.6, 16.83], [-4.73, -29.52], [20.65, -29.01], [20.74, 29.38], [9.92, 26.18]], { colour: '#6f5647', trim: '#765c4c', blocks: [1.3, .45, .012, .5], arch: true, frame: '#2a211c', glass: '#2c2a28', lit: .9, bay: 4.3, G: 5.6, T: 10.2, door: [3, '#3a2a20'] }); }

/** Saks Fifth Avenue (1924): its two lowest floors, show windows between piers of pale stone on Fifth Avenue and both side streets. The outline is measured; the bays and heights are by eye. */
export function saks(m) { lower(m, [[-29.16, -30.82], [29.2, -30.87], [29.18, -22.86], [31.53, -22.86], [31.6, 26.97], [31.55, 30.84], [-29.16, 30.89], [-31.62, 28.03], [-31.63, -28.25]], { colour: '#d0c9b8', bay: 5.6, G: 5.8, T: 10.6, plain: [1, 2, 3, 4], frame: '#3a3024', lit: 1.8, door: [7, '#8a6c35'] }); }

/** Tiffany & Co. at Fifth Avenue and 57th Street (1940): its two lowest floors, polished stone with small show windows and the door on the avenue. The outline is measured; the bays and heights are by eye, and the clock over the door is left out. */
export function tiffany(m) { lower(m, [[-18.78, 12.87], [-18.66, -13.03], [18.75, -12.82], [18.61, 10.76], [18.57, 13.09]], { colour: '#bfb3a6', skin: 6, blocks: [2.2, 1.1, .006, .2], vary: .5, bay: 6.2, G: 6.2, T: 10.4, plain: [1, 2, 3], frame: '#5c5a55', lit: 2, door: [0, '#6a6a68'] }); }

/** Bloomingdale's between Lexington and Third Avenue: its two lowest floors all round the block, show windows between dark piers. The outline is measured; the bays and heights are by eye. */
export function bloomingdales(m) { lower(m, [[34.69, 29.45], [4.16, 29.21], [4.16, 31.15], [-64.13, 30.63], [-63.65, -29.9], [-45.1, -29.78], [-45.09, -31.43], [20.88, -30.95], [20.89, -29.74], [64.07, -29.4], [63.59, 31.36], [34.68, 31.1]], { colour: '#8f8a80', skin: 6, blocks: [1.8, .9, .008, .3], vary: .6, bay: 6, G: 5.6, T: 10, frame: '#1f1f1d', lit: 1.8, door: [3, '#8a6c35'] }); }

/** Temple Emanu-El on Fifth Avenue (1929): the front. One great round arch as high as the nave, with three doors below and the wheel window above, set back in a wall of limestone under a gable. The width and the heights are measured; the arch, the doors and the window by memory of photographs. */
export function emanuEl(m) {
  const fine = m.fine, stone = m.look('limestone', { colour: '#d3cab6', skin: 1, blocks: [1.4, .5, .012, .45], bond: .5, dirt: 1.25, vary: 1, night: .3 }), trim = m.look('mouldings', { colour: '#d8cfbc', skin: 1, grain: .7, relief: .7, dirt: 1.3, night: .3 }), carved = m.look('carving', { colour: '#cfc6b2', skin: 1, grain: .7, carve: 1.4, dirt: 1.4 }), glass = m.look('stained glass', { kind: 'window', colour: '#4a463e', panes: [5, 9], bar: .07, frame: .1, blinds: 0, glass: '#1e2644', lit: .9 }), dark = m.look('wheel glass', { colour: '#232a52', skin: 5, grain: .3, shine: .5, rough: .3, night: 1.6 }), bronze = m.look('bronze doors', { colour: '#5d4c32', skin: 5, grain: .6, shine: .3, rough: .5, gold: .4, night: .3 });
  const w = m.wall([-38.74, 4.12], [-38.74, -17.05]), L = w.L, c = L / 2, T = 33.4, h = { u0: c - 6.6, u1: c + 6.6, z0: .3, z1: 28.6, arch: 'round', glass, deep: 2 };
  w.openings(0, L, 0, T, [h], stone, glass, { side: trim }); if (fine) w.surround(h, .9, .25, trim); w.panel(c - 7.6, c + 7.6, 29.6, 30.5, carved, { d: .05, orn: 'guilloche', motif: .9 });
  // In the arch: the wall of the three doors, a band of carving, and the wheel window.
  w.block(h.u0, h.u1, .3, 9.4, -1.1, stone, { d0: -2, shade: false }); for (const u of [c - 4.2, c, c + 4.2]) { w.panel(u - 1.2, u + 1.2, .35, u === c ? 6.4 : 5.6, bronze, { d: -1.08 }); if (fine) w.block(u - 1.45, u + 1.45, (u === c ? 6.4 : 5.6), (u === c ? 6.4 : 5.6) + .3, -.95, trim, { d0: -1.1, shade: false }); }
  w.panel(h.u0, h.u1, 8.2, 9.4, carved, { d: -1.08, orn: 'rinceau', motif: 1.1 }); w.block(h.u0, h.u1, 9.4, 28.6, -1.3, stone, { d0: -2, shade: false }); w.panel(h.u0, h.u1, 10.2, 12.2, carved, { d: -1.28, orn: 'gothic_arcade', motif: 1 }); rose(m, w, c, 19.4, 5.2, -1.28, dark, trim, 12);
  m.solid(() => w.pediment(0, L, T, 4.6, .3, stone, { thick: .6 })); w.mould(0, L, T - .4, PROFILE.cornice(.4, .3), trim);
  for (const u of [0, L]) buttress(m, w, u - 1.2, u + 1.2, [[12, 1], [24, .8], [T + 3, .6]], stone, trim, 0);
  const s = m.wall([-39.74, 3], [-39.74, -15.9]); s.steps(0, s.L, .3, 2, .4, trim);
}
