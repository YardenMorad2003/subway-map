// The tide at the Battery, from the gauge of the National Oceanic and Atmospheric Administration (station 8518750). Asked for only while someone looks at the weather card. The water on the map stays where it is.
const BASE = 'https://api.tidesandcurrents.noaa.gov/api/prod/datagetter', FT = 3.28084, at = t => Date.parse(t.replace(' ', 'T') + 'Z') / 1000;
export class Tide {
  constructor() { this.level = this.next = null; this.asked = 0; }
  async refresh(now, get = fetch) {
    if (now - this.asked < 360) return; this.asked = now; const day = new Date((now - 43200) * 1000).toISOString().slice(0, 10).replace(/-/g, ''), ask = async o => { const r = await get(`${BASE}?${new URLSearchParams({ station: '8518750', datum: 'MSL', units: 'metric', time_zone: 'gmt', format: 'json', ...o })}`, { signal: AbortSignal.timeout(12000) }); if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); };
    await Promise.all([ask({ date: 'latest', product: 'water_level' }).then(v => { const d = v.data?.[0]; this.level = d && d.v !== '' && now - at(d.t) < 7200 ? { feet: +d.v * FT, at: at(d.t) } : null; }), ask({ begin_date: day, range: 60, product: 'predictions', interval: 'hilo' }).then(v => { this.next = (v.predictions || []).map(p => ({ at: at(p.t), high: p.type === 'H', feet: +p.v * FT })); })].map(p => p.catch(e => console.warn('The tide did not load', e.message))));
  }
  /** The next two turns of the tide after `now`. */
  turns(now) { return (this.next || []).filter(p => p.at > now).slice(0, 2); }
}
