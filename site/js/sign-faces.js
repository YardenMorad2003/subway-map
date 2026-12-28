// Draws the faces of street signs: names, stop signs, arrows, parking rules, bus stops. corner-signs.js puts them on their poles.
//
// The letters are our own, drawn as strokes in the manner of American road signs, so every device shows the same ones. Layouts follow the city's published ones, in inches.

// A letter is its width and a path of strokes, 7 units high, small ones 5; the line stands at 0 and strokes are 1.2 thick.
const LETTERS = {}, O = 'M.6-4.4A1.95 1.95 0 0 1 4.5-4.4V-2.55A1.95 1.95 0 0 1 .6-2.55Z', b = 'M.6-3.1A1.55 1.5 0 0 1 3.7-3V-2A1.55 1.5 0 0 1 .6-1.9', d = 'M3.7-3.1A1.55 1.5 0 0 0 .6-3V-2A1.55 1.5 0 0 0 3.7-1.9', P = 'M.6 0V-6.4H2.8A1.55 1.55 0 0 1 2.8-3.3H.6', n = 'M.6 0V-5.1M.6-3.1A1.5 1.5 0 0 1 3.6-3V0';
for (const [c, wide, path] of [
  ['A', 6.2, 'M.6 0L2.8-6.6H3.4L5.6 0M1.5-2.1H4.7'], ['B', 5, 'M.6-.6V-6.4H2.7A1.4 1.4 0 0 1 2.7-3.6H.6M2.7-3.6H2.9A1.5 1.5 0 0 1 2.9-.6H0'], ['C', 5, 'M4.5-4.7A1.95 1.95 0 0 0 .6-4.4V-2.5A1.95 1.95 0 0 0 4.5-2.3'], ['D', 5.1, 'M.6-.6V-6.4H2.4A2.1 2.1 0 0 1 4.5-4.3V-2.7A2.1 2.1 0 0 1 2.4-.6H0'],
  ['E', 4.3, 'M4.2-6.4H.6V-.6H4.3M.6-3.5H3.7'], ['F', 4.1, 'M4.1-6.4H.6V0M.6-3.4H3.5'], ['G', 5.1, 'M4.5-4.7A1.95 1.95 0 0 0 .6-4.4V-2.5A1.95 1.95 0 0 0 4.5-2.5V-3.1H2.6'], ['H', 5.1, 'M.6 0V-7M4.5 0V-7M.6-3.5H4.5'], ['I', 1.2, 'M.6 0V-7'], ['J', 4, 'M3.4-7V-2.1A1.4 1.5 0 0 1 .6-2.1'],
  ['K', 5, 'M.6 0V-7M4.6-7L.8-2.5M2-3.9L4.7 0'], ['L', 4.1, 'M.6-7V-.6H4.1'], ['M', 6, 'M.6 0V-7M.8-6.6L3-1.6L5.2-6.6M5.4 0V-7'], ['N', 5.1, 'M.6 0V-7M.7-6.6L4.4-.4M4.5 0V-7'], ['O', 5.1, O], ['P', 4.8, P], ['Q', 5.1, O + 'M2.6-2L4.8 .2'], ['R', 5, P + 'M2.7-3.3L4.5 0'],
  ['S', 4.8, 'M4.2-4.9A1.75 1.6 0 0 0 2.4-6.4A1.6 1.4 0 0 0 1.9-3.8L3-3.3A1.6 1.4 0 0 1 2.4-.6A1.9 1.7 0 0 1 .5-2.1'], ['T', 4.6, 'M0-6.4H4.6M2.3 0V-6.4'], ['U', 5.1, 'M.6-7V-2.5A1.95 1.95 0 0 0 4.5-2.5V-7'], ['V', 5.6, 'M.6-7L2.6-.4H3L5-7'], ['W', 7.2, 'M.6-7L2-.5L3.6-6.4L5.2-.5L6.6-7'], ['X', 5.2, 'M.6-7L4.6 0M4.6-7L.6 0'], ['Y', 5.4, 'M.6-7L2.7-3.3L4.8-7M2.7 0V-3.5'], ['Z', 4.5, 'M.3-6.4H3.7L.8-.6H4.3'],
  ['a', 4.2, 'M.8-3.8A1.45 1.2 0 0 1 3.6-3.3V0M3.6-2.9H2.1A1.15 1.15 0 0 0 2.1-.6A1.6 1.4 0 0 0 3.6-1.7'], ['b', 4.3, 'M.6 0V-7' + b], ['c', 3.9, 'M3.6-3.3A1.5 1.55 0 0 0 .6-3V-2.1A1.5 1.55 0 0 0 3.6-1.8'], ['d', 4.3, 'M3.7 0V-7' + d], ['e', 4.3, 'M.6-2.5H3.7V-3A1.55 1.5 0 0 0 .6-3V-2.1A1.5 1.5 0 0 0 3.5-1.4'], ['f', 2.8, 'M2.9-6.4H2.3A1 1 0 0 0 1.3-5.4V0M0-4.5H2.7'],
  ['g', 4.3, 'M3.7-5.1V.3A1.55 1.5 0 0 1 .8 .8' + d], ['h', 4.2, 'M.6-7V-5' + n], ['i', 1.2, 'M.6 0V-5.1M.6-7V-5.9'], ['j', 1.8, 'M1.2-5.1V.4A1 1 0 0 1 0 1.3M1.2-7V-5.9'], ['k', 4, 'M.6 0V-7M3.7-5.1L.8-1.9M1.7-2.9L3.7 0'], ['l', 1.2, 'M.6 0V-7'], ['m', 6.4, 'M.6 0V-5.1M.6-3.2A1.3 1.4 0 0 1 3.2-3.2V0M3.2-3.2A1.3 1.4 0 0 1 5.8-3.2V0'], ['n', 4.2, n], ['o', 4.3, 'M.6-3A1.55 1.55 0 0 1 3.7-3V-2.1A1.55 1.55 0 0 1 .6-2.1Z'],
  ['p', 4.3, 'M.6 1.8V-5.1' + b], ['q', 4.3, 'M3.7 1.8V-5.1' + d], ['r', 2.8, 'M.6 0V-5.1M.6-2.9A1.7 1.6 0 0 1 2.8-4.4'], ['s', 3.6, 'M3.2-3.5A1.4 1.1 0 0 0 1.9-4.5A1.2 1 0 0 0 1.5-2.8L2.3-2.4A1.2 1 0 0 1 1.9-.6A1.5 1.2 0 0 1 .4-1.6'], ['t', 2.8, 'M1.3-6.6V-1.5A.9 .9 0 0 0 2.2-.6H2.8M0-4.5H2.7'], ['u', 4.2, 'M.6-5.1V-2.1A1.5 1.5 0 0 0 3.6-2M3.6 0V-5.1'], ['v', 4.2, 'M.5-5.1L2-.4H2.2L3.7-5.1'],
  ['w', 6, 'M.5-5.1L1.7-.5L3-4.6L4.3-.5L5.5-5.1'], ['x', 4, 'M.5-5.1L3.5 0M3.5-5.1L.5 0'], ['y', 4.2, 'M.5-5.1L2.2-.6M3.7-5.1L1.6 1.7'], ['z', 3.6, 'M.3-4.5H2.9L.7-.6H3.4'],
  ['0', 4.7, 'M.6-4.6A1.75 1.8 0 0 1 4.1-4.6V-2.4A1.75 1.8 0 0 1 .6-2.4Z'], ['1', 2.7, 'M1.9 0V-6.5L.3-5.3'], ['2', 4.5, 'M.6-4.7A1.75 1.7 0 1 1 3.7-3.8L.9-.7M.5-.6H4.2'], ['3', 4.6, 'M.7-5.2A1.65 1.4 0 1 1 2.3-3.6H1.7M2.3-3.6A1.75 1.5 0 1 1 .5-1.8'], ['4', 4.9, 'M3.5 0V-6.4H3.2L.7-2.1H4.8'], ['5', 4.6, 'M4-6.4H1.2L.9-3.5A1.85 1.8 0 1 1 .5-1.7'], ['6', 4.7, 'M.6-2.4A1.75 1.8 0 1 0 4.1-2.4A1.75 1.8 0 1 0 .6-2.4M.8-3.1L3-7'], ['7', 4.3, 'M.3-6.4H3.8L1.5 0'],
  ['8', 4.7, 'M.85-5A1.5 1.4 0 1 0 3.85-5A1.5 1.4 0 1 0 .85-5M.6-2.15A1.75 1.55 0 1 0 4.1-2.15A1.75 1.55 0 1 0 .6-2.15'], ['9', 4.7, 'M.6-4.6A1.75 1.8 0 1 0 4.1-4.6A1.75 1.8 0 1 0 .6-4.6M3.9-3.9L1.7 0'],
  ['-', 2.6, 'M.3-3H2.4'], ['.', 1.2, 'M.6 0V-1.2'], ["'", 1.2, 'M.6-7V-4.9'], [':', 1.2, 'M.6-.6V-1.8M.6-3.6V-4.8'], [',', 1.2, 'M.7-1.2L.3 .8'], ['/', 3.2, 'M.3 .4L2.9-7.3'], ['&', 5.2, 'M5 0L1.5-4.4A1.25 1.2 0 1 1 3.5-4.5L1.2-2.8A1.3 1.25 0 0 0 2.2-.6Q3.9-.6 4.6-3'], ['+', 4.2, 'M.4-3H3.8M2.1-1.3V-4.7'], [' ', 2.6, ''],
]) LETTERS[c] = { wide, path };
const GAP = .95, letter = c => LETTERS[c] || LETTERS[c.normalize('NFD')[0]] || LETTERS[' '];
/** How wide a text is when its capitals are 1 high. */
export const long = t => { let w = -GAP; for (const c of t) w += letter(c).wide + GAP; return Math.max(0, w) / 7; };

