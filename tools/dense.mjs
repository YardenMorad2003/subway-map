// Rewrites the bytes in the data's JSON files from base64 to a denser text, 8 percent smaller: node tools/dense.mjs FOLDER
//
// Only for the copy that goes on the Claude page (tools/photo/claude_page.py calls it); the tools read and write base64. site/js/bytes.js reads both and describes the writing.
import fs from 'fs'; import path from 'path'; import { bytes } from '../site/js/bytes.js';

const SIGNS = Array.from({ length: 95 }, (_, i) => String.fromCharCode(32 + i)).filter(c => c !== '"' && c !== '\\');
export function dense(b) {
  const out = []; let v = 0, n = 0, bits = 0; const put = x => out.push(SIGNS[x % 93], SIGNS[x / 93 | 0]);
  for (const byte of b) { v |= byte << n; n += 8; if (n > 13) { let x = v & 8191, k = 13; if (x < 457) { x = v & 16383; k = 14; } put(x); v >>= k; n -= k; bits += k; } }
  if (n) { put(v); bits += v < 457 ? 14 : 13; } return (bits >> 3 > b.length ? '#' : '!') + out.join('');
}
const LEAST = 100;   // shorter texts may be names, and are not worth it
const change = v => {
  if (typeof v === 'string') { if (v.length < LEAST || v.length % 4 || !/^[A-Za-z0-9+/]+={0,2}$/.test(v)) return v; const b = Buffer.from(v, 'base64'), t = dense(b); if (Buffer.compare(b, bytes(t))) throw new Error('a text does not read back'); return t; }
  if (Array.isArray(v)) return v.map(change); if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, w]) => [k, change(w)])); return v;
};
if (process.argv[1] && import.meta.url.endsWith(path.basename(process.argv[1]))) {
  let was = 0, now = 0; const walk = d => { for (const f of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, f.name); if (f.isDirectory()) walk(p); else if (p.endsWith('.json')) { const text = fs.readFileSync(p, 'utf8'); was += Buffer.byteLength(text); if (/"[A-Za-z0-9+/]{99}/.test(text)) { const t = JSON.stringify(change(JSON.parse(text))); fs.writeFileSync(p, t); now += Buffer.byteLength(t); } else now += Buffer.byteLength(text); } } };
  walk(process.argv[2]); console.log(`${(was / 1e6).toFixed(1)} MB of JSON, now ${(now / 1e6).toFixed(1)}`);
}
