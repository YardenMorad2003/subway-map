// The great bridges in more detail than the table of numbers in tools/bridges/great.py gives them (round six, job 141).
// bridge-shapes.js builds a bridge and asks `finer` here at a few places: for other colours, another tower, another anchorage, and for what is added to the frame and along the decks.
//
// Looked up in the Historic American Engineering Record's photographs and drawings of each bridge (Library of Congress, public domain: NY-18 Brooklyn, NY-127 Manhattan, NY-128 Williamsburg,
// NY-19 Queensboro, NY-129 George Washington, NY-303 Verrazzano-Narrows, NY-301 Triborough, NY-88 Hell Gate, NY-305 Bronx-Whitestone, NY-306 Throgs Neck) and in Carol Highsmith's colour
// photographs of 2018 there: which parts a bridge has and how they are shaped. Sizes of the new parts are by eye from those pictures unless a line says otherwise; nothing here is measured.
const { min, max, abs, hypot, sqrt, sin, cos, PI, ceil } = Math;
let K, STEEL, CONCRETE, STONE, LAMP, CABLE, WIRE;   // from bridge-shapes.js, which cannot be imported here: it imports this file

/** What differs from the table: paint after colour photographs, and the colours of the main cables and of the ropes they carry. */
const FIX = {
  Brooklyn: { paint: '#7d6e63', rope: ['#b3a898', '#a89c8d'], stone: ['#79716a', '#8e867c', '#655f58'] },   // granite and limestone, grey-brown; the cables are lighter than the tan steel
  Manhattan: { paint: '#42525f', rope: ['#aeb3b2', '#a9aead'] },   // blue steel, pale cables and hangers
  Williamsburg: { paint: '#727a7f', rope: ['#9aa0a2', '#93999a'] },   // from here on by the rule for paint in the sun and from memory, no colour photograph was at hand: a little darker than the table
  'George Washington': { paint: '#8b9092', rope: ['#a2a8a9', '#9ba1a2'], ropes: 2 },
  Verrazzano: { paint: '#828d92', rope: ['#9ca5a8', '#98a0a2'], ropes: 2 },   // light grey with a little green and blue (Highsmith, under clouds)
  'Robert F. Kennedy': { paint: '#79838a', ropes: 1 }, Whitestone: { paint: '#87979c', ropes: 1 }, 'Throgs Neck': { paint: '#8497a1', ropes: 1 },
  'Hell Gate': { paint: '#7c3c3a' },   // a deep red that has faded, not orange
};

/** A ball of r metres round the place c. */
function ball(g, c, r, n = 10, m = 6) {
  const rows = []; for (let j = 0; j <= m; j++) { const v = j / m * PI, y = cos(v), R = sin(v), row = []; for (let i = 0; i <= n; i++) { const a = i / n * 2 * PI, d = [R * cos(a), y, R * sin(a)]; row.push(g.corner([c[0] + d[0] * r, c[1] + d[1] * r, c[2] + d[2] * r], d, [a * r, v * r, 0])); } rows.push(row); }
  for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) g.i.push(rows[j][i], rows[j + 1][i], rows[j][i + 1], rows[j][i + 1], rows[j + 1][i], rows[j + 1][i + 1]);
}
/** A block standing on any outline of [s, o] corners that bulges nowhere inward, k times as wide at its top. */
function prism(g, ring, h0, h1, k = 1, lid = true) {
  const n = ring.length, c = ring.reduce((v, p) => [v[0] + p[0] / n, v[1] + p[1] / n], [0, 0]), top = ring.map(p => [c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k]); let run = 0;
  for (let i = 0; i < n; i++) {
    const a = ring[i], b = ring[(i + 1) % n], l = hypot(b[0] - a[0], b[1] - a[1]); if (l < .01) continue; let ns = (b[1] - a[1]) / l, no = -(b[0] - a[0]) / l; if (ns * ((a[0] + b[0]) / 2 - c[0]) + no * ((a[1] + b[1]) / 2 - c[1]) < 0) { ns = -ns; no = -no; }
    g.face([g.spot(a[0], a[1], h0), g.spot(b[0], b[1], h0), g.spot(...top[(i + 1) % n], h1), g.spot(...top[i], h1)], [g.S[0] * ns + g.O[0] * no, 0, g.S[2] * ns + g.O[2] * no], [[run, h0], [run + l, h0], [run + l, h1], [run, h1]], h1 - h0); run += l;
  }
  if (lid) g.face(top.map(p => g.spot(p[0], p[1], h1)), [0, 1, 0], top.map(p => [p[0], p[1]]), 9);
}
/** An outline with round ends: ds long, do_ wide. */
const oval = (s, o, ds, do_, n = 7) => { const r = ds / 2, out = []; for (const q of [1, -1]) for (let k = 0; k <= n; k++) { const a = k / n * PI; out.push([s + q * r * cos(a), o + q * (do_ / 2 - r + r * sin(a))]); } return out; };
/** A pier with pointed ends up and down the river, as stone piers have. */
const pointed = (s, o, ds, do_, nose) => [[s - ds / 2, o - do_ / 2], [s, o - do_ / 2 - nose], [s + ds / 2, o - do_ / 2], [s + ds / 2, o + do_ / 2], [s, o + do_ / 2 + nose], [s - ds / 2, o + do_ / 2]];

