// Ground floors for drawn buildings whose wall pattern runs down to the sidewalk and that tools/icons/ground.py gave no lobby (job 175):
// an entrance on the longest street wall, a service door, here and there a garage door, a closed shutter, a grille for air, a standpipe, and a stone foot along the wall.
// All of it is made up from the width of the wall, the width of its bays and the height of the house; nothing says what stands there in reality. shops.js builds it near the camera, on computers only.
const { floor, min, max, round, abs } = Math;
export const GROUND = { service: 1, garage: 1, shutter: 1, vent: 1, foot: 1 };
const LARGE = 12, LEAST = 6;   // metres: houses lower than this, and walls shorter, stay as they are

/** What goes where on one wall. long: metres; taken: [from, to] of the shops that hang there; plain: { peak, bay, floor, glass }; main: is it the wall for the entrance; luck(q): 0 to 1, the same for the same wall. Returns [from, to, what], whole bays each, none over another. */
export function ground(long, taken, plain, main, luck) {
  if (plain.peak < LARGE || long < LEAST || plain.kind > 1) return [];
  const n = max(1, round(long / max(.9, plain.bay))), w = long / n, used = new Uint8Array(n), out = [], bays = m => max(1, Math.ceil(m / w - .15));
  for (const [a, b] of taken) for (let i = max(0, floor(a / w + .05)); i < min(n, Math.ceil(b / w - .05)); i++) used[i] = 1;
  const fits = (i, m) => { if (i < 0 || i + m > n) return false; for (let q = i; q < i + m; q++) if (used[q]) return false; return true; }, take = (i, m, what) => { used.fill(1, i, i + m); out.push([i * w, (i + m) * w, what]); return true; };
  const near = (at, m, what) => { for (let d = 0; d < n; d++) for (const i of [at - d, at + d]) if (fits(i, m)) return take(i, m, what); return false; };
  if (main) { const m = min(n, bays(min(5.4, max(2.9, long * .16)))); if (m * w <= 7.5) near(round((n - m) / 2), m, 'entrance'); }
  const side = luck(1) < .5, end = m => side ? 0 : n - m, other = m => side ? n - m : 0;
  if (!plain.glass) {
    if (long > 11 && luck(2) < (main ? .4 : .28)) { const m = bays(1.25); if (m * w < 4.2 && fits(end(m), m)) take(end(m), m, 'service'); }
    if (long > 20 && plain.peak < 70 && luck(3) < .22) { const m = bays(3.3); if (m * w < 6.5) near(other(m) + (side ? -1 : 1), m, 'garage'); }
    else if (long > 13 && luck(3) > .72) { const m = bays(2.2); if (m * w < 4.6) near(other(m), m, 'shutter'); }
    if (long > 16 && luck(4) < .4) { const m = bays(1.3); if (m * w < 4) near(round(n * (side ? .7 : .3)), m, 'vent'); }
  }
  // The foot fills what is left, in runs.
  if (!plain.glass && plain.low > .45) for (let i = 0; i < n; i++) if (!used[i]) { let j = i; while (j < n && !used[j] && (j - i) * w < 12) j++; out.push([i * w, j * w, 'foot']); i = j - 1; }
  return out;
}

