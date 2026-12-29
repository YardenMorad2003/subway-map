// Put in front of every script by `TRACK=1 node tools/look/webkit.mjs ...`: counts the lists of numbers (typed arrays of 8 KB and more) that are alive, by the place in the code that made them or by the worker they came from,
// and pictures and canvases by their size. Workers tell the page every second. __held() on the page gives everything, largest first. Slows the map down a little; plain objects and text are not counted.
(() => {
  const G = globalThis; if (G.__trk) return; G.__trk = true;
  const live = new Map(), known = new WeakMap(), page = typeof document !== 'undefined', me = page ? 'page' : (G.location?.pathname.split('/').pop() || 'worker') + '#' + Math.random().toString(36).slice(2, 5);
  const reg = new FinalizationRegistry(([tag, n]) => live.set(tag, live.get(tag) - n)), AB = ArrayBuffer, pix = [];
  const where = () => { const out = []; for (const l of new Error().stack.split('\n')) { if (/__trk|__track|^\s*(at )?(where|construct|Object\.construct)\b/.test(l) || !/\.js/.test(l)) continue; const m = l.match(/([\w.-]+\.js):(\d+)/), f = l.match(/^\s*(?:at )?([\w.$<> ]+?)[@ (]/); if (m) out.push(`${m[1]}:${m[2]} ${f ? f[1] : ''}`); if (out.length > 2) break; } return out.join(' < ') || '?'; };
  const __trk_put = (b, tag) => { if (!(b instanceof AB) || b.byteLength < 8192 || known.has(b)) return; tag ||= where(); const n = b.byteLength, e = [tag, n]; known.set(b, e); live.set(tag, (live.get(tag) || 0) + n); reg.register(b, e, b); };
  const __trk_drop = b => { const e = known.get(b); if (!e) return; known.delete(b); reg.unregister(b); live.set(e[0], live.get(e[0]) - e[1]); };
  const __trk_walk = (v, tag, d = 0, c = { n: 0 }) => { if (!v || typeof v !== 'object' || d > 7 || c.n++ > 60000) return; if (v instanceof AB) return __trk_put(v, tag); if (AB.isView(v)) return __trk_put(v.buffer, tag); if (G.ImageBitmap && v instanceof ImageBitmap) return void pix.push([new WeakRef(v), tag]); if (Array.isArray(v)) { for (const x of v) __trk_walk(x, tag, d + 1, c); return; } if (v instanceof Map) { for (const x of v.values()) __trk_walk(x, tag, d + 1, c); return; } for (const k in v) __trk_walk(v[k], tag.split('.').length > 3 ? tag : tag + '.' + k, d + 1, c); };
  for (const k of ['Int8Array', 'Uint8Array', 'Uint8ClampedArray', 'Int16Array', 'Uint16Array', 'Int32Array', 'Uint32Array', 'Float32Array', 'Float64Array', 'ArrayBuffer']) {
    const C = G[k], P = new Proxy(C, { construct(t, a, nt) { const o = Reflect.construct(t, a, nt === P ? t : nt); if (o.byteLength >= 8192) __trk_put(o.buffer || o); return o; } }); C.prototype.constructor = P; G[k] = P;
  }
  { const t = AB.prototype.transfer; if (t) AB.prototype.transfer = function (...a) { __trk_drop(this); const r = t.apply(this, a); __trk_put(r); return r; }; const s = AB.prototype.slice; AB.prototype.slice = function (...a) { const r = s.apply(this, a); __trk_put(r); return r; }; }
  for (const C of [G.Response, G.Blob]) if (C) { const f = C.prototype.arrayBuffer; C.prototype.arrayBuffer = function () { const tag = 'read: ' + (this.url || '').split('/').slice(-2).join('/').split('?')[0] + ' ' + where(); return f.call(this).then(b => { __trk_put(b, tag); return b; }); }; }
  if (G.createImageBitmap) { const f = G.createImageBitmap; G.createImageBitmap = function (...a) { const tag = 'picture ' + where(); return f.apply(this, a).then(b => { pix.push([new WeakRef(b), tag]); return b; }); }; }
  if (G.OffscreenCanvas) { const C = G.OffscreenCanvas; G.OffscreenCanvas = new Proxy(C, { construct(t, a) { const o = new t(...a); pix.push([new WeakRef(o), 'canvas ' + where()]); return o; } }); }
  if (page) { const f = document.createElement; document.createElement = function (n, ...r) { const o = f.call(this, n, ...r); if (/^canvas$/i.test(n)) pix.push([new WeakRef(o), 'canvas ' + where()]); return o; };
    const I = G.Image; G.Image = new Proxy(I, { construct(t, a) { const o = new t(...a); pix.push([new WeakRef(o), 'image ' + where()]); return o; } }); }
  const sum = () => { const o = {}; for (const [k, n] of live) if (n > 2e5) o[k] = n; for (let i = pix.length - 1; i >= 0; i--) { const v = pix[i][0].deref(); if (!v) { pix.splice(i, 1); continue; } const n = (v.naturalWidth || v.width || 0) * (v.naturalHeight || v.height || 0) * 4; if (n) o[pix[i][1]] = (o[pix[i][1]] || 0) + n; } return o; };
  const sendOut = (real, self) => function (data, opt) { const list = Array.isArray(opt) ? opt : opt?.transfer; if (list) for (const b of list) __trk_drop(b); return real.call(self || this, data, opt); };
  if (page) {
    const others = new Map(), ch = new BroadcastChannel('__trk'); ch.onmessage = e => e.data.gone ? others.delete(e.data.me) : others.set(e.data.me, [e.data.sum, Date.now()]);
    const W = G.Worker; G.Worker = class extends W { constructor(u, o) { super(u, o); const name = String(u).split('/').pop().split('?')[0]; this.addEventListener('message', e => __trk_walk(e.data, 'from ' + name)); } }; W.prototype.postMessage = sendOut(W.prototype.postMessage);
    G.__held = () => { const all = []; for (const [k, n] of Object.entries(sum())) all.push(['page  ' + k, n]); for (const [w, [s, t]] of others) { if (Date.now() - t > 4000) { others.delete(w); continue; } for (const [k, n] of Object.entries(s)) all.push([w + '  ' + k, n]); } return all.sort((a, b) => b[1] - a[1]); };
  } else {
    const ch = new BroadcastChannel('__trk'); setInterval(() => ch.postMessage({ me, sum: sum() }), 1000); addEventListener('message', e => __trk_walk(e.data, 'given')); G.postMessage = sendOut(G.postMessage, G);
  }
})();
