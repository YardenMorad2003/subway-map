// Rows of houses that were built together look built together: one front colour, one colour of the back walls, one style and one number along the row (the number decides lintels, trim, stoops, doors and bays), with an odd one in between that was painted or rebuilt.
//
// Two ways to know a row. On record (tools/windows/styles.py: neighbours with the same year, use, width and height; a number from 0 to 31 in site/data/d/), which is strict, because many years in the city's records are guesses.
// And by eye, here: small houses whose fronts stand in one line and touch, as wide and as high as each other within less than half a metre, both with a style for brick or row houses, or both small houses of the kind that Queens has in rows. That is a guess: such houses were mostly built together, not always.
// The colour of each front was read house by house from photos from the air or guessed, so a row came out as a patchwork. Here the colour that most houses of a row have wins, if one in three has it; a house whose own colour differs keeps it in one case of four, by chance (at the back, where fewer walls were read from a photo, one of seven).
// Runs in the worker, as the first step of city() in shapes.js; no data of its own.
const LIKE = 34, NEAR = 150, FAR2 = 160 * 160;   // decimetres: the grid, and how far the first corners of two neighbours of a row may lie apart (squared)
const lot = (x, y, q) => { const v = Math.sin(x * .129898 + y * .78233 + q * 37.719) * 43758.5453; return v - Math.floor(v); };

/** For every building: the places of its front colour and of its side and back colour in the palette (as d.face and d.wall have them, but the same along a row), its style (as d.style without the highest bit) and the number its row shares, or -1 for a house that keeps its own. `kindOf(style)` says what kind of wall a style is for. */
export function together(d, palette, kindOf = () => 0) {
  const n = d.roofs.length, style = Uint8Array.from(d.style, v => v & 127), seeds = new Int16Array(n).fill(-1); let v; try { v = walk(d); } catch { return [d.face, d.wall, style, seeds]; }
  const { X, Y, no, lead, ends, high } = v, face = Uint8Array.from(d.face), wall = Uint8Array.from(d.wall), grid = new Map(), find = i => { while (lead[i] !== i) i = lead[i] = lead[lead[i]]; return i; };
  // Rows on record: the same number, and close to each other.
  for (let b = 0; b < n; b++) {
    if (no[b] < 0) continue; const gx = Math.floor(X[b] / NEAR), gy = Math.floor(Y[b] / NEAR);
    for (let p = -1; p < 2; p++) for (let q = -1; q < 2; q++) { const l = grid.get((gx + p) * 65536 + gy + q + no[b] * 2 ** 34); if (l) for (const o of l) if ((X[o] - X[b]) ** 2 + (Y[o] - Y[b]) ** 2 < FAR2) lead[find(o)] = find(b); }
    const k = gx * 65536 + gy + no[b] * 2 ** 34, l = grid.get(k); if (l) l.push(b); else grid.set(k, [b]);
  }
  // Rows that the eye sees: fronts in one line that touch, of the same width and height, for the same kind of wall.
  const at = new Map(), key = (x, y) => Math.floor(x / 10) * 65536 + Math.floor(y / 10);
  for (let b = 0; b < n; b++) {
    const e = ends[b]; if (!e) continue; const [ax, ay, bx, by, long] = e, kind = kindOf(style[b]);
    for (const [x, y] of [[ax, ay], [bx, by]]) for (let p = -10; p < 11; p += 10) for (let q = -10; q < 11; q += 10) { const l = at.get(key(x + p, y + q)); if (!l) continue; for (const o of l) {
      const f = ends[o]; if (o === b || Math.abs(f[4] - long) > WIDTH || Math.abs(high[o] - high[b]) > HEIGHT || !(kind < 2 ? kindOf(style[o]) < 2 : kind === 5 && kindOf(style[o]) === 5)) continue;
      const touch = Math.min(Math.hypot(f[0] - x, f[1] - y), Math.hypot(f[2] - x, f[3] - y)), cross = ((bx - ax) * (f[3] - f[1]) - (by - ay) * (f[2] - f[0])) / (long * f[4]); if (touch < TOUCH && Math.abs(cross) < .06) lead[find(o)] = find(b);
    } }
    for (const [x, y] of [[ax, ay], [bx, by]]) { const k = key(x, y), l = at.get(k); if (l) l.push(b); else at.set(k, [b]); }
  }
  const rows = new Map(); for (let b = 0; b < n; b++) if (no[b] >= 0 || ends[b]) { const k = find(b), l = rows.get(k); if (l) l.push(b); else rows.set(k, [b]); }
  const most = (l, of) => { const count = new Map(); let best = -1, top = 0; for (const b of l) { const f = of[b], m = (count.get(f) || 0) + 1; count.set(f, m); if (m > top) { top = m; best = f; } } return [best, top]; };
  for (const [k, l] of rows) {
    if (l.length < 3) continue;
    for (const [own, out, q, odd] of [[d.face, face, 1, ODD], [d.wall, wall, 2, ODD_BACK]]) {
      // The largest family of colours: those close to one that houses of the row have. Its houses keep their own shade, which differs a little, as bricks of one kiln do.
      const some = [...new Set(l.map(b => own[b]))], like = (i, j) => { const p = palette[i], o = palette[j]; return p && o && p[3] === o[3] && Math.hypot(p[0] - o[0], p[1] - o[1], p[2] - o[2]) < LIKE; }; let best = -1, top = 0;
      for (const f of some) { let m = 0; for (const b of l) if (like(own[b], f)) m++; if (m > top || m === top && f === most(l, own)[0]) { top = m; best = f; } }
      if (top * 3 < l.length || top === l.length || (palette[best]?.[3] ?? 9) > 8) continue;   // a row of many colours stays as it is
      for (const b of l) if (!like(own[b], best) && (palette[own[b]]?.[3] ?? 9) <= 8 && lot(X[b], Y[b], q) > odd) out[b] = best;
    }
    const [form, share] = most(l, style), known = l.filter(b => no[b] >= 0), number = known.length ? most(known, no)[0] : Math.floor(lot(X[k], Y[k], 3) * 32);
    for (const b of l) if (style[b] === form || lot(X[b], Y[b], 4) > REBUILT) { style[b] = form; seeds[b] = number * 8 + 4; }   // the others were rebuilt: they keep their style and their own number
  }
  return [face, wall, style, seeds];
}
export const ODD = .25, ODD_BACK = .14, REBUILT = .07, WIDTH = 4.5, HEIGHT = 4, TOUCH = 6;   // decimetres: how much the widths and heights of two neighbours of a row may differ, and how far their fronts may gape

