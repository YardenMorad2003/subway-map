// Blocks that may be closed to cars today, from the city's list of full street closures for construction (NYC Department of Transportation, a new list each week). Read from the city's server when the layer is switched on, and again every six hours.
// The list says for which days somebody holds a permit to close a block, not at which hours it is closed: the street can be open right now.
import * as THREE from 'three';
import { floored, ribbon, ribbonMaterial } from './railway.js';
import { toXY } from './network.js';

const LIST = 'https://data.cityofnewyork.us/resource/i6b5-j7bu.json', EVERY = 6 * 3600;
/** The permits' own words, in plain ones. The first that fits counts. */
const WHY = [[/CRANE OR SHOVEL ON/, 'A crane or digger in the street'], [/EQUIPMENT OTHER/, 'Building equipment in the street'], [/OCCUPANCY OF ROADWAY/, 'Building work that takes up the road'], [/SIDEWALK|PEDESTRIAN/, 'Work on or beside the sidewalk'], [/SEWER|TRIBUTARY.*WATER|WATER/, 'Water or sewer work'], [/GAS/, 'Gas line work'], [/ELECTRIC|VOLTAGE|CONDUIT|TELEPHONE|COMMUNICATIONS/, 'Electric or phone line work'], [/POLES/, 'Putting up or taking down poles'], [/RAPID TRANSIT/, 'Subway construction'], [/MAJOR RECONSTRUCTION|PAVE|C\.A\.R|CURB/, 'Rebuilding the street'], [/MATERIAL|DEBRIS|TRAILER/, 'Building material in the street'], [/MANHOLE/, 'Manhole work'], [/CORES|BORINGS|TEST PITS/, 'Test digging']];
export const why = p => WHY.find(([r]) => r.test(p))?.[1] || 'Construction work';
const SMALL = new Set(['of', 'the', 'and']), name = s => (s || '').trim().toLowerCase().replace(/\s+/g, ' ').replace(/(^|[ \-(])([a-z])/g, (m, a, b) => a + b.toUpperCase()).replace(/\b[A-Z][a-z]+\b/g, (w, i) => i && SMALL.has(w.toLowerCase()) ? w.toLowerCase() : w).replace(/\b(\d+)( (?:Street|Avenue|Road|Drive|Place|Lane|Terrace|Court))/g, (m, n, r) => n + (n % 100 > 10 && n % 100 < 14 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th') + r);
/** 'YYYY-MM-DD' in New York. */
export const today = now => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(now * 1000);

/** The city's rows as blocks: where they lie, between which streets, for what, and until when. Several permits for one block are one block. */
export function blocks(rows, day) {
  const by = new Map(); for (const r of rows) {
    const from = r.work_start_date?.slice(0, 10), to = r.work_end_date?.slice(0, 10), lines = r.the_geom?.coordinates; if (!lines || !from || from > day || to < day) continue;
    const key = r.segmentid || r.uniqueid; let b = by.get(key); if (!b) by.set(key, b = { key, name: name(r.onstreetname), between: [name(r.fromstreetname), name(r.tostreetname)], lines: lines.map(l => l.map(([lon, lat]) => toXY(lat, lon))).filter(l => l.length > 1), why: [], until: to });
    const w = why(r.purpose || ''); if (!b.why.includes(w)) b.why.push(w); if (to > b.until) b.until = to;
  }
  return [...by.values()].filter(b => b.lines.length);
}

export class Closures {
  constructor() { this.object = new THREE.Group(); this.object.visible = false; this.all = []; this.at = 0; }
  get on() { return this.object.visible; }
  async load(now, get = fetch) {
    if (this.at && now - this.at < EVERY) return; const day = today(now), q = new URLSearchParams({ $select: 'the_geom,segmentid,uniqueid,onstreetname,fromstreetname,tostreetname,work_start_date,work_end_date,purpose', $where: `work_start_date<='${day}T23:59:59' and work_end_date>='${day}T00:00:00'`, $limit: '20000' });
    const r = await get(`${LIST}?${q}`, { signal: AbortSignal.timeout(20000) }); if (!r.ok) throw new Error('HTTP ' + r.status); this.show(blocks(await r.json(), day)); this.at = now;
  }
  show(all) {
    this.all = all; for (const m of this.object.children) m.geometry.dispose(); this.object.clear(); if (!all.length) return;
    this.material ||= this.make(); const m = ribbon(all.flatMap(b => b.lines.map(l => ({ pts: l.map(p => [p[0], p[1], 0]), half: 4.6 }))), this.material); m.renderOrder = -9; this.object.add(m);
  }
  /** Orange and white slanted bars, as on the city's own barriers; from far away plain orange. */
  make() {
    const m = ribbonMaterial({ color: '#e8590c', min: 700 }), last = m.fragmentShader.lastIndexOf('gl_FragColor ='); if (last < 0) throw new Error('ribbonMaterial has changed');
    m.fragmentShader = m.fragmentShader.slice(0, last) + 'if (vD < 1e9) { float s_ = (vA.z / vS + vA.x) / 5., w_ = fwidth(s_) + .001, bar = smoothstep(.5 - w_, .5 + w_, abs(fract(s_) * 2. - 1.)); c = mix(c, mix(vec3(.93, .92, .90) * mix(.75, 1., uDay), c, bar), (1. - smoothstep(.25, .7, w_)) * .9); }\n        ' + m.fragmentShader.slice(last); return floored(m);
  }
  nearest(x, y, reach) {
    let best = null; for (const b of this.all) for (const l of b.lines) for (let i = 1; i < l.length; i++) { const [ax, ay] = l[i - 1], dx = l[i][0] - ax, dy = l[i][1] - ay, t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1))), d = Math.hypot(x - ax - dx * t, y - ay - dy * t); if (d < reach) { reach = d; best = { ...b, x: ax + dx * t, y: ay + dy * t }; } } return best;
  }
}
