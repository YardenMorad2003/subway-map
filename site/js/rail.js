// Metro-North, LIRR, PATH, NJ Transit and Amtrak. Their file (tools/build_rail.py) has the same form as the subway's, so the two are joined before anything is built from them.

/** Add the railroads to the subway's stations, tracks and timetable. */
export function join(net, table, rail) {
  const N = net.nodes.length / 3, S = net.stations.length, H = net.shapes.length, P = net.patterns.length, F = table.profiles.length, C = 1e5;
  for (const v of rail.nodes) net.nodes.push(v); net.bank = [...net.bank || [], ...(rail.bank || []).map(i => i + N)]; net.cut = [...net.cut || [], ...(rail.cut || []).map(i => i + N)];
  Object.assign(net.routes, rail.routes);
  for (const [id, name, x, y, h, complex, ...rest] of rail.stations) net.stations.push([id, name, x, y, h, C + complex, ...rest]);
  for (const [name, ids] of rail.shapes) net.shapes.push([name, ids.map(i => i + N)]);
  for (const [lanes, routes, ids] of rail.tracks) net.tracks.push([lanes, routes, ids.map(i => i + N)]);
  for (const [route, shape, dir, head, stops, ...rest] of rail.patterns) net.patterns.push([route, shape + H, dir, head, stops.map(i => i + S), ...rest]);
  for (const [p, gaps] of rail.profiles) table.profiles.push([p + P, gaps]);
  for (const [name, groups] of Object.entries(rail.services)) table.services[name] = groups.map(([k, starts]) => [k + F, starts]);
  table.dates = rail.dates;
}
/** Does this route belong to a railroad rather than the subway? */
export const isRail = route => /^(LI|MN|PA|NJ|AM)/.test(route);