const GREEN = '#00643c', BROWN = '#5a3420', RED = '#b5121b', TEAL = '#1d4d56', YELLOW = '#f2b600', LIME = '#c6e021', BLUE = '#0a4ea2', WHITE = '#f3f4f1', BLACK = '#141414';


/** A street's name in up to three parts: 23 of W 23 St is large, the rest smaller. Each with its size and where it starts, in inches. */
function parts(t, high) {
  const w = t.split(' '), small = high * .74, lead = w.length > 2 && /^[NSEW]$/.test(w[0]), tail = w.length > 1 && /^(St|Av|Rd|Blvd|Pl|Pkwy|Dr|Expwy|Tpke|Hwy|La|Ct|Terr|Sq)$/.test(w.at(-1)), out = [], gap = high * .42; let x = 0;
  for (const [s, size] of [[lead ? w[0] : '', small], [w.slice(lead ? 1 : 0, tail ? -1 : undefined).join(' '), high], [tail ? w.at(-1) : '', small]]) if (s) { out.push([s, size, x]); x += long(s) * size + gap; }
  return { out, wide: x - gap };
}
/** Width and height of a face in inches. */
const SQUARE = (w, h = w) => [w, h], SIZES = { stop: SQUARE(30), allway: [18, 6], oneway: [36, 12], onewayR: [18, 24], onewayL: [18, 24], enter: SQUARE(30), yield: [36, 31], stopahead: SQUARE(42), signalahead: SQUARE(42), '15mph': SQUARE(18), '20mph': SQUARE(18), speed25: [30, 48], speed30: [30, 36], speed35: [30, 36], speed20: [24, 36], slow15: [24, 54], slow20: [24, 54], endslow: [24, 30], school: SQUARE(30), schoolbar: [30, 12], schoolhere: [30, 12], dead: SQUARE(42),
  noleft: SQUARE(24), noright: SQUARE(24), nou: SQUARE(24), noleftu: SQUARE(24), allright: SQUARE(24), allleft: SQUARE(24), keepright: [24, 30], twoway: SQUARE(42), walkers: SQUARE(42), play: SQUARE(42), notruck: [30, 42], truckroute: [36, 24], camera: [36, 24], curveR: SQUARE(42), curveL: SQUARE(42), chevronR: [18, 24], chevronL: [18, 24], arrows: [36, 18], arrowR: [36, 18], arrowL: [36, 18], stripesR: [12, 36], stripesL: [12, 36], red: SQUARE(18), fulllane: SQUARE(30), bikeroute: [24, 18], buslane: [36, 24], nowalk: SQUARE(24) };
