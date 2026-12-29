// Names, route bullets and "next stop" tags, drawn flat over the 3D view.
import * as THREE from 'three';
import { bullet, serves } from './network.js';
import { tag as price } from './homes.js';
/** Schools that choose students by a test or an audition: the words on their label and its colour. */
export const EXAMS = { shsat: ['SHSAT test', '#7a1f6b'], own: ['Own test', '#a3325a'], audition: ['Audition', '#8a4b00'] };
const FONT = '"Helvetica Neue", Helvetica, Arial, sans-serif';

export class Labels {
  constructor(canvas, net) { this.canvas = canvas; this.g = canvas.getContext('2d'); this.net = net; this.cache = new Map(); this.words = new Map(); this.widths = new Map(); this.v = new THREE.Vector3(); this.hits = []; }
  resize(w, h, dpr) { this.w = w; this.h = h; this.dpr = dpr; this.canvas.width = w * dpr; this.canvas.height = h * dpr; this.cache.clear(); this.words.clear(); }
  stamp(route, r, ring) {
    const k = route + r + ring; let c = this.cache.get(k); if (c) return c; if (this.left <= 0) { this.more = true; return this.none ||= Object.assign(document.createElement('canvas'), { width: 1, height: 1 }); } const from = performance.now();
    const { letter, diamond } = bullet(route), info = this.net.routes[route] || { color: '#7c858c', text: '#fff' }, pill = letter.length > 3 || letter === 'MNR' || letter === 'NJT', half = pill && r > 4.5 ? r * (letter.length > 4 ? 2.3 : 1.75) : r;   // railroads get a wide badge
    c = document.createElement('canvas'); c.width = Math.ceil((half + 3) * 2 * this.dpr); c.height = Math.ceil((r + 3) * 2 * this.dpr); const g = c.getContext('2d'); g.scale(this.dpr, this.dpr); g.translate(half + 3, r + 3);
    const shape = q => { g.beginPath(); if (half > r) g.roundRect(r - half - q, -q * .85, (half - r + q) * 2, q * 1.7, 4); else if (diamond) { q *= 1.12; g.moveTo(0, -q); g.lineTo(q, 0); g.lineTo(0, q); g.lineTo(-q, 0); g.closePath(); } else g.arc(0, 0, q, 0, 7); g.fill(); };
    if (ring) { g.fillStyle = '#fff'; shape(r + 1.6); }
    g.fillStyle = info.color; shape(r);
    if (r > 4.5) { g.fillStyle = info.text; g.font = `700 ${half > r ? r * 1.12 : letter.length > 1 ? r * .8 : r * 1.3}px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(letter === 'SIR' ? 'SI' : letter, 0, r * .07); }
    this.left -= performance.now() - from; this.cache.set(k, c); return c;
  }
  text(s, font) { const k = font + s; let w = this.widths.get(k); if (w === undefined) { this.g.font = font; this.widths.set(k, w = this.g.measureText(s).width); } return w; }
  /** Write text with its middle line at y, starting at x or centred on it. Writing is by far the slowest thing a canvas does, so each piece of text is written once and kept as a picture. */
  write(s, x, y, font, fill, halo = '', wide = 0, centre = false) {
    const k = font + fill + halo + wide + s; let c = this.words.get(k); const w = this.text(s, font), pad = 5, d = this.dpr;
    if (!c) {
      if (this.left <= 0) { this.more = true; return; } const from = performance.now();
      if (this.words.size > 1500) this.words.clear(); c = document.createElement('canvas'); const high = parseFloat(font.match(/([\d.]+)px/)[1]) * 1.6 + pad * 2; c.width = Math.ceil((w + pad * 2) * d); c.height = Math.ceil(high * d); const g = c.getContext('2d'); g.scale(d, d);
      g.font = font; g.textBaseline = 'middle'; g.lineJoin = 'round'; if (halo) { g.lineWidth = wide; g.strokeStyle = halo; g.strokeText(s, pad, c.height / d / 2); } g.fillStyle = fill; g.fillText(s, pad, c.height / d / 2); this.words.set(k, c); this.left -= performance.now() - from;
    }
    const W = c.width / d, H = c.height / d, X = x - pad - (centre ? w / 2 : 0), Y = y - H / 2; this.g.drawImage(c, centre ? X : Math.round(X * d) / d, centre ? Y : Math.round(Y * d) / d, W, H);
  }
  project(x, y, z, camera) { const v = this.v.set(x, y + (this.hills?.lift(x, -z) || 0), z).project(camera); return v.z < 1 && Math.abs(v.x) < 1.1 && Math.abs(v.y) < 1.1 ? [(v.x + 1) / 2 * this.w, (1 - v.y) / 2 * this.h] : null; }

  /** A small plane seen from above, nose up. */
  glyph(color, r) {
    const k = 'plane' + color + r; let c = this.cache.get(k); if (c) return c; const R = r + 3; c = document.createElement('canvas'); c.width = c.height = Math.ceil(R * 2 * this.dpr); const g = c.getContext('2d'); g.scale(this.dpr, this.dpr); g.translate(R, R); g.scale(r / 10, r / 10);
    g.beginPath(); for (const [x, y] of [[0, -10], [1.5, -7.5], [1.5, -2.5], [9.5, 3], [9.5, 5], [1.5, 2.5], [1.2, 7], [4, 9], [4, 10], [0, 9.2]]) g.lineTo(x, y); for (const [x, y] of [[-4, 10], [-4, 9], [-1.2, 7], [-1.5, 2.5], [-9.5, 5], [-9.5, 3], [-1.5, -2.5], [-1.5, -7.5]]) g.lineTo(x, y); g.closePath();
    g.lineJoin = 'round'; g.lineWidth = 2.6; g.strokeStyle = '#fff'; g.stroke(); g.fillStyle = color; g.fill(); this.cache.set(k, c); return c;
  }

  /** A pin with an office building on it, or a number. */
  pin(n, mine) {
    const k = `pin${n}${mine}`; let c = this.cache.get(k); if (c) return c; const r = mine ? 14 : 12; c = document.createElement('canvas'); c.width = Math.ceil((r + 3) * 2 * this.dpr); c.height = Math.ceil((r * 2.45 + 6) * this.dpr); const g = c.getContext('2d'); g.scale(this.dpr, this.dpr); g.translate(r + 3, r + 3);
    g.beginPath(); g.arc(0, 0, r, Math.PI * .82, Math.PI * .18); g.lineTo(0, r * 1.45); g.closePath(); g.lineJoin = 'round'; g.lineWidth = 3; g.strokeStyle = '#fff'; g.stroke(); g.fillStyle = mine ? '#ffb000' : '#2f5d12'; g.fill(); g.fillStyle = mine ? '#1b1c1e' : '#fff';
    if (n > 1) { g.font = `700 13px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(n, 0, .5); }
    else { g.beginPath(); g.rect(-5, -7, 6.5, 13); g.rect(2.5, -2, 3.5, 8); for (const y of [-5, -2, 1]) for (const x of [-3.7, -1]) g.rect(x, y, 1.4, 1.6); g.fill('evenodd'); }
    this.cache.set(k, c); return c;
  }