/** One piece, in a kit of shops.js that looks at the wall: u along it from 0 to W, y up, o out. w: the wall with its tone and `plain`; made: the kit's materials. `first` says that a standpipe goes on this piece of foot. */
export function piece(k, what, W, w, luck, made) {
  const { MATT, PAINT, METAL, WALL, RIBS, LAMP } = made, tone = w.tone, by = m => tone.map(c => min(1, c * m)), H = min(4.3, max(3, w.plain.floor)), C = W / 2, steel = [[.20, .21, .22], [.10, .11, .12], [.16, .10, .07], [.07, .10, .08], [.30, .29, .27]][floor(luck(11) * 5)];
  const foot = (u, U) => { if (U - u > .05) k.box(u, U, 0, .52, .06, .105, by(.70), WALL, 'B'); };
  if (what === 'foot') { k.small = false; k.box(0, W, 0, .52, 0, .05, by(.70), WALL, 'B'); k.small = true; if (W > 2.5 && luck(12) < .16) pipe(k, luck(13) < .5 ? .9 : W - .9, .05, made); return; }
  // The wall closed over the bay, with a flat band on top.
  k.small = false; k.box(0, W, 0, H - .1, 0, .06, tone, WALL, 'B'); k.box(0, W, H - .1, H + .04, 0, .11, by(1.05), WALL, '');
  if (what === 'service') {
    const dw = min(1.02, W - .3), a = C - dw / 2, b = C + dw / 2, h = 2.12; k.box(a - .08, b + .08, 0, h + .08, .06, .10, by(.62), PAINT, 'B'); k.box(a, b, .015, h, .10, .105, steel, PAINT, ''); foot(0, a - .08); foot(b + .08, W);
    k.small = true; k.box(a + .04, b - .04, .02, .26, .105, .112, [.33, .33, .32], METAL, ''); k.box(b - .13, b - .08, .98, 1.10, .105, .16, [.42, .42, .41], METAL); if (luck(14) < .6) k.box(a + dw * .3, b - dw * .3, 1.45, 1.62, .105, .11, [.72, .70, .64], PAINT, '');   // a kick plate, the handle, a small plate without words
    k.box(C - .08, C + .08, h + .22, h + .36, .06, .19, [.16, .16, .17], METAL, ''); k.box(C - .06, C + .06, h + .205, h + .22, .10, .18, [1, .80, .55], LAMP, 'T');
    return;
  }
  if (what === 'vent') {
    const vw = min(1.5, W - .4), a = C - vw / 2, b = C + vw / 2, y = min(2.3, H - 1.5), Y = y + .9; foot(0, W); k.box(a - .05, b + .05, y - .05, Y + .05, .06, .09, steel.map(c => c * .8), METAL, ''); k.small = true; for (let i = 0; i < 9; i++) { const e = y + (i + .5) * .1; k.face([[a, e - .045, .085], [b, e - .045, .085], [b, e + .04, .125], [a, e + .04, .125]], steel, METAL); }
    return;
  }
  // Garage door or shutter: slats that roll up into a box, between guards.
  const garage = what === 'garage', dw = min(garage ? 3.5 : 2.6, W - .35), a = C - dw / 2, b = C + dw / 2, h = min(garage ? 3.0 : 2.5, H - .7), slat = [[.42, .43, .44], [.30, .31, .32], [.36, .34, .30], [.16, .20, .24]][floor(luck(15) * 4)];
  k.box(a - .1, b + .1, 0, h + .34, .06, .09, by(.6), PAINT, 'B'); k.box(a, b, garage ? .01 : .5, h, .09, .1, slat, RIBS, ''); k.box(a - .04, b + .04, h, h + .30, .09, .2, slat.map(c => c * .8), METAL, ''); foot(0, a - .1); foot(b + .1, W); if (!garage) k.box(a - .1, b + .1, 0, .5, .09, .13, by(.72), WALL, 'B');
  k.small = true; for (const u of [a - .035, b - .035]) k.box(u, u + .07, garage ? 0 : .5, h, .09, .13, [.2, .2, .21], METAL, 'TB');
  if (garage) { for (const u of [a - .2, b + .08]) k.box(u, u + .12, 0, .95, .10, .22, [.62, .47, .05], PAINT, 'B'); k.box(a, b, 0, .025, .1, .9, [.19, .19, .19], MATT, 'B'); }   // yellow guards, and the sidewalk worn dark where cars cross
}

/** A standpipe: a plate on the wall with two capped inlets for the fire brigade. */
function pipe(k, u, o, { METAL, PAINT }) {
  const brass = [.45, .31, .10]; k.box(u - .24, u + .24, .58, .86, o, o + .025, [.36, .05, .04], PAINT, ''); for (const x of [u - .11, u + .11]) { k.tube([[x, .70, o + .02], [x, .68, o + .14]], .05, 7, brass, METAL); k.box(x - .06, x + .06, .62, .74, o + .14, o + .17, brass, METAL, ''); }
}