/** An anchorage as the later bridges have it: a wedge of concrete whose face toward the water leans back, square to the cables that enter it, with the road on top. x counts from that face. */
function wedge(g, s, q, h, L, w, front, ramp, color, ahead = 14) {
  const at = x => s - q * ahead + q * x; g.color(color, CONCRETE); g.wall([[at(0), -.5], [at(0), h * front], [at(L * ramp), h], [at(L), h], [at(L), -.5]], [], 0, w, false);
  g.color(color, CONCRETE, .93); g.wall([[at(-1.2), -.5], [at(-1.2), 2.2], [at(L + 1.2), 2.2], [at(L + 1.2), -.5]], [], 0, w + 2.4, false);   // its foot
  g.color(color, CONCRETE, 1.06); g.wall([[at(L * ramp - 1), h - 1.3], [at(L * ramp), h + .1], [at(L + .5), h + .1], [at(L + .5), h - 1.3]], [], 0, w + 1.2, false);   // and the slab under the road
}

const TOWER = {
  /** Brooklyn: the tower as TOWERS.stone builds it, in the grey-brown of its granite; the colour photographs show no blue-grey in it. */
  Brooklyn(g, s, H, deck) {
    const [stone, light, dark] = g.b.stone, foot = 5.5; g.color(dark, STONE); g.block(s, 0, -1, foot, 20.5, 45.5, 19, 44); g.color(stone, STONE); g.block(s, 0, foot, deck - 1.2, 17.6, 43, 16, 41.4, false); g.color(light, STONE); g.block(s, 0, deck - 1.6, deck - .4, 17.4, 43.4, 17.4, 43.4);
    g.color(stone, STONE); const y0 = deck - .5, arches = [-8.05, 8.05].map(o => g.arch(o, 5.15, y0 + .02, deck + 19.5, deck + 35.2, true, 16)), h1 = H - 7.5; g.wall([[-20.3, y0], [20.3, y0], [20, h1], [-20, h1]], arches, s, 13.6);
    for (const q of [-1, 1]) for (const [o, w] of [[-17.6, 5.4], [0, 4.6], [17.6, 5.4]]) { g.block(s + q * 7.3, o, y0, h1 - 1.2, 1.7, w, 1.2, w * .94, true); g.color(light, STONE); g.block(s + q * 7.3, o, h1 - 1.2, h1 - .2, 2.2, w + .5); g.block(s + q * 7.4, o, deck + 19, deck + 19.8, 2.0, w + .4); g.color(stone, STONE); }   // buttresses, with the ledge where the arches spring
    for (const q of [-1, 1]) { g.block(s, q * 21.2, foot, deck - 1.6, 8.6, 1.6, 7.6, 1.5); g.block(s, q * 20.6, deck - .4, h1 - 1.2, 6.8, 1.9, 5.6, 1.7); g.color(light, STONE); g.block(s, q * 20.6, h1 - 1.2, h1, 7.6, 2.5); g.block(s, q * 20.4, deck + 19, deck + 19.8, 14.6, 1.2); g.color(stone, STONE); }
    for (const [a, h, d, w] of [[h1, 1.3, 15.6, 41.8], [h1 + 1.3, 3.4, 14.2, 40.4], [h1 + 4.7, .9, 15.4, 41.6], [h1 + 5.6, 1.0, 16.6, 42.8], [h1 + 6.6, .9, 15.2, 41.4]]) { g.color(h < 1.4 ? light : stone, STONE); g.block(s, 0, a, a + h, d, w); }
    g.color(dark, STONE); for (const o of g.b.cables) g.block(s, o, h1 + 1.3, h1 + 4.6, 14.6, 1.5, 14.6, 1.5, false);   // the slots through which the cables pass over their saddles
    g.color('#8d9298', STEEL); g.beam([s, 0, H], [s, 0, H + 11], .16, .16, g.S);
    const wave = [0, .5, -.25, .3], cloth = (from, to, a, c) => { for (let k = from; k < to; k++) { const p = (i, h) => g.spot(s + .1 + i * 2, wave[i], H + h - i * .12); for (const q of [-1, 1]) g.face([p(k, a), p(k + 1, a), p(k + 1, c), p(k, c)], g.O.map(v => v * q), [[0, 0], [2, 0], [2, c - a], [0, c - a]]); } };   // the flag
    for (let k = 0; k < 7; k++) { g.color(k % 2 ? '#d9d8d4' : '#a02a35', STEEL, 1.1); cloth(k < 4 ? 1 : 0, 3, 10.9 - k * .5 - .5, 10.9 - k * .5); } g.color('#2b3558', STEEL); cloth(0, 1, 8.9, 10.9);
  },
  /** Manhattan: four globes stand on the tower's top, not spires. */
  Manhattan(g, s, H, deck, fine) { K.TOWERS.steel(g, s, H, deck, fine); const top = H - 5; g.color(g.b.paint, STEEL, 1.1); for (const o of [-14.6, -6.1, 6.1, 14.6]) { ball(g, g.spot(s, o, top + 5.9), 1.15, fine ? 12 : 8, fine ? 7 : 5); } },
  /** Throgs Neck: the legs are joined by a straight beam at the top and one below the road, and stand on a long pier with round ends and a fender round it. */
  'Throgs Neck'(g, s, H, deck) {
    const o = max(...g.b.cables), top = H - 1.5, T = g.b.truss || 3; g.color('#55524c', CONCRETE); prism(g, oval(s, 0, 21, o * 2 + 27), -1, 1.1); g.color('#a29e95', CONCRETE); prism(g, oval(s, 0, 17, o * 2 + 22), 1.1, 4.2); g.block(s, 0, 4.2, 7, 11, o * 2 + 9, 9.5, o * 2 + 8);
    K.portal(g, s, 7, top, [o + .7, o, 4.4, 6.6, 4.8], [[top - 8.2, top - .3, 0], [deck - T - 8, deck - T - 2.6, 0]], STEEL, { cap: 1.3 }); const inner = o - 4.4 * .42;
    g.color(g.b.paint, STEEL); for (const q of [-1, 1]) { g.wall([[q * inner, top - 8.2], [q * (inner - 4.2), top - 8.2], [q * inner, top - 13.4]], [], s, 4.2); g.wall([[q * inner, deck - T - 2.6], [q * (inner - 3), deck - T - 2.6], [q * inner, deck - T + .4]], [], s, 4); }   // haunches
  },
};

