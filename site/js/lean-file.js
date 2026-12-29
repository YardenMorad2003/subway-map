// A JSON file in which one entry is a long text of packed bytes (the faces of the drawn buildings: 10 MB of it) costs a phone four times its size while it is read:
// the file as text, the entry as text, the same unpacked by atob, and at last the bytes. All but the last wait for the next clearing up, in a worker that lives a few seconds.
// Here the file is read as bytes, the entry is cut out and unpacked from them directly, and only the small rest becomes text.
import { bytes, free } from './bytes.js';

const PLACE = new Uint8Array(128); { const all = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'; for (let i = 0; i < 64; i++) PLACE[all.charCodeAt(i)] = i; }
/** The bytes that base64 between u[from] and u[to] stands for. */
export function unbase(u, from = 0, to = u.length) {
  while (to > from && u[to - 1] === 61) to--; const out = new Uint8Array(Math.floor((to - from) * 3 / 4)); let o = 0, i = from;
  for (; i + 3 < to; i += 4) { const v = PLACE[u[i]] << 18 | PLACE[u[i + 1]] << 12 | PLACE[u[i + 2]] << 6 | PLACE[u[i + 3]]; out[o++] = v >> 16; out[o++] = v >> 8; out[o++] = v; }
  if (to - i === 2) out[o++] = PLACE[u[i]] << 2 | PLACE[u[i + 1]] >> 4; else if (to - i === 3) { const v = PLACE[u[i]] << 10 | PLACE[u[i + 1]] << 4 | PLACE[u[i + 2]] >> 2; out[o++] = v >> 8; out[o++] = v; }
  return out;
}
/** Where `"key":"` begins in these bytes and where the text after it ends, or null. The text must be free of quotes and backslashes, as packed bytes are. */
export function find(u, key) {
  const k = `"${key}":"`, n = k.length, first = k.charCodeAt(0);
  search: for (let i = u.length - n; i >= 0; i--) { if (u[i] !== first) continue; for (let q = 1; q < n; q++) if (u[i + q] !== k.charCodeAt(q)) continue search; const from = i + n; let to = from; while (to < u.length && u[to] !== 34) { if (u[to] === 92) return null; to++; } return to < u.length ? { at: i, from, to } : null; }
  return null;
}
/** The file's content from its bytes, with the entry `key` as bytes instead of text. `u` is given back. */
export function parse(u, key) {
  const where = find(u, key), text = new TextDecoder(); if (!where) { const all = JSON.parse(text.decode(u)); free(u); return all; }
  const { at, from, to } = where, dense = u[from] === 33 || u[from] === 35, packed = dense ? bytes(text.decode(u.subarray(from, to))) : unbase(u, from, to);   // the dense writing of bytes.js is rare and small: by way of text
  const all = JSON.parse(text.decode(u.subarray(0, at)) + `"${key}":""` + text.decode(u.subarray(to + 1))); free(u); all[key] = packed; return all;
}
export const leanFile = (url, key) => fetch(url).then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.arrayBuffer(); }).then(b => parse(new Uint8Array(b), key));