const sizes = new Map();
export function size(face) {
  let s = sizes.get(face); if (s) return s; const m = face[0], t = face.slice(1), lines = t.split('|').length;
  if (m === 'g' || m === 'h') { const w = parts(t, 5.4).wide + 3.6; s = [Math.min(48, Math.max(24, Math.ceil(w / 6) * 6)), 9]; } else if (m === 'o') s = [Math.min(96, Math.max(60, Math.ceil((parts(t, 9.6).wide + 6) / 12) * 12)), 16];
  else if (m === '=') s = SIZES[t] || SQUARE(24); else if (m === 'w') s = SQUARE(42); else if (m === 't') s = [24, 30]; else if (m === 'u') s = [17, 19 + 5.6 * Math.min(6, t.split(',').length)];
  else s = m === 'M' || m === 'C' || lines > 3 || m === 'A' || m === 'L' ? [18, 18] : [18, 12]; sizes.set(face, s); return s;
}

/** Draws a face with its upper left corner at (0, 0), an inch being 1. `arrow`: 1 left, 2 right, 3 both. */
export function draw(g, face, arrow) {
  const [W, H] = size(face), m = face[0], t = face.slice(1); g.lineJoin = 'round'; g.lineCap = 'butt'; g.lineWidth = 1;
  const write = (s, x, y, high, bold = 1.2) => { g.save(); g.translate(x, y); g.scale(high / 7, high / 7); g.lineWidth = bold; g.lineJoin = 'bevel'; for (const c of s) { const l = letter(c); if (l.path) g.stroke(l.shape ||= new Path2D(l.path)); g.translate(l.wide + GAP, 0); } g.restore(); };
  /** Text around x, as large as `high` allows and not wider than `most`. */
  const middle = (s, x, y, high, most, bold) => { const k = Math.min(1, most / (long(s) * high)); g.save(); g.translate(x - long(s) * high * k / 2, y); g.scale(k, 1); write(s, 0, 0, high, bold); g.restore(); };
  const left = (s, x, y, high, most, bold) => { const k = Math.min(1, most / (long(s) * high)); g.save(); g.translate(x, y); g.scale(k, 1); write(s, 0, 0, high, bold); g.restore(); };
  const ink = c => { g.strokeStyle = g.fillStyle = c; }, plate = (c, r = 1.5, x = 0, y = 0, w = W, h = H) => { ink(c); g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); }, edge = (c, wide = .5, off = .5, r = 1.1) => { ink(c); g.lineWidth = wide; g.beginPath(); g.roundRect(off, off, W - off * 2, H - off * 2, r); g.stroke(); };
  const shape = (...p) => { g.beginPath(); p.forEach((v, i) => i % 2 || g[i ? 'lineTo' : 'moveTo'](v, p[i + 1])); g.closePath(); g.fill(); }, line = (wide, ...p) => { g.lineWidth = wide; g.beginPath(); p.forEach((v, i) => i % 2 || g[i ? 'lineTo' : 'moveTo'](v, p[i + 1])); g.stroke(); }, disc = (x, y, r) => { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); };
  const diamond = (c = YELLOW) => { const h = W / 2, e = .7; for (const [k, q] of [[c, 0], [BLACK, e], [c, e + .8]]) { ink(k); g.lineWidth = 2; g.beginPath(); g.moveTo(h, q + 1); g.lineTo(W - q - 1, h); g.lineTo(h, W - q - 1); g.lineTo(q + 1, h); g.closePath(); g.fill(); if (!q) g.stroke(); } ink(BLACK); };
  /** A straight arrow from (x, y) along `way`. */
  const arrowTo = (x, y, way, reach, wide, head) => { g.save(); g.translate(x, y); g.rotate(way); g.fillRect(0, -wide / 2, reach - head * .8, wide); shape(reach, 0, reach - head, -head * .72, reach - head * .72, 0, reach - head, head * .72); g.restore(); }, up = -Math.PI / 2;
  const rule = (y, tone) => { ink(tone); const x0 = 2.2, x1 = W - 2.2, h = 1.35; if (!arrow) return; g.fillRect(x0 + (arrow & 1 ? 1.4 : 0), y - .28, x1 - x0 - (arrow & 1 ? 1.4 : 0) - (arrow & 2 ? 1.4 : 0), .56); if (arrow & 1) shape(x0, y, x0 + 2.7, y - h, x0 + 2, y, x0 + 2.7, y + h); if (arrow & 2) shape(x1, y, x1 - 2.7, y - h, x1 - 2, y, x1 - 2.7, y + h); };
  const person = (x, y, h, stride = 1) => { const u = h / 10; disc(x, y + u, u * 1.05); g.lineWidth = u * 1.9; g.lineCap = 'round'; g.beginPath(); g.moveTo(x, y + u * 3.1); g.lineTo(x, y + u * 5.6); g.stroke(); g.lineWidth = u * 1.15; g.beginPath(); g.moveTo(x, y + u * 5.6); g.lineTo(x - u * 1.5 * stride, y + u * 9.6); g.moveTo(x, y + u * 5.6); g.lineTo(x + u * 1.1 * stride, y + u * 7.6); g.lineTo(x + u * 1.7 * stride, y + u * 9.7); g.stroke(); g.lineWidth = u * .8; g.beginPath(); g.moveTo(x, y + u * 3); g.lineTo(x - u * 1.9 * stride, y + u * 5.3); g.moveTo(x, y + u * 3); g.lineTo(x + u * 1.9 * stride, y + u * 5); g.stroke(); g.lineCap = 'butt'; };
  const truck = (x, y, w) => { const u = w / 10; g.fillRect(x, y, u * 6.4, u * 4.2); shape(x + u * 6.7, y + u * 1.2, x + u * 8.8, y + u * 1.2, x + u * 10, y + u * 2.8, x + u * 10, y + u * 4.2, x + u * 6.7, y + u * 4.2); disc(x + u * 2, y + u * 4.5, u); disc(x + u * 8.1, y + u * 4.5, u); };
  const bike = (x, y, w) => { const u = w / 10; g.lineWidth = u * .7; for (const c of [2, 8]) { g.beginPath(); g.arc(x + u * c, y + u * 4.2, u * 1.8, 0, 7); g.stroke(); } line(u * .7, x + u * 2, y + u * 4.2, x + u * 3.8, y + u * 1.4, x + u * 7, y + u * 1.4, x + u * 5, y + u * 4.2, x + u * 2, y + u * 4.2); line(u * .7, x + u * 5, y + u * 4.2, x + u * 3.5, y + u * .5); line(u * .7, x + u * 8, y + u * 4.2, x + u * 6.7, y, x + u * 7.9, y - u * .2); };
  const barred = () => { ink(RED); g.lineWidth = 2; g.beginPath(); g.arc(W / 2, W / 2, W / 2 - 2.6, 0, 7); g.stroke(); const q = (W / 2 - 2.6) * .707; line(2, W / 2 - q, W / 2 - q, W / 2 + q, W / 2 + q); };
  const turned = (x, y, s, dir) => { line(s * .26, x - dir * s * .35, y + s, x - dir * s * .35, y + s * .1, x + dir * s * .25, y + s * .1); shape(x + dir * s * .8, y + s * .1, x + dir * s * .15, y - s * .38, x + dir * s * .15, y + s * .58); };

  if (m === 'g' || m === 'h' || m === 'o') {
    const high = m === 'o' ? 9.6 : 5.4, low = m === 'o' ? 12.6 : 7.05; plate(m === 'h' ? BROWN : GREEN, .5); edge(WHITE, m === 'o' ? .5 : .28, m === 'o' ? .7 : .42, .8); const { out, wide } = parts(t, high), k = Math.min(1, (W - 2.4) / wide); g.save(); g.translate(W / 2 - wide * k / 2, low); g.scale(k, 1); ink(WHITE); for (const [s, tall, x] of out) write(s, x, 0, tall, 1.15); g.restore(); return;
  }
  if ('PBSXTOLAMC'.includes(m)) {
    const l = t.split('|').filter(Boolean), solid = m === 'S' || m === 'X', tone = m === 'M' ? TEAL : RED, on = solid ? WHITE : tone; plate(solid ? RED : WHITE); edge(on, .42, .55); const most = W - 3.2, foot = H - 2.35; ink(on); rule(foot, on); ink(on); let y;
    const rows = (list, from, x = 1.7, tall = 1.75) => { const step = Math.min(2.75, (foot - 1.7 - from) / Math.max(1, list.length)); list.forEach((s, i) => left(s, x, from + step * (i + .78), Math.min(tall, step * .72), W - x - 1.4, 1.25)); };
    if (m === 'P' || solid) { left(m === 'P' ? 'NO PARKING' : m === 'S' ? 'NO STANDING' : 'NO STOPPING', 1.7, 3.9, 2.15, most, 1.35); rows(l, 4.2, 1.7, 2); return; }
    const box = m === 'M' || m === 'C' ? 6.4 : 5.6; ink(tone); g.fillRect(.55, .55, box, box); ink(WHITE);
    if (m === 'M' || m === 'C') { middle(l[0], .55 + box / 2, .55 + box * .83, box * .66, box - 1.2, 1.35); ink(tone); ['hour', 'metered', 'parking'].forEach((s, i) => left(s, box + 1.5, 2.5 + i * 1.9, 1.25, W - box - 2.6)); rows([...(m === 'C' ? ['TRUCKS ONLY'] : []), ...l.slice(1)], box + .9); }
    else {
      const c = .55 + box / 2; if (m === 'B') { g.lineWidth = .55; g.beginPath(); g.arc(c, c, box * .37, 0, 7); g.stroke(); write('P', c - 1.1, c + 1.5, 3, 1.4); line(.5, c - 1.35, c - 1.35, c + 1.35, c + 1.35); line(.4, c + 1.7, c - 1.6, c - .3, c + 1.1); }
      else if (m === 'A') { g.beginPath(); for (let i = 0; i < 10; i++) { const a = up + i * Math.PI / 5, r = i % 2 ? .95 : 2.4; g.lineTo(c + r * Math.cos(a), c + r * Math.sin(a)); } g.fill(); } else if (m === 'L') truck(c - 2.1, c - 1.2, 4.2); else if (m === 'T') person(c, 1.1, box - 1.1); else middle('P', c, c + 1.6, 3.2, 4, 1.4);
      ink(tone); const list = m === 'A' ? ['Authorized', 'Vehicles', 'Only'] : m === 'B' || m === 'T' ? l : l[0].split(' ').reduce((a, w) => { if (a.length && (a.at(-1) + w).length < 11) a[a.length - 1] += ' ' + w; else a.push(w); return a; }, []), beside = list.slice(0, 3); beside.forEach((s, i) => left(s, box + 1.5, 2.9 + i * (beside.length > 2 ? 1.75 : 2.3), beside.length > 2 ? 1.25 : 1.6, W - box - 2.9)); if (m !== 'B' && m !== 'T') rows(m === 'A' ? l : l.slice(1), box + .9);
    } return;
  }
  if (m === 'u') {
    const r = 8, list = t.split(',').slice(0, 6); ink(WHITE); disc(W / 2, r + .4, r + .1); ink(BLUE); disc(W / 2, r + .4, r - .4); ink(WHITE); g.beginPath(); g.roundRect(W / 2 - 4.6, 4.2, 9.2, 6.6, 1.1); g.fill(); disc(W / 2 - 2.6, 11.2, .95); disc(W / 2 + 2.6, 11.2, .95); ink(BLUE); g.fillRect(W / 2 - 3.7, 5.4, 7.4, 2.7); middle('BUS STOP', W / 2, 15, 1.25, 7.5); ink(WHITE); middle('BUS STOP', W / 2, 14.4, 1.5, 8.6, 1.3); g.fillStyle = '#8f9497'; g.fillRect(W / 2 - .9, 16.6, 1.8, H);
    list.forEach((s, i) => { const y = 18.6 + i * 5.6, sbs = /SBS|\+/.test(s), far = /^(BxM|BM|QM|SIM|X)/.test(s); plate(sbs ? '#2aa7c9' : far ? '#1f7a4c' : '#12468f', .3, .6, y, W - 1.2, 5.4); ink(WHITE); middle(s.replace(/-SBS|\+/, ''), W / 2, y + 4.35, 3.3, W - 3.4, 1.25); }); return;
  }
  if (m === 'w') { diamond(); const l = t.split('|'), n = l.length, step = n > 2 ? 6 : 7; l.forEach((s, i) => { const y = W / 2 + (i - (n - 1) / 2) * step + 2.4; middle(s, W / 2, y, n > 2 ? 4.4 : 5.4, W - 9 - Math.abs(i - (n - 1) / 2) * step * 1.9 - 4, 1.35); }); return; }
  if (m === 't') { plate(WHITE); edge(BLACK, .55, .7); const l = t.split('|'), n = l.length, step = Math.min(6.4, 25 / n); l.forEach((s, i) => middle(s, W / 2, H / 2 + (i - (n - 1) / 2) * step + 1.9, Math.min(4, step * .68), W - 3.6, 1.3)); return; }

  const c = W / 2, text = (tone, back, list, r) => { plate(back, r); edge(tone, .55, .7); ink(tone); for (const [s, y, high, bold] of list) middle(s, c, y, high, W - 3.4, bold); };
  switch (t) {
    case 'stop': { const oct = r => { g.beginPath(); for (let i = 0; i < 8; i++) { const a = (i + .5) * Math.PI / 4; g.lineTo(c + r * Math.cos(a), c + r * Math.sin(a)); } g.closePath(); g.fill(); }; ink(WHITE); oct(c / .924 - .15); ink(RED); oct(c / .924 - 1.1); ink(WHITE); middle('STOP', c, c + 5, 10, 24.6, 1.25); return; }
    case 'allway': plate(RED, .6); edge(WHITE, .35, .45, .5); ink(WHITE); return middle('ALL WAY', c, 4.45, 2.9, 14.6, 1.3);
    case 'oneway': { plate(BLACK, 1); edge(WHITE, .3, .4, .8); ink(WHITE); g.save(); if (arrow === 1) { g.translate(W, 0); g.scale(-1, 1); } shape(2, 3.1, 25.4, 3.1, 25.4, 1.4, 34.2, 6, 25.4, 10.6, 25.4, 8.9, 2, 8.9); g.restore(); ink(BLACK); return middle('ONE WAY', arrow === 1 ? c + 2.2 : c - 2.2, 7.9, 3.8, 21, 1.35); }
    case 'onewayR': case 'onewayL': { plate(WHITE, 1.2); edge(BLACK, .5, .6); ink(BLACK); middle('ONE', c, 7, 4.2, 13, 1.3); middle('WAY', c, 13, 4.2, 13, 1.3); const r = t === 'onewayR'; return arrowTo(r ? 2.6 : W - 2.6, 18.4, r ? 0 : Math.PI, 12.8, 1.5, 4.6); }
    case 'enter': plate(WHITE, 1.4); ink(RED); disc(c, c, c - 1); ink(WHITE); g.fillRect(4.6, c - 2.5, W - 9.2, 5); middle('DO NOT', c, 9.6, 3.6, 15); return middle('ENTER', c, 23.8, 3.6, 15);
    case 'yield': { ink(RED); shape(.4, .6, W - .4, .6, c, H - .3); ink(WHITE); shape(6.6, 4.4, W - 6.6, 4.4, c, H - 8); ink(RED); return middle('YIELD', c, 9.6, 3.5, 15, 1.3); }
    case 'stopahead': { diamond(); arrowTo(c, 20, up, 11.5, 1.8, 5.4); const y = 28; ink(RED); g.beginPath(); for (let i = 0; i < 8; i++) { const a = (i + .5) * Math.PI / 4; g.lineTo(c + 7 * Math.cos(a), y + 7 * Math.sin(a)); } g.fill(); return; }
    case 'signalahead': diamond(); g.beginPath(); g.roundRect(c - 4.4, 8.5, 8.8, 25, 2); g.fill(); [RED, '#f0a400', '#0b8f4d'].forEach((k, i) => { ink(k); disc(c, 13.2 + i * 7.8, 3.1); }); return;
    case '15mph': case '20mph': text(BLACK, YELLOW, [[t.slice(0, 2), 10.4, 7.6, 1.3], ['M.P.H.', 15, 2.9, 1.3]]); return;
    case 'speed25': text(BLACK, WHITE, [['CITY', 6.6, 3.6], ['SPEED', 12.4, 4.2], ['LIMIT', 18, 4.2], ['25', 32, 11.5, 1.25], ['PHOTO', 39.4, 3.3], ['ENFORCED', 44.4, 3.3]]); return;
    case 'speed20': case 'speed30': case 'speed35': text(BLACK, WHITE, [['SPEED', 7.4, 4.4], ['LIMIT', 14, 4.4], [t.slice(5), 31, 13, 1.25]]); return;
    case 'slow15': case 'slow20': plate(WHITE); plate(LIME, 1.2, 0, 0, W, 10); edge(BLACK, .5, .6); ink(BLACK); for (const [s, y, h] of [['SCHOOL', 7, 3.8], ['SPEED', 15.6, 3.8], ['LIMIT', 21, 3.8], [t.slice(4), 34, 10.6], ['PHOTO', 41.6, 2.8], ['ENFORCED', 46, 2.8], ['FINES HIGHER', 50.6, 2.4]]) middle(s, c, y, h, W - 3.4); return;
    case 'endslow': text(BLACK, WHITE, [['END', 7.2, 3.9], ['SCHOOL', 13.4, 3.7], ['SPEED', 19.6, 3.7], ['LIMIT', 25.8, 3.7]]); return;
    case 'school': for (const [k, q] of [[LIME, 0], [BLACK, .6], [LIME, 1.3]]) { ink(k); shape(c, q * 1.3, W - q, c + q * .4, W - q, W - q, q, W - q, q, c + q * .4); } ink(BLACK); person(10.4, 9.6, 16); person(19.4, 12.4, 13.2); return;
    case 'schoolbar': text(BLACK, LIME, [['SCHOOL', 8.4, 5, 1.25]]); return;
    case 'schoolhere': text(BLACK, LIME, []); return arrowTo(23, 2.6, Math.PI * .84, 16.5, 1.8, 5);
    case 'noleft': case 'noright': case 'noleftu': plate(WHITE); edge(BLACK, .3, .4); ink(BLACK); turned(c, c - 4.2, 9, t === 'noright' ? 1 : -1); return barred();
    case 'nou': plate(WHITE); edge(BLACK, .3, .4); ink(BLACK); g.lineWidth = 2.3; g.beginPath(); g.moveTo(15.8, 18); g.lineTo(15.8, 10); g.arc(12, 10, 3.8, 0, Math.PI, true); g.lineTo(8.2, 13); g.stroke(); shape(8.2, 18, 4.9, 12.6, 11.5, 12.6); return barred();
    case 'allright': case 'allleft': { text(BLACK, WHITE, [['ALL', 6, 3.3], ['TRAFFIC', 11, 3.3]]); const r = t === 'allright'; return arrowTo(r ? 3.4 : W - 3.4, 17, r ? 0 : Math.PI, 17.2, 1.7, 5.2); }
    case 'keepright': plate(WHITE); edge(BLACK, .5, .6); ink(BLACK); g.beginPath(); g.moveTo(5.4, H - 3); g.lineTo(5.4, H - 11); g.quadraticCurveTo(8, H - 14.4, 10.6, H - 11); g.lineTo(10.6, H - 3); g.fill(); g.lineWidth = 2; g.beginPath(); g.moveTo(10, 24); g.bezierCurveTo(10, 14, 17.2, 17, 17.2, 8); g.stroke(); return shape(17.2, 2.8, 13.8, 9, 20.6, 9);
    case 'twoway': diamond(); arrowTo(16, 13, Math.PI / 2, 17, 2.3, 6); return arrowTo(26, 30, up, 17, 2.3, 6);
    case 'walkers': diamond(LIME); return person(c, 10, 23); case 'play': diamond(LIME); person(15.6, 18, 13); person(27, 16, 14); line(1.3, 10.5, 30.6, 32, 27.2); return shape(c, 28.6, c - 2.6, 33.4, c + 2.6, 33.4);
    case 'notruck': plate(WHITE); edge(BLACK, .5, .6); ink(BLACK); truck(6, 11.5, 18); middle('EXCEPT', c, 33, 2.4, 22); middle('LOCAL DELIVERIES', c, 37.6, 2.4, 24); return barred();
    case 'truckroute': plate('#0f6b3e'); edge(WHITE, .5, .7); ink(WHITE); truck(10, 4, 16); return middle('TRUCK ROUTE', c, 20, 4.1, 29);
    case 'camera': plate(WHITE); edge(BLACK, .5, .6); ink(BLACK); g.fillRect(3, 6, 8.6, 6); g.fillRect(5.6, 4.6, 3, 2); ink(WHITE); disc(7.3, 9, 2); ink(BLACK); disc(7.3, 9, 1.1); left('BUS', 14, 7.6, 3.4, 18); left('CORRIDOR', 14, 12.4, 3.4, 19); return middle('PHOTO ENFORCED', c, 19.8, 3.2, 31);
    case 'curveR': case 'curveL': { diamond(); g.save(); if (t === 'curveL') { g.translate(W, 0); g.scale(-1, 1); } g.lineWidth = 2.8; g.beginPath(); g.moveTo(17.6, 31.6); g.lineTo(17.6, 24); g.quadraticCurveTo(17.6, 19, 22.4, 16.4); g.stroke(); shape(27.8, 12.4, 19.6, 13.2, 24, 20.4); return g.restore(); }
    case 'chevronR': case 'chevronL': plate(YELLOW, .8); ink(BLACK); g.save(); if (t === 'chevronL') { g.translate(W, 0); g.scale(-1, 1); } shape(3, 2, 9, 2, 15.6, 12, 9, 22, 3, 22, 9.4, 12); return g.restore();
    case 'arrows': case 'arrowR': case 'arrowL': plate(YELLOW, 1); edge(BLACK, .5, .6); ink(BLACK); if (t !== 'arrowL') arrowTo(t === 'arrows' ? c : 5, 9, 0, t === 'arrows' ? 14 : 27, 3, 8.4); if (t !== 'arrowR') arrowTo(t === 'arrows' ? c : W - 5, 9, Math.PI, t === 'arrows' ? 14 : 27, 3, 8.4); return;
    case 'stripesR': case 'stripesL': { plate(YELLOW, .6); ink(BLACK); g.save(); g.beginPath(); g.rect(0, 0, W, H); g.clip(); const s = t === 'stripesR' ? -1 : 1; for (let y = -12; y < 60; y += 11) shape(0, y, 12, y + 12 * s, 12, y + 12 * s + 5.4, 0, y + 5.4); return g.restore(); }
    case 'red': ink(RED); return shape(c, 0, W, c, c, W, 0, c);
    case 'fulllane': plate(WHITE); edge(BLACK, .5, .6); ink(BLACK); bike(8.6, 3.4, 12.6); for (const [s, y] of [['ALLOWED', 16.9], ['USE OF', 21.4], ['FULL LANE', 26.2]]) middle(s, c, y, 3.2, 25); return;
    case 'bikeroute': plate('#0f6b3e'); edge(WHITE, .4, .5); ink(WHITE); bike(6, 3.6, 12); return middle('BIKE ROUTE', c, 15, 3, 20);
    case 'buslane': plate(WHITE); edge(BLACK, .5, .6); ink(BLACK); middle('BUS LANE', c, 8, 4.4, 30); middle('BUSES ONLY', c, 14.4, 3.4, 30); return middle('& RIGHT TURNS', c, 20, 2.8, 30);
    case 'nowalk': plate(WHITE); edge(BLACK, .3, .4); ink(BLACK); person(c, 4.6, 15); return barred();
    default: plate(WHITE); edge(BLACK, .5, .6);
  }
}
