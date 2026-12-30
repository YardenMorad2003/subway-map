// Stations with a platform in the middle, between the tracks, instead of one on each outer side.
//
// The map's lines have their tracks 4 m apart everywhere, which leaves no room for a platform. So at these stations the tracks swell apart, as they really do: trains
// (railway.js), tracks, girders and columns (viaduct.js) all ask `swell()` how far, and get the same answer. On a line of four tracks the two outer ones move out and
// each side gets an island between its local and its express track, as at the express stops of the Brighton or the Flushing line.
// Which stations: LIST below, written from memory of the stations, only those above ground or in the open; not measured, and surely not complete. The width of the
// platforms and the length of the swelling are made up.
import { laneAt } from './network.js';

const RAMP = 55;   // metres over which the tracks part before a platform and join after it
// name, and the letters of its lines (any of them), or the start of the station's id for the railroads
const LIST = [['Queensboro Plaza', '7NW'], ['Coney Island-Stillwell Av', 'DFNQ'], ['Broadway Junction', 'JZL'], ['Astoria-Ditmars Blvd', 'NW'], ['Astoria Blvd', 'NW'], ['Mets-Willets Point', '7'], ['Junction Blvd', '7'], ['61 St-Woodside', '7'], ['74 St-Broadway', '7'],
  ['Myrtle Av', 'JMZ'], ['Myrtle-Wyckoff Avs', 'M'], ['Middle Village-Metropolitan Av', 'M'], ['Fresh Pond Rd', 'M'], ['Knickerbocker Av', 'M'], ['Central Av', 'M'], ['Canarsie-Rockaway Pkwy', 'L'], ['Atlantic Av', 'L'], ['Alabama Av', 'JZ'], ['Van Siclen Av', 'JZ'], ['Cleveland St', 'J'], ['Norwood Av', 'JZ'], ['Crescent St', 'JZ'],
  ['E 180 St', '25'], ['Gun Hill Rd', '25'], ['Wakefield-241 St', '2'], ['Woodlawn', '4'], ['Burnside Av', '4'], ['Bedford Park Blvd-Lehman College', '4'], ['Pelham Bay Park', '6'], ['Parkchester', '6'], ['Eastchester-Dyre Av', '5'],
  ['Kings Hwy', 'FBQ'], ['18 Av', 'F'], ['Bay Pkwy', 'D'], ['62 St', 'D'], ['Newkirk Plaza', 'BQ'], ['Sheepshead Bay', 'BQ'], ['Brighton Beach', 'BQ'], ['Ocean Pkwy', 'Q'], ['Prospect Park', 'BQS'], ['Far Rockaway-Mott Av', 'A'], ['Rockaway Park-Beach 116 St', 'AS'],
  ['St George', 'SIR'], ['Tottenville', 'SIR'], ['Harlem-125 St', 'MN'], ['Jamaica', 'LI'], ['Woodside', 'LI'], ['Secaucus Junction', 'NJ'], ['Newark Penn Station', 'NJ'], ['Newark Penn Station', 'AM'], ['Newark Penn Station', 'PA'], ['Journal Square', 'PA'], ['Hoboken', 'NJ'], ['Hoboken', 'PA']];

const RAILS = new Set(['LI', 'MN', 'NJ', 'AM', 'PA']);
const ease = e => e <= 0 ? 1 : e >= RAMP ? 0 : 1 - (e / RAMP) ** 2 * (3 - 2 * e / RAMP);
/** Mark the stations of LIST: `island` is { B: how far the tracks move out, T: only tracks further from the middle than this move, half: half the platform's length }. */
export function islands(net) {
  if (net.islanded) return; net.islanded = true; const longest = new Map(); for (const p of net.patterns) for (const i of p.stops) longest.set(i, Math.max(longest.get(i) || 0, p.length));
  for (const s of net.stations) {
    if (!(s.h > -.3)) continue; const lines = s.routes || []; if (!LIST.some(([name, of]) => name === s.name && lines.some(l => RAILS.has(of) ? l.startsWith(of) && l.length > 2 : of === 'SIR' ? l === 'SI' : l.length === 1 && of.includes(l)))) continue;
    s.island = { B: 3.4, T: 0, half: Math.min(210, (longest.get(s.i) || 150) + 4) / 2 };
  }
  for (const p of net.patterns) p.stops.forEach((i, k) => { const s = net.stations[i]; if (s.island && Math.abs(laneAt(p, p.pos[k])) > 4) Object.assign(s.island, { B: 4, T: 4 }); });   // four tracks: an island on each side
  for (const s of net.stations) if (s.island && s.name === 'Harlem-125 St') Object.assign(s.island, { B: 4, T: 4 });   // four tracks on the viaduct (network.js), though our trains use the two in the middle
  for (const p of net.patterns) p.isles = p.stops.map((i, k) => net.stations[i].island && { pos: p.pos[k], ...net.stations[i].island, of: net.stations[i].island }).filter(Boolean);
}
/** How far the track of a train on pattern p, d metres along, lies further out than `lane` says. */
export function swell(p, d, lane) {
  if (!p.isles?.length) return 0; for (const v of p.isles) { const e = Math.abs(d - v.pos) - v.half; if (e < RAMP) return Math.abs(lane) > v.of.T ? Math.sign(lane) * v.of.B * ease(e) : 0; } return 0;
}
/** The same for a place s metres along a line whose island station has its middle at `mid`: how far an offset `off` from the middle line moves. */
export const moved = (island, off, s, mid) => Math.abs(off) > island.T + 1e-6 ? off + Math.sign(off) * island.B * ease(Math.abs(s - mid) - island.half) : off;
/** Whether the platform is on the left of a train on this lane at such a station. */
export const leftSide = (island, lane) => Math.abs(lane) > island.T;
/** The platforms of such a station as [middle, half width], in metres from the middle line. */
export const rows = island => island.T ? [[-6, island.B / 2 + .38], [6, island.B / 2 + .38]] : [[0, island.B + .38]];
export { RAMP };