  /** `patient`: writes new names for a few milliseconds only and leaves the others for the next pictures; `more` then says that some are missing. */
  draw({ patient, planes, plane, camera, dist, trains, groups, streets, landmarks, tall, selected, focusGroup, only, night, photo, tag, top, bottom, blocks = [], places = [], homes = [], home, exams = [], employers = [], employer, squash = 1, towns = [], counties = [] }) {
    const { g, w, h } = this; this.left = patient ? 12 : Infinity; this.more = false; g.setTransform(this.dpr, 0, 0, this.dpr, 0, 0); g.clearRect(0, 0, w, h);
    const taken = [[0, 0, w, top], [0, h - bottom, w, h], ...blocks], hits = this.hits = [];
    const free = (a, pad = 2) => { for (const b of taken) if (a[0] - pad < b[2] && a[2] + pad > b[0] && a[1] - pad < b[3] && a[3] + pad > b[1]) return false; return true; };
    const ink = night ? '#f4f1ea' : '#1b1c1e', halo = night ? 'rgba(15,18,23,.85)' : 'rgba(236,233,227,.88)';
    const drawText = (s, x, y, font, a = 1) => { g.globalAlpha = a; this.write(s, x, y, font, ink, halo, 3.5); g.globalAlpha = 1; };

    // 1. Trains: a bullet over every one, then tags for the closest.
    const r = dist > 90000 ? 2.2 : dist > 26000 || places.length && dist > 7000 ? 3.6 : dist > 13000 ? 6 : dist > 6000 ? 7.5 : 9, seen = [];
    for (const t of trains) {
      if (only && !serves(only, t.run.route)) continue;
      const p = t.pos; if (p !== selected?.pos && p.D > Math.max(3800, dist * 4)) continue;
      const q = this.project(p.x, p.y, p.z, camera); if (!q) continue;
      seen.push([t, q[0], q[1] - (dist < 6000 ? r + 7 : 0), t === selected ? -1 : p.D]);
    }
    seen.sort((a, b) => b[3] - a[3]);
    for (const [t, x, y, D] of seen) {
      const R = t === selected ? Math.max(r, 11) : D > 14000 ? Math.min(r, 6) : r;
      const c = this.stamp(t.run.route, R, 1), s = c.width / this.dpr, v = c.height / this.dpr; g.drawImage(c, x - s / 2, y - v / 2, s, v);
      hits.push({ x, y, r: Math.max(17, R + 7), train: t });
    }
    // Planes: a small one for each that is moving, turned the way it flies, and names for the closest.
    if (planes && !only) {
      const list = []; for (const p of planes.list) {
        const o = p.pos, mine = p === plane; if (!o.on || !mine && (dist > 260000 || !o.speed && dist > 5000 || selected && dist < 3000)) continue;
        const q = this.project(o.x, o.y, o.z, camera); if (!q) continue; const D = Math.hypot(o.x - camera.position.x, o.y - camera.position.y, o.z - camera.position.z); if (!mine && D > dist * 4 + 6000) continue; list.push([p, q[0], q[1], D]);
      }
      list.sort((a, b) => (b[0] === plane) - (a[0] === plane) || !a[0].pos.speed - !b[0].pos.speed || a[3] - b[3]); let named = 0;
      for (const [p, x, y, D] of list) {
        const o = p.pos, mine = p === plane, small = dist > 22000 || D > 16000, a = p.about;
        if (small) {
          const b = this.project(o.x + o.tx * D * .02, o.y, o.z - o.ty * D * .02, camera), c = this.glyph(a.color, mine ? 11 : dist > 90000 ? 5 : 8), s = c.width / this.dpr;
          g.save(); g.translate(x, y); if (b) g.rotate(Math.atan2(b[0] - x, y - b[1])); g.drawImage(c, -s / 2, -s / 2, s, s); g.restore();
        }
        hits.push({ x, y, r: mine || small ? 16 : Math.min(30, 14 + 9000 / D), plane: p });
        if (!mine && (dist > 24000 || named >= (w < 700 ? 4 : 10) || !o.speed && dist > 1600)) continue;
        const name = a.airline, rest = a.arriving ? `from ${a.city}` : `to ${a.city}`, f1 = `600 13px ${FONT}`, f2 = `400 13px ${FONT}`, w1 = this.text(name, f1), W = w1 + this.text(rest, f2) + 23, H = 24, X = Math.max(4, Math.min(w - W - 4, x - W / 2)), Y = y - (small ? 13 : Math.min(40, 12 + 9000 / D)) - H, box = [X, Y, X + W, Y + H];
        if (!mine && (!free(box, 4) || Y < top)) continue; taken.push(box); named++;
        g.beginPath(); g.roundRect(X, Y, W, H, 6); g.fillStyle = night ? '#23262b' : '#fffdf8'; g.fill(); g.lineWidth = mine ? 2.5 : 1.2; g.strokeStyle = a.color; g.stroke(); this.write(name, X + 9, Y + H / 2 + .5, f1, ink); g.globalAlpha = .65; this.write(rest, X + 14 + w1, Y + H / 2 + .5, f2, ink); g.globalAlpha = 1;
        hits.push({ box, plane: p });
      }
      if (dist < 130000 && !selected) for (const a of Object.values(planes.airports)) {
        const q = this.project(a.x, 5, -a.y, camera); if (!q || q[1] < top || q[1] > h - bottom) continue; const font = `700 14px ${FONT}`, W = this.text(a.name, font) + 16, box = [q[0] - W / 2, q[1] - 12, q[0] + W / 2, q[1] + 12]; if (!free(box, 2)) continue;
        taken.push(box); g.beginPath(); g.roundRect(box[0], box[1], W, 24, 5); g.fillStyle = '#1d6fa5'; g.fill(); this.write(a.name, box[0] + 8, q[1] + .5, font, '#fff'); hits.push({ box, airport: a });
      }
    }
    // Big employers: a pin each, or one pin with a number where several would overlap.
    const pins = []; for (const e of employer?.x != null ? [employer, ...employers.filter(e => e !== employer)] : employers) {
      const q = this.project(e.x, (e.roof || 0) * squash + 2, -e.y, camera); if (!q || q[1] < top + 30 || q[1] > h - bottom) continue;
      const o = e !== employer && pins.find(o => o.list[0] !== employer && Math.hypot(o.x - q[0], o.y - q[1]) < 28); if (o) o.list.push(e); else pins.push({ x: q[0], y: q[1], list: [e] });
    }
    for (const { x, y, list } of [...pins].reverse()) { const c = this.pin(list.length, list[0] === employer), W = c.width / this.dpr, H = c.height / this.dpr; g.drawImage(c, x - W / 2, y - H + 3, W, H); taken.push([x - 12, y - 32, x + 12, y]); hits.push({ x, y: y - 18, r: 22, employers: list }); }
    for (const { x, y, list } of pins) {
      const s = list.length > 1 ? `${list.length} employers` : list[0].short, font = `700 13px ${FONT}`, W = this.text(s, font), box = [x - W / 2, y + 4, x + W / 2, y + 20]; if (list[0] !== employer && !free(box, 3)) continue;
      taken.push(box); drawText(s, box[0], y + 12, font); hits.push({ box, employers: list });
    }
    // Price tags on homes close up, nearest the middle of the view first.
    let priced = 0; for (const l of home ? [home, ...homes] : homes) {
      const mine = l === home; if (mine && priced || !l.price) continue; const q = this.project(l.x, 9, -l.y, camera); if (!q || q[1] < top + 12 || q[1] > h - bottom) continue;
      const s = (l.kind === 3 || l.kind === 6 ? 'Building ' : '') + price(l.price), font = `700 12.5px ${FONT}`, W = this.text(s, font) + 14, box = [q[0] - W / 2, q[1] - 26, q[0] + W / 2, q[1] - 5]; if (!mine && !free(box, 9)) continue;
      taken.push(box); g.fillStyle = mine ? (night ? '#ffe3ad' : '#1b1c1e') : '#8a2f0c'; g.beginPath(); g.roundRect(box[0], box[1], W, 21, 10.5); g.moveTo(q[0] - 4, q[1] - 5.5); g.lineTo(q[0], q[1]); g.lineTo(q[0] + 4, q[1] - 5.5); g.fill(); g.lineWidth = 1; g.strokeStyle = 'rgba(255,255,255,.55)'; g.beginPath(); g.roundRect(box[0], box[1], W, 21, 10.5); g.stroke();
      this.write(s, box[0] + 7, q[1] - 15, font, mine && night ? '#1b1c1e' : '#fff'); hits.push({ box, home: l }); if (++priced > (w < 700 ? 16 : 45)) break;
    }
    // Schools with an entrance test: a label with the kind of test, only the name where that doesn't fit, or else a dot.
    const tested = exams.map(e => [e, this.project(e.x, 2, -e.y, camera)]).filter(([, q]) => q && q[1] >= top && q[1] <= h - bottom);
    for (const [e, [x, y]] of tested) { g.beginPath(); g.arc(x, y, 5.5, 0, 7); g.fillStyle = EXAMS[e.kind][1]; g.fill(); g.lineWidth = 2; g.strokeStyle = '#fff'; g.stroke(); hits.push({ x, y, r: 16, school: e.school }); taken.push([x - 6, y - 6, x + 6, y + 6]); }
    for (const [e, [x, y]] of tested) {
      const [test, color] = EXAMS[e.kind], font = `700 12.5px ${FONT}`, name = e.name + (e.value ? `  ${e.value}` : ''), w1 = this.text(test, font) + 12, w2 = this.text(name, font) + 14;
      const place = W => { const X = Math.max(4, Math.min(w - W - 4, x - W / 2)); return [X, y + 11, X + W, y + 33]; }, wide = place(w1 + w2), short = place(w2), box = free(wide, 3) ? wide : free(short, 3) ? short : null;
      if (!box) continue; const [X, Y, right] = box; taken.push(box); hits.push({ box, school: e.school });
      g.beginPath(); g.roundRect(X, Y, right - X, 22, 6); g.fillStyle = color; g.fill();
      if (box === wide) { g.beginPath(); g.roundRect(X + w1, Y + 1.5, w2 - 1.5, 19, [0, 4.5, 4.5, 0]); g.fillStyle = night ? '#23262b' : '#fffdf8'; g.fill(); this.write(test, X + 7, Y + 11.5, font, '#fff'); }
      this.write(name, box === wide ? X + w1 + 6 : X + 7, Y + 11.5, font, box === wide ? ink : '#fff');
    }
    // Neighborhood names and figures, when census colours are showing.
    let names = 0; for (const p of places) {
      const q = this.project(p.x, 2, -p.y, camera); if (!q || q[1] < top || q[1] > h - bottom) continue; q[1] += p.drop || 0;   // below a dot
      const f1 = `600 13px ${FONT}`, f2 = `700 14px ${FONT}`, W = Math.max(this.text(p.name, f1), this.text(p.value, f2)), box = [q[0] - W / 2, q[1] - 17, q[0] + W / 2, q[1] + 17]; if (!free(box, 7)) continue;
      taken.push(box); drawText(p.name, q[0] - this.text(p.name, f1) / 2, q[1] - 8, f1); drawText(p.value, q[0] - this.text(p.value, f2) / 2, q[1] + 9, f2); if (++names > (w < 700 ? 14 : 34)) break;
    }
    let tags = 0;   // on a phone three at most, and none for trains at a station, which has its own name there
    if (dist < 5200 || selected) for (let i = seen.length - 1; i >= 0; i--) {
      const [t, x, y] = seen[i], mine = t === selected; if (!mine && (dist > 5200 || tags > (w < 700 ? 2 : dist > 2300 ? 3 : 12) || w < 700 && dist > 300 && t.info.state === 'station')) continue;
      const [name, rest] = tag(t), f1 = `600 13px ${FONT}`, f2 = `400 13px ${FONT}`, w1 = this.text(name, f1), w2 = rest ? this.text(rest, f2) + 5 : 0, W = w1 + w2 + 18, H = 24;
      const X = Math.max(4, Math.min(w - W - 4, x - W / 2)), Y = y - (mine ? 11 : r) - H - 5, box = [X, Y, X + W, Y + H];
      if (!free(box, 3) && !mine) continue;
      taken.push(box, [x - r, y - r, x + r, y + r]); tags++;
      g.beginPath(); g.roundRect(X, Y, W, H, 12); g.fillStyle = night ? '#23262b' : '#fffdf8'; g.fill(); g.lineWidth = mine ? 2.5 : 1.2; g.strokeStyle = this.net.routes[t.run.route]?.color || '#888'; g.stroke();
      this.write(name, X + 9, Y + H / 2 + .5, f1, ink);
      if (rest) { g.globalAlpha = .65; this.write(rest, X + 9 + w1 + 5, Y + H / 2 + .5, f2, ink); g.globalAlpha = 1; }
      hits.push({ box, train: t });
    }

    // 2. Stations, busiest and closest first.
    const list = [];
    for (const s of groups) {
      if (only && !s.members.some(m => m.routes.some(r => serves(only, r)))) continue;
      const D = Math.hypot(s.x - camera.position.x, s.h - camera.position.y, -s.y - camera.position.z); if (D > Math.max(2400, dist * 2.6)) continue;
      const q = this.project(s.x, s.h + 1, -s.y, camera); if (!q || q[1] < top || q[1] > h - bottom) continue;
      list.push([s, q[0], q[1], D / (1 + s.routes.length * .35), D]);
    }
    list.sort((a, b) => (b[0] === focusGroup) - (a[0] === focusGroup) || a[3] - b[3]);
    const max = places.length && dist > 7000 || dist > 110000 && !only ? 0 : only ? 60 : w < 700 ? 14 : 34; let shown = 0;
    const named = new Set();
    for (const [s, x, y, , D] of list) {
      const mine = s === focusGroup, dot = dist > 90000 ? .8 : dist > 20000 ? 1.8 : dist > 9000 ? 2.6 : 4;
      if (D < Math.max(16000, dist * 1.6) && (mine || free([x, y, x, y], 0))) { g.beginPath(); g.arc(x, y, mine ? 6 : dot, 0, 7); g.fillStyle = '#fff'; g.fill(); g.lineWidth = dot > 3 ? 2 : 1; g.strokeStyle = '#1b1c1e'; g.stroke(); hits.push({ x, y, r: 15, group: s }); }
      if (shown >= max && !mine) continue;
      const font = `${mine ? 700 : 600} ${mine ? 15 : 13}px ${FONT}`, W = this.text(s.name, font), br = 7;
      const icons = dist < 11000 || mine ? s.routes.map(k => this.stamp(k === 'S' ? 'GS' : k === 'SIR' ? 'SI' : k, br, 0)) : [], row = icons.reduce((a, c) => a + c.width / this.dpr - 4, 0);
      const X = x - W / 2, box = [Math.min(X, x - row / 2), y + 6, Math.max(X + W, x + row / 2), y + 22 + (row ? 17 : 0)];
      if (!free(box, 5) && !mine) continue;
      taken.push(box); shown++; named.add(s.name); const fade = Math.max(.6, Math.min(1, 1.5 - D / (dist * 2.6)));
      drawText(s.name, X, y + 15, font, fade);
      let left = x - row / 2 - 2; for (const c of icons) { const q = c.width / this.dpr, v = c.height / this.dpr; g.drawImage(c, left, y + 31 - v / 2, q, v); left += q - 4; }
      hits.push({ box, group: s });
    }

    // Counties from far away, and towns outside the city.
    const put = (name, x, y, font, fade) => { const q = this.project(x, 1, -y, camera); if (!q) return false; const W = this.text(name, font), box = [q[0] - W / 2, q[1] - 9, q[0] + W / 2, q[1] + 9]; if (!free(box, 8)) return false; taken.push(box); drawText(name, box[0], q[1], font, fade); return true; };
    if (dist > 60000 && !places.length) for (const c of counties) put(c.name, c.x, c.y, `700 13px ${FONT}`, .8);
    if (dist > 2600 && !places.length && !only) { let n = 0; const least = dist > 60000 ? 60000 : dist > 25000 ? 20000 : 0; for (const t of towns) { if (t.people < least || n >= (w < 700 ? 12 : 30)) break; if (named.has(t.name)) continue; if (Math.hypot(t.x - camera.position.x, camera.position.y, t.y + camera.position.z) < dist * 2.6 && put(t.name, t.x, t.y, `italic 500 13px ${FONT}`, .75)) n++; } }

    // Names over famous towers, when their full height is showing.
    if (!selected && !only && tall > .8 && dist < 9000) for (const [name, x, y, height, from = 9000] of landmarks) {
      if (dist > from) continue;   // lower ones only from nearby
      const D = Math.hypot(x - camera.position.x, y + camera.position.z); if (D > 9500) continue;
      const q = this.project(x, height * tall, -y, camera); if (!q) continue;
      const font = `italic 500 13px ${FONT}`, W = this.text(name, font), box = [q[0] - W / 2, q[1] - 24, q[0] + W / 2, q[1] - 8]; if (!free(box, 4)) continue;
      taken.push(box); drawText(name, box[0], q[1] - 16, font, .85); g.fillStyle = ink; g.fillRect(q[0] - .5, q[1] - 7, 1, 6);
    }

    // 3. Street names, only close up.
    if (dist < 2600) for (const s of streets) {
      const put = (x, y) => this.project(x, s.up ? s.up * tall + 1 - (this.hills && !this.hills.idle ? this.hills.at(x, y) : 0) : 1, -y, camera), a = put(s.x, s.y); if (!a) continue;   // the name of a great bridge lies on its deck, which is as high above the sea as it really is
      const l = Math.hypot(s.tx, s.ty), b = put(s.x + s.tx / l * 20, s.y + s.ty / l * 20); if (!b) continue;
      const W = this.text(s.name, `400 12px ${FONT}`), box = [a[0] - W / 2, a[1] - W / 3, a[0] + W / 2, a[1] + W / 3];
      if (!free(box, 14)) continue; taken.push(box);
      let t = Math.atan2(b[1] - a[1], b[0] - a[0]); if (Math.abs(t) > Math.PI / 2) t += Math.PI;
      g.save(); g.translate(a[0], a[1]); g.rotate(t); g.globalAlpha = photo ? .9 : .62; if (photo) this.write(s.name, 0, 0, `400 12px ${FONT}`, '#fff', 'rgba(18,20,24,.6)', 3, true); else this.write(s.name, 0, 0, `400 12px ${FONT}`, ink, '', 0, true); g.restore();
      if (++shown > max + 14) break;
    }
  }
  pick(x, y) {
    let best = null, score = 1;
    for (const h of this.hits) {
      if (h.box) { if (x >= h.box[0] && x <= h.box[2] && y >= h.box[1] - 4 && y <= h.box[3] + 4 && score > .35) { best = h; score = .35; } }
      else { const d = Math.hypot(h.x - x, h.y - y) / h.r + (h.group ? .15 : 0); if (d < score) { best = h; score = d; } }
    }
    return best;
  }
}
