// One week of flights at JFK, LaGuardia and Newark: who flies where, and where each plane is at any second.
// Data: data/planes.json, made by tools/planes/build.py. Times are seconds into the week, from Monday midnight.

export const WEEK = 7 * 86400, TAXI = 8, LANDING = 68, BRAKES = 1.6;   // metres a second
const TOUCH = 300, STOPPING = (LANDING - TAXI) / BRAKES, SLOWED = (LANDING ** 2 - TAXI ** 2) / 2 / BRAKES;
const undo = list => { let at = 0; return list.map(v => at += v); };
export const pairs = list => { const pts = []; let x = 0, y = 0; for (let i = 0; i < list.length; i += 2) { x += list[i]; y += list[i + 1]; pts.push([x / 10, y / 10]); } return pts; };

export class Flights {
  constructor(raw) {
    const f = raw.flights; this.raw = raw; this.flights = f; f.at = undo(f.at);
    this.paths = raw.paths.map(([airport, kind, runway, seconds, d]) => {
      const n = d.length / 4, x = [], y = [], h = [], t = []; let a = 0, b = 0, c = 0, e = 0;
      for (let i = 0; i < n; i++) { a += d[i * 4]; b += d[i * 4 + 1]; c += d[i * 4 + 2]; e += d[i * 4 + 3]; x.push(a / 10); y.push(b / 10); h.push(c); t.push(e); }
      if (kind === 'arr') {   // end where the wheels touch; what follows on the ground we work out ourselves
        const [rx, ry, hx, hy, , , inset] = raw.airports[airport].runways[runway], tx = rx / 10 + hx * (inset + TOUCH), ty = ry / 10 + hy * (inset + TOUCH), short = i => (tx - x[i]) * hx + (ty - y[i]) * hy;
        while (short(x.length - 1) < 400) for (const v of [x, y, h, t]) v.pop();
        const i = x.length - 1; t.push(t[i] + Math.hypot(tx - x[i], ty - y[i]) / (LANDING + 4)); x.push(tx); y.push(ty); h.push(0);
      }
      return { airport, arriving: kind === 'arr', runway, x, y, h, t, seconds: t[t.length - 1] };
    });
    this.airports = Object.fromEntries(Object.entries(raw.airports).map(([code, a]) => [code, { code, name: a.name, x: a.at[0] / 10, y: a.at[1] / 10, raw: a, ways: new Map() }]));
  }

