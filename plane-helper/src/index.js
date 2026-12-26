// Live planes for the subway map.
// The map's visitors ask this helper; the helper asks FlyItalyADSB at most once every 10 seconds, however many
// visitors there are, and shares the answer. That keeps the key private and stays inside the free plan
// (one request per 10 s, day and night, is at most 267,840 a month; the free plan allows 300,000).
import { DurableObject } from 'cloudflare:workers';

const AREA = 'lat/40.72/lon/-73.98/dist/90?with=route';        // km around lower Manhattan; reaches JFK, LaGuardia, Newark and their approaches
const EVERY = 10_000, KEEP = 60_000;                   // ms between requests; how old an answer may get before we say there is none
const CREDIT = 'Flight data: FlyItalyADSB (flyitalyadsb.com), CC BY-SA 4.0';
const number = v => (typeof v === 'number' && Number.isFinite(v) ? v : null);

/** Keep only what the map draws. Planes whose owners asked not to be tracked (PIA, LADD) military ones and airport vehicles are left out. */
export function tidy(raw) {
  const planes = [];
  for (const a of Array.isArray(raw?.ac) ? raw.ac : []) {
    if (number(a.lat) === null || number(a.lon) === null || (a.dbFlags & 13) || /^C/.test(a.category)) continue;   // C: airport vehicles and towers
    const ground = a.alt_baro === 'ground';
    planes.push({
      id: a.hex, flight: (a.flight || '').trim(), type: a.t || '', kind: a.category || '', lat: a.lat, lon: a.lon, ground,
      feet: ground ? 0 : number(a.alt_baro) ?? number(a.alt_geom), climb: number(a.baro_rate),
      real: ground || number(a.alt_geom) === null ? null : a.alt_geom + 105,   // feet above the sea by GPS, which reads about 105 ft low here; air pressure can be off by hundreds
      knots: number(a.gs), track: number(a.track), age: number(a.seen_pos) ?? 0,
      from: a.route?.from_iata || null, to: a.route?.to_iata || null,   // where this flight number usually goes, not a promise about today
    });
  }
  return planes;
}

/** One shared copy for the whole world, so visitors never add to the number of requests. */
export class Sky extends DurableObject {
  last = null; asked = 0; wait = 0; asking = null;

  async planes() {
    const now = Date.now();
    if (!this.asking && now - this.asked >= EVERY && now >= this.wait) {
      this.asked = now; this.asking = this.ask().finally(() => { this.asking = null; });
    }
    if (this.asking) await this.asking;
    return this.last && Date.now() - this.last.time < KEEP ? this.last : null;
  }

  async ask() {
    try {
      const r = await fetch(`${this.env.SOURCE}/${AREA}`, { headers: { 'X-Api-Key': this.env.PLANES_KEY || '', 'User-Agent': 'subway-map-planes' }, signal: AbortSignal.timeout(8000) });
      if (!r.ok) {   // a wrong key or a used-up month won't fix itself in 10 seconds
        const s = Number(r.headers.get('Retry-After')); this.wait = Date.now() + (s > 0 ? Math.min(s, 3600) * 1000 : r.status < 500 ? 300_000 : 30_000);
        console.warn('Plane source answered', r.status); return;
      }
      this.last = { time: Date.now(), credit: CREDIT, planes: tidy(await r.json()) };
    } catch (e) { console.warn('Plane source did not answer', e.name); }
  }
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin'), allowed = env.SITES.split(',').includes(origin);
    const reply = (status, body) => Response.json(body, { status, headers: { Vary: 'Origin', 'Cache-Control': 'no-store', ...(allowed && { 'Access-Control-Allow-Origin': origin }) } });
    if (new URL(request.url).pathname !== '/planes') return reply(404, { error: 'Live planes are at /planes' });
    if (request.method !== 'GET') return reply(405, { error: 'Only GET' });
    if (!allowed) return reply(403, { error: 'This helper only serves the subway map' });
    const found = await env.SKY.get(env.SKY.idFromName('new-york')).planes();
    return found ? reply(200, { ...found, now: Date.now() }) : reply(503, { error: 'No live planes right now' });
  },
};
