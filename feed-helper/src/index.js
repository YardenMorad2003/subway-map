// Live trains for the subway map.
// The MTA's terms for its live feeds say that an app must not let its visitors read them straight from the MTA's servers: it has to keep a copy on a
// server of its own and hand that out. This is that server. It asks the MTA for each feed at most once every 15 seconds, however many visitors there are,
// and passes the answer on unchanged.
import { DurableObject } from 'cloudflare:workers';

/** The feeds, by the names the map uses, in the order they are handed out. */
export const FEEDS = { subway: ['nyct%2Fgtfs', 'nyct%2Fgtfs-ace', 'nyct%2Fgtfs-bdfm', 'nyct%2Fgtfs-g', 'nyct%2Fgtfs-jz', 'nyct%2Fgtfs-nqrw', 'nyct%2Fgtfs-l', 'nyct%2Fgtfs-si'], rail: ['lirr%2Fgtfs-lirr', 'mnr%2Fgtfs-mnr'] };
const EVERY = 15_000, KEEP = 180_000, REST = 60_000;   // ms: between two questions; how old a copy may get; how long a feed that refuses is left alone

/** All feeds of a group in one answer: for each, four bytes with its length (0: there is none right now), the biggest first, then the feed itself. */
export function pack(list) {
  const out = new Uint8Array(list.reduce((n, b) => n + 4 + (b?.length || 0), 0)), view = new DataView(out.buffer); let at = 0;
  for (const b of list) { view.setUint32(at, b?.length || 0); at += 4; if (b) { out.set(b, at); at += b.length; } } return out;
}

/** One shared copy for the whole world, so that visitors never add to the number of questions. */
export class Trains extends DurableObject {
  copies = new Map(); asking = new Map(); packed = new Map();

  async get(group) {
    await Promise.all(FEEDS[group].map(f => this.fresh(f))); const now = Date.now(), got = FEEDS[group].map(f => this.copies.get(f)).map(c => c?.body && now - c.time < KEEP ? c : null); if (!got.some(Boolean)) return null;
    const key = got.map(c => c?.time || 0).join(), was = this.packed.get(group); if (was?.key === key) return was.body;
    const body = pack(got.map(c => c?.body)); this.packed.set(group, { key, body }); return body;
  }
  fresh(f) {
    const c = this.copies.get(f) || { time: 0, asked: 0, wait: 0, body: null }, now = Date.now(); this.copies.set(f, c); if (this.asking.has(f)) return this.asking.get(f); if (now - c.asked < EVERY || now < c.wait) return;
    c.asked = now; const p = this.ask(f, c).finally(() => this.asking.delete(f)); this.asking.set(f, p); return p;
  }
  async ask(f, c) {
    try {
      const r = await fetch(`${this.env.SOURCE}/${f}`, { headers: { 'User-Agent': 'subway-map-trains' }, signal: AbortSignal.timeout(8000) });
      if (!r.ok) { c.wait = Date.now() + REST; console.warn('Feed', f, 'answered', r.status); return; }
      c.body = new Uint8Array(await r.arrayBuffer()); c.time = Date.now();
    } catch (e) { console.warn('Feed', f, 'did not answer', e.name); }
  }
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin'), allowed = env.SITES.split(',').includes(origin), group = new URL(request.url).pathname.slice(1);
    const headers = { Vary: 'Origin', 'Cache-Control': 'no-store', ...(allowed && { 'Access-Control-Allow-Origin': origin }) }, no = (status, error) => Response.json({ error }, { status, headers });
    if (group === '') return new Response('The live trains helper is running. The subway map can use it now.', { headers });   // what one sees on opening its address: a sign that all went well
    if (!Object.hasOwn(FEEDS, group)) return no(404, 'Live trains are at /subway and /rail'); if (request.method !== 'GET') return no(405, 'Only GET'); if (!allowed) return no(403, 'This helper only serves the subway map');
    const body = await env.TRAINS.get(env.TRAINS.idFromName('new-york')).get(group); return body ? new Response(body, { headers: { ...headers, 'Content-Type': 'application/octet-stream' } }) : no(503, 'No live trains right now');
  },
};