  // ---- getting about on the ground
  /** Every bend of an airport's taxiways and runways, and what it joins. */
  graph(a) {
    if (a.graph) return a.graph;
    const at = [], next = [], index = new Map(), node = p => { const k = p[0].toFixed(1) + ',' + p[1].toFixed(1); if (!index.has(k)) { index.set(k, at.length); at.push(p); next.push([]); } return index.get(k); };
    for (const [kind, d] of a.raw.lines) {
      const pts = pairs(d); for (let i = 1; i < pts.length; i++) {
        const [p, q] = [pts[i - 1], pts[i]], L = Math.hypot(q[0] - p[0], q[1] - p[1]), n = Math.max(1, Math.ceil(L / 40)); let from = node(p);
        for (let k = 1; k <= n; k++) { const to = node(k === n ? q : [p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n]); next[from].push([to, L / n, kind]); next[to].push([from, L / n, kind]); from = to; }
      }
    }
    const joined = new Set([0]); for (const i of joined) for (const [j] of next[i]) joined.add(j);   // a few mapped pieces touch nothing else
    /** A stand whose lead-in line is known (works.json): the plane stops with its nose wheel at the end of it. */
    const led = ({ line, size }) => { let [x, y] = line.at(-1); const [u, v] = line.at(-2), l = Math.hypot(x - u, y - v), hx = (x - u) / l, hy = (y - v) / l, back = [31.7, 40, 66][size] * .43; x -= hx * back; y -= hy * back; const rest = line.slice(0, -1).filter(p => (x - p[0]) * hx + (y - p[1]) * hy > 4), from = rest[0] || [x - hx * 20, y - hy * 20]; let best = 0, far = 1e9; at.forEach((p, i) => { const d = Math.hypot(p[0] - from[0], p[1] - from[1]); if (d < far && joined.has(i) && next[i].some(e => e[2])) { far = d; best = i; } }); return { node: best, x, y, nose: [hx, hy], via: rest.length ? rest.reverse() : [from] }; };
    const stands = a.raw.gates.map(([, x, y], i) => { const own = a.stands?.[i]; if (own) return led(own); x /= 10; y /= 10; let best = 0, far = 1e9; at.forEach((p, i) => { const d = Math.hypot(p[0] - x, p[1] - y); if (d < far && joined.has(i) && next[i].some(e => e[2])) { far = d; best = i; } }); const s = Math.min(.6, 32 / far); return { node: best, x: x + (at[best][0] - x) * s, y: y + (at[best][1] - y) * s }; });
    return a.graph = { at, next, stands };
  }
  /** The shortest way from a runway to every gate, or from every gate to a runway, keeping off runways where possible. */
  tree(a, runway, arriving) {
    const k = runway + arriving; if (a.ways.has(k)) return a.ways.get(k);
    const { at, next } = this.graph(a), [x, y, hx, hy, long, , inset] = a.raw.runways[runway], along = p => (p[0] - x / 10) * hx + (p[1] - y / 10) * hy, off = p => Math.abs((p[0] - x / 10) * hy - (p[1] - y / 10) * hx);
    const goal = arriving ? Math.min(inset + TOUCH + SLOWED, long - 60) : 30; let start = 0, far = 1e9; at.forEach((p, i) => { const s = along(p), d = off(p) * 4 + Math.abs(s - goal); if (off(p) < 25 && d < far) { far = d; start = i; } });
    const cost = new Float64Array(at.length).fill(1e12), from = new Int32Array(at.length).fill(-1), done = new Uint8Array(at.length), queue = [[0, start]]; cost[start] = 0;
    while (queue.length) {
      let m = 0; for (let i = 1; i < queue.length; i++) if (queue[i][0] < queue[m][0]) m = i; const [c, i] = queue[m]; queue[m] = queue[queue.length - 1]; queue.pop(); if (done[i]) continue; done[i] = 1;
      for (const [j, L, kind] of next[i]) { const back = arriving && kind === 0 && off(at[i]) < 25 && along(at[j]) < along(at[i]), v = c + L * (kind === 0 ? back ? 30 : 3 : 1); if (v < cost[j]) { cost[j] = v; from[j] = i; queue.push([v, j]); } }
    }
    const way = { start, from, routes: new Map() }; a.ways.set(k, way); return way;
  }
  /** Points and distances of one plane's way across the airport, in the direction it travels. */
  route(a, path, gate) {
    const way = this.tree(a, path.runway, path.arriving); if (way.routes.has(gate)) return way.routes.get(gate);
    const { at, stands } = this.graph(a), s = stands[gate], pts = [[s.x, s.y], ...(s.via || [])]; for (let i = s.node, n = 0; i >= 0 && n++ < 5000; i = way.from[i]) pts.push(at[i]);
    if (path.arriving) { pts.push([path.x[path.x.length - 1], path.y[path.y.length - 1]]); pts.reverse(); } else pts.push([path.x[0], path.y[0]]);
    const cum = [0]; for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    const [, gx, gy] = a.raw.gates[gate], nose = Math.hypot(gx / 10 - s.x, gy / 10 - s.y) || 1, r = { pts, cum, length: cum[cum.length - 1], push: s.via ? cum[s.via.length] : cum[1], nose: s.nose || [(gx / 10 - s.x) / nose, (gy / 10 - s.y) / nose] }; way.routes.set(gate, r); return r;
  }

  /** The stands of an airport as works.json has them: for each gate its lead-in line, and those that no gate of the timetable uses. */
  settle(code, field) {
    const a = this.airports[code], all = field.stands.map(([size, d]) => ({ size, line: pairs(d) })); a.stands = field.gates.map(i => i < 0 ? null : all[i]); const used = new Set(field.gates); a.spare = all.filter((s, i) => !used.has(i)); a.graph = null; a.ways.clear();
  }
  /** When each gate of an airport is taken in the week, as [from, to] in seconds. */
  taken(a) {
    if (a.taken) return a.taken; const f = this.flights, all = a.raw.gates.map(() => []); for (let i = 0; i < f.at.length; i++) { const p = this.paths[f.path[i]]; if (p.airport === a.code) all[f.gate[i]].push(p.arriving ? [f.at[i], f.at[i] + f.hold[i] * 60] : [f.at[i] - f.hold[i] * 60, f.at[i]]); } return a.taken = all;
  }

