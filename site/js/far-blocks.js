// Reads the files of the far city, see far-city.js and tools/far/masses.mjs.
export const WIDE = 6;   // squares to a file, across and up
/** The columns of a file as lists for the graphics card, square by square: { at: 'i_j', n, high, place, paint }. */
export function opened(b, I, J) {
  const head = new Uint32Array(b.slice(0, 288).buffer), n = (b.length - 288) / 12, out = []; let at = 288, k = 0; const one = () => b.subarray(at, at += n), two = () => { const lo = one(), hi = one(); return i => lo[i] | hi[i] << 8; }, x = two(), y = two(), w = one(), d = one(), turn = one(), h = one(), roof = two(), wall = two();
  for (let q = 0; q < 36; q++) {
    const many = head[q * 2] + head[q * 2 + 1]; if (!many) continue; const place = new Uint16Array(many * 4), paint = new Uint16Array(many * 2); let high = 0;
    for (let i = 0; i < many; i++, k++) { place[i * 4] = x(k); place[i * 4 + 1] = y(k); place[i * 4 + 2] = w[k] | d[k] << 8; place[i * 4 + 3] = turn[k] | h[k] << 8; paint[i * 2] = roof(k); paint[i * 2 + 1] = i < head[q * 2] ? wall(k) : 0; if (h[k] > high) high = h[k]; }
    out.push({ i: I * WIDE + q % WIDE, j: J * WIDE + Math.floor(q / WIDE), n: many, high: high / 5, place, paint });
  }
  return out;
}