/** Where each building's first corner is, its row number or -1, its height and the ends and length of its front, if it has just one and is a small house. The corners are stored as steps from one to the next, as city() reads them. */
function walk(d) {
  const n = d.roofs.length, X = new Int32Array(n), Y = new Int32Array(n), no = new Int8Array(n).fill(-1), lead = new Int32Array(n), high = new Int32Array(n), ends = new Array(n), edge = i => d.edge[i >> 2] >> (i & 3) * 2 & 3; let c = 0, r = 0, row = 0, bx = 0, by = 0;
  for (let b = 0; b < n; b++) {
    bx += d.x[c]; by += d.y[c]; X[b] = bx; Y[b] = by; lead[b] = b; const first = r; let fronts = 0, best = null;
    for (const e = r + d.roofs[b]; r < e; r++) {
      const m = d.n[r], PX = new Array(m), PY = new Array(m), F = new Array(m); let x = bx, y = by;
      for (let q = 0; q < m; q++, c++) { if (q === 3 && m === 4) { x = PX[0] + PX[2] - PX[1] + d.x[c]; y = PY[0] + PY[2] - PY[1] + d.y[c]; } else if (q || r > first) { x += d.x[c]; y += d.y[c]; } PX[q] = x; PY[q] = y; F[q] = edge(c) === 3; }
      for (let q = 0; q < m; q++) if (F[q]) { const e = (q + 1) % m, long = Math.hypot(PX[e] - PX[q], PY[e] - PY[q]); if (long < 12) continue; fronts++; if (!best || long > best[4]) { best = [PX[q], PY[q], PX[e], PY[e], long]; high[b] = d.top[r]; } }
    }
    if (fronts === 1 && best[4] > 30 && best[4] < 95 && high[b] > 45 && high[b] < 200) ends[b] = best;
    if (d.style[b] > 127) no[b] = d.row[row++];
  }
  return { X, Y, no, lead, ends, high };
}