export const finer = {
  /** bridge-shapes.js hands over what it has: MADE, TOWERS, portal, crossed, steps, cable. */
  set kit(k) { K = k; ({ STEEL, CONCRETE, STONE, LAMP, CABLE, WIRE } = k.MADE); },
  fix(b) { const f = FIX[b.name]; return f && !b.fixed ? { ...b, ...f, fixed: true } : b; },
  /** The tower of this bridge, if it has one of its own here. */
  tower: b => TOWER[b.name],
  /** An anchorage of its own at the end s of the bridge (q: -1 at its start, 1 at its end), below a deck whose steel reaches down to h. True if it is drawn. */
  anchor(g, s, q, h) {
    const { b } = g, w = b.half * 2 + 5;
    if (b.name === 'Verrazzano') { wedge(g, s, q, h, 70, w + 3, .34, .5, '#b2ada2'); return true; }   // 70 by 39 m are its published sizes
    if (b.name === 'Throgs Neck') { wedge(g, s, q, h, 52, w, .5, .34, '#aeaaa0'); return true; }
    if (b.name === 'Whitestone') { wedge(g, s, q, h, 56, w + 1, .12, .66, '#b9b5ab'); return true; }
    if (b.name === 'Robert F. Kennedy') {   // stepped back twice, with upright ribs
      const L = 46, m = s + q * (L / 2 - 14), c = '#a9a59b'; g.color(c, CONCRETE); g.block(m, 0, -.3, h * .56, L, w + 3); g.block(m + q * 2, 0, h * .56, h * .86, L - 6, w); g.block(m + q * 3.5, 0, h * .86, h, L - 10, w - 2.4);
      g.color(c, CONCRETE, .9); for (const e of [-1, 1]) for (let k = -2; k <= 2; k++) g.block(m + k * 7.6, e * (w / 2 + 1.5), -.3, h * .56 + 1.2, 1.6, .9); return true;
    }
    return false;
  },
  /** Added to the frame of a bridge: seen from afar too, unless `fine` is asked. */
  more(g, fine) {
    const { b } = g;
    if (b.tower === 'hell') for (const [s, q] of [[b.feet[0] - 14, -1], [b.feet[1] + 14, 1]]) { const end = q < 0 ? b.s[0] : b.s[1], face = s + q * 9.6, h = g.high(end); if (abs(end - face) > .5) { g.color('#948f87', STONE); g.block((end + face) / 2 + q * .4, 0, h - 2.6, h - .06, abs(end - face) + .8, b.half * 2 - 1.6); } }   // a sill of stone round the stub of red deck that reached out of each tower toward the viaduct
    if (b.kind !== 'hung' || !fine) return; const at = K.cable(b, g), [e0, e1] = b.ends, t = b.towers.map(v => v[0]), up = b.trussup ?? { stone: .62, steel: .95, triborough: .35 }[b.tower] ?? 0, hung = s => g.high(s) + (b.truss ? b.truss * up : 0) - .2;
    if (b.ropes) {   // hangers are groups of ropes, each group held by a band round the cable
      g.color(b.rope?.[1] || '#8d9291', WIRE); for (const o of b.cables) for (let s = ceil(e0 / b.every) * b.every; s < e1; s += b.every) {
        if (b.straight && (s < t[0] || s > t[1]) || t.some(v => abs(v - s) < 5)) continue; const h = at(s), d = hung(s); if (h === null || h < d + .6) continue;
        g.beam([s + .34, o, d], [s + .34, o, h], .07, .07, g.O); if (b.ropes > 1) for (const e of [0, .34]) g.beam([s + e, o + (o > 0 ? -.3 : .3), d], [s + e, o + (o > 0 ? -.3 : .3), h], .07, .07, g.O);
      }
      g.color(b.rope?.[0] || b.paint, CABLE, .9); for (const o of b.cables) for (let s = ceil(e0 / b.every) * b.every; s < e1; s += b.every) { if (t.some(v => abs(v - s) < 5)) continue; const h = at(s - .2), k = at(s + .55); if (h === null || k === null || h < hung(s) + .6) continue; g.rope([g.spot(s - .2, o, h), g.spot(s + .55, o, k)], b.thick / 2 + .05, 6); }
    }
    g.color('#8f9596', STEEL); const step = b.every > 9 ? b.every * 2 : 24, r = b.thick / 2;   // two hand ropes above each cable, on posts, for the men who walk up it
    for (const o of b.cables) for (const [a, c] of [[e0, t[0]], [t[0], t[1]], [t[1], e1]]) { const list = K.steps(a + 4, c - 4, step); for (let i = 0; i < list.length; i++) for (const e of [-1, 1]) { const p = [list[i], o + e * (r + .22), at(list[i]) + 1.0]; g.beam([list[i], o + e * r * .7, at(list[i]) + r * .6], p, .04, .04, g.S); if (i) g.beam([list[i - 1], o + e * (r + .22), at(list[i - 1]) + 1.0], p, .03, .03, g.O); } }
  },
  /** Added along the decks between s0 and s1. */
  along(g, s0, s1, fine) {
    const { b } = g; if (!fine) return;
    if (b.name === 'Brooklyn') for (let s = ceil(s0 / 27) * 27; s < s1; s += 27) {   // the lamps of the promenade: a post with a lantern under a flat hood
      if (abs(s) > 505 || b.towers.some(v => abs(v[0] - s) < 13)) continue; for (const q of [-1, 1]) { const o = q * 2.25, h = g.high(s) + 4.2; g.color('#5f5a52', STEEL); g.beam([s, o, h], [s, o, h + 3.1], .11, .11, g.S, false); g.block(s, o, h, h + .5, .24, .24, .14, .14, false); g.block(s, o, h + 3.75, h + 3.95, .78, .78, .2, .2); g.beam([s, o - .2, h + 3.1], [s, o - .2, h + 3.75], .03, .03, g.S); g.beam([s, o + .2, h + 3.1], [s, o + .2, h + 3.75], .03, .03, g.S);
        g.color('#f2e6c8', LAMP); ball(g, g.spot(s, o, h + 3.42), .2, 6, 4); g.lights.push(...g.spot(s, o, h + 3.4), 1); }
    }
  },
};