  // ---- where a plane is
  /** Fill `out` with place and direction at a second of the week; false when the plane isn't here. */
  locate(i, w, out) {
    const f = this.flights, path = this.paths[f.path[i]], a = this.airports[path.airport]; let s = w - f.at[i]; if (s > WEEK / 2) s -= WEEK; if (s < -WEEK / 2) s += WEEK;
    if (path.arriving ? s < -path.seconds || s > f.hold[i] * 60 : s > path.seconds || s < -f.hold[i] * 60) return false;
    out.since = s;
    if (path.arriving && s < 0) return this.air(path, path.seconds + s, out, 'landing');
    if (!path.arriving && s >= 0) return this.air(path, s, out, 'climbing');
    const r = this.route(a, path, f.gate[i]), slow = path.arriving ? s < STOPPING ? LANDING * s - BRAKES * s * s / 2 : SLOWED + TAXI * (s - STOPPING) : r.length + TAXI * (s + 18), d = Math.max(0, Math.min(r.length, slow));
    out.left = r.length - d; out.state = path.arriving ? d >= r.length ? 'gate' : s < STOPPING ? 'landed' : 'in' : d <= 0 ? 'gate' : d >= r.length ? 'ready' : 'out'; out.speed = d <= 0 || d >= r.length ? 0 : path.arriving && s < STOPPING ? LANDING - BRAKES * s : TAXI;
    const p = this.along(r, d), q = this.along(r, Math.min(r.length, d + 14)), o = this.along(r, Math.max(0, d - 14)); let tx = q[0] - o[0], ty = q[1] - o[1]; const l = Math.hypot(tx, ty) || 1;
    // Nose to the terminal at the gate; departing planes are pushed out backwards.
    if (path.arriving ? r.length - d < (a.stands ? 26 : 12) : d < r.push) [tx, ty] = r.nose; else { tx /= l; ty /= l; }
    out.up = 0; return this.put(out, p[0], p[1], 0, tx, ty, 0, 0);
  }
  along({ pts, cum }, d) { let lo = 0, hi = cum.length - 2; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (cum[m] <= d) lo = m; else hi = m - 1; } const t = (d - cum[lo]) / (cum[lo + 1] - cum[lo] || 1); return [pts[lo][0] + (pts[lo + 1][0] - pts[lo][0]) * t, pts[lo][1] + (pts[lo + 1][1] - pts[lo][1]) * t]; }
  air(path, t, out, state) {
    const { x, y, h, t: T } = path; let lo = 0, hi = T.length - 2; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (T[m] <= t) lo = m; else hi = m - 1; }
    const D = T[lo + 1] - T[lo] || 1, dx = x[lo + 1] - x[lo], dy = y[lo + 1] - y[lo], L = Math.hypot(dx, dy) || 1; let u = (t - T[lo]) / D, up = h[lo] + (h[lo + 1] - h[lo]) * u, speed = L / D, rise = (h[lo + 1] - h[lo]) / L;
    out.state = state;
    if (state === 'climbing' && lo === 0) { u *= u; speed = 2 * L * (t / D) / D; const off = Math.min(.42, 1900 / L), v = Math.max(0, (u - off) / (1 - off)); up = (h[1] - h[0]) * v ** 1.3 + h[0] * Math.min(1, v * 9); rise = v ? Math.min(.16, v * 1.2) : 0; if (!v) out.state = 'takeoff'; }
    else if (state === 'landing' && up < 40) rise = -rise * .6;   // the nose comes up before the wheels touch
    // Look a little back and ahead, so turns are smooth and the wings lean into them.
    const way = i => Math.atan2(y[i + 1] - y[i], x[i + 1] - x[i]), here = way(lo), near = (i, side) => { if (i < 0 || i > T.length - 2) return 0; let d = way(i) - here; if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; return d * side; };
    const blend = u < .5 ? near(lo - 1, .5 - u) : near(lo + 1, u - .5), yaw = here + blend, turn = ((near(lo + 1, 1) - near(lo - 1, 1)) / 2) / D; out.speed = speed; out.up = Math.max(0, up);
    return this.put(out, x[lo] + dx * u, y[lo] + dy * u, out.up, Math.cos(yaw), Math.sin(yaw), Math.atan(rise), Math.max(-.45, Math.min(.45, -turn * 9)));
  }
  put(o, x, y, h, tx, ty, pitch, bank) { o.x = x; o.y = h + 2.2; o.z = -y; o.tx = tx; o.ty = ty; o.pitch = pitch; o.bank = bank; return true; }

  /** Everything known about one flight, for the panel and the labels. */
  about(i) {
    const f = this.flights, r = this.raw, path = this.paths[f.path[i]], [code, airline, color] = r.airlines[f.airline[i]], [, city, country] = r.others[f.other[i]], [type, size] = r.types[f.type[i]], late = f.late[i] === 9999 ? null : f.late[i];
    return { i, airport: this.airports[path.airport], arriving: path.arriving, runway: path.runway, code, airline, color, city, country, type: ['wide', 'narrow', 'small', ''].includes(type) ? '' : type, size, late, planned: late === null ? null : (f.at[i] - late * 60 + WEEK) % WEEK, number: f.number[i], gate: this.airports[path.airport].raw.gates[f.gate[i]][0], at: f.at[i] };
  }

  /** Flights at an airport that use the runway from one second of the week up to another. */
  between(code, arriving, a, b) {
    const f = this.flights, found = []; for (let i = this.first(a % WEEK), n = 0; n < f.at.length; n++, i = (i + 1) % f.at.length) { const s = (f.at[i] - a % WEEK + WEEK) % WEEK; if (s > b - a) break; const p = this.paths[f.path[i]]; if (p.airport === code && p.arriving === arriving) found.push([i, s]); } return found;
  }
  first(w) { const at = this.flights.at; let lo = 0, hi = at.length; while (lo < hi) { const m = (lo + hi) >> 1; if (at[m] < w) lo = m + 1; else hi = m; } return lo % at.length; }
}
