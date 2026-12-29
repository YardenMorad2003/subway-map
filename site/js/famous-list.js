// The famous buildings that famous.js draws in detail when the camera comes near.
//
// name: as in data/icons.json, if it stands there. file: the module famous-<file>.js, and draw: its function that draws this one, if it isn't called like the file. x, y: its middle on the map, m; turn: how far its own x axis points north of east, in degrees; r: how far it reaches from there.
// cut: the detail replaces the simple walls up to this height (m); above it the simple ones stay. Whatever build() draws must close up with them there.
// tops: roofs of the simple building that begin above this height (m) stay, too; upright walls don't.
// bins: houses of the city's own shapes (data/d/) whose walls step aside for it, each as its first corner [x, y] in metres.
// quiet: [x0, y0, x1, y1] in the building's own axes: shop signs and the words of lettering.js in there are left out, because they would hang in a portico or say what the detail says in stone.
// takes: boxes [x0, y0, z0, x1, y1, z1] in the building's own axes, for a house of which only one side is drawn in detail: walls outside of them stay.
// bare: what must go whatever it is and however high: roofs too: true for all of them, or boxes [x0, y0, z0, x1, y1, z1] in the building's own axes.
export const FAMOUS = [
  { name: 'Flatiron Building', file: 'flatiron', x: -3352.9, y: 1230.1, turn: -29.24, r: 34, cut: 87.15 },
  { name: 'Grand Central Terminal', file: 'midtown', draw: 'grandCentral', x: -2301.1, y: 2523.8, turn: -29.24, r: 62, bare: [[-14, -50, 37, 14, -20, 60]] },
  { name: 'Chrysler Building', file: 'midtown', draw: 'chrysler', x: -2141.2, y: 2401.2, turn: -29.24, r: 46, cut: 100.65 },
  { name: 'Helmsley Building', file: 'midtown', draw: 'helmsleyOpen', x: -2205.2, y: 2709.5, turn: -29.24, r: 62, cut: 62.1, bare: [[-18.5, 23.5, 20, 31, 31, 24]] },
  { name: 'Chanin Building', file: 'midtown', draw: 'chanin', x: -2256.1, y: 2360.7, turn: -29.24, r: 42, cut: 55.15 },
  { name: 'New York Public Library', file: 'fifth', draw: 'library', x: -2720, y: 2576, turn: -29.24, r: 86, cut: 35.38, tops: 23.05, bins: [[-2689.5, 2572]] },
  { name: 'Empire State Building', file: 'fifth', draw: 'empireState', x: -3021.1, y: 2052.8, turn: -29.24, r: 84, cut: 80.8 },
  { name: 'Metropolitan Life Tower', file: 'fifth', draw: 'metLife', x: -3155.8, y: 1252.2, turn: -29.24, r: 24, cut: 132 },
  { name: 'New York Life Building', file: 'fifth', draw: 'newYorkLife', x: -3006, y: 1416.4, turn: -29.24, r: 74, cut: 59.6 },
  { name: "St. Patrick's Cathedral", file: 'rockefeller', draw: 'stPatricks', x: -2200, y: 3159.8, turn: -29.24, r: 82, bare: true },
  { name: '30 Rockefeller Plaza', file: 'rockefeller', draw: 'thirtyRock', x: -2505.5, y: 3238.3, turn: -29.24, r: 90, cut: 45.2 },
  { name: 'Radio City Music Hall', file: 'rockefeller', draw: 'radioCity', x: -2526, y: 3331, turn: -29.24, r: 92, bins: [[-2541.3, 3322], [-2491.7, 3350.7]], quiet: [-32, -2, -4, 20] },
  { name: 'International Building (630 Fifth Avenue)', file: 'rockefeller', draw: 'international', x: -2331, y: 3220, turn: -29.24, r: 62, bins: [[-2297.2, 3204.2]], bare: [[1.5, -4.4, 33.2, 5.1, .8, 58.9], [1.2, 24.2, 32.4, 4.7, 29.6, 58.1], [9.4, 19.6, 28.7, 13, 24.4, 54.4], [10, 7.8, 19.2, 13.6, 17.8, 44.9]] },
  { name: "St. Bartholomew's Church", file: 'rockefeller', draw: 'stBarts', x: -1958.21, y: 3026.63, turn: -29.24, r: 47, bins: [[-1941.5, 2996.7]], bare: [[-36, -31, .3, 36, 31, 60]] },
  { name: 'La Maison Française', file: 'rockefeller', draw: 'maison', x: -2373.93, y: 3143.34, turn: -29.24, r: 42, bins: [[-2347.4, 3121.2]], quiet: [33, -8, 40, 6] },
  { name: 'British Empire Building', file: 'rockefeller', draw: 'british', x: -2354.56, y: 3177.95, turn: -29.24, r: 42, bins: [[-2327, 3150.7]], quiet: [33, -8, 40, 10] },
  { name: 'Trinity Church', file: 'rockefeller', draw: 'trinity', x: -5246.28, y: -2443.3, turn: -31.77, r: 48, bare: true },
  { name: 'Plaza Hotel', file: 'park', draw: 'plaza', x: -2067.7, y: 3828.9, turn: -29.24, r: 60, cut: 72, quiet: [40, -12, 49, 12] },
  { name: 'Metropolitan Museum of Art', file: 'park', draw: 'met', x: -1115, y: 5486, turn: -29.24, r: 165, cut: 26.1, takes: [[51, -170, -1, 75, 170, 99], [20.2, 144.5, -1, 51, 160, 99], [21.3, -170, -1, 51, -157, 99]], bare: [[54.2, -60, -1, 75, 60, 99]], quiet: [95, -70, 110, -40] },
  { name: 'Guggenheim Museum', file: 'park', draw: 'guggenheim', x: -758.6, y: 5885.6, turn: -29.24, r: 45, quiet: [15, -20, 30, -5] },
  { name: 'The Dakota', file: 'park', draw: 'dakota', x: -2209.7, y: 5195.5, turn: -29.24, r: 48 },
  { name: 'Carnegie Hall', file: 'park', draw: 'carnegie', x: -2526, y: 3898, turn: -29.24, r: 50, bins: [[-2532.1, 3925.1]], bare: [[-19, -23.5, 35.5, 15.2, 21, 37], [-10.5, -38, 58, -4, -31, 59]] },
  { name: 'Woolworth Building', file: 'downtown', draw: 'woolworth', x: -4928.3, y: -1947.6, turn: -31.07, r: 40, cut: 60 },
  { name: 'New York City Hall', file: 'downtown', draw: 'cityHall', x: -4730.41, y: -1915.6, turn: -33.5, r: 40, bins: [[-4729.2, -1916.8]] },
  { name: 'New York Stock Exchange', file: 'downtown', draw: 'stockExchange', x: -5170, y: -2565, turn: -26.07, r: 40, bins: [[-5186.6, -2558.7]] },
  { name: 'Federal Hall', file: 'downtown', draw: 'federalHall', x: -5089.77, y: -2516.85, turn: -36.42, r: 34 },
  { name: 'U.S. Custom House', file: 'downtown', draw: 'customHouse', x: -5384.5, y: -2880, turn: -0.8, r: 62, bins: [[-5356.2, -2905.5]] },
  { name: 'Manhattan Municipal Building', file: 'downtown', draw: 'municipal', x: -4531.4, y: -1891.8, turn: -35.4, r: 68, cut: 25.95 },
  { name: 'Brooklyn Borough Hall', file: 'brooklyn', draw: 'boroughHall', x: -3404.34, y: -4135.37, turn: -4, r: 38, bins: [[-3407, -4134.2]], bare: [[-30, -30, 42, 30, 30, 43]] },
  { name: 'Barclays Center', file: 'brooklyn', draw: 'barclays', x: -2136.2, y: -5265.1, turn: -15.15, r: 118, quiet: [-75, 50, -55, 70] },
  { name: 'Williamsburgh Savings Bank Tower', file: 'brooklyn', draw: 'savingsBank', x: -2341.2, y: -4939.5, turn: 6.28, r: 36, cut: 26.75 },
  { name: 'Statue of Liberty', file: 'brooklyn', draw: 'libertyPedestal', x: -7989.9, y: -4524.2, turn: 32.7, r: 66, cut: 47 },
  { name: 'Seagram Building', file: 'brooklyn', draw: 'seagram', x: -1858.9, y: 3153.4, turn: -28.66, r: 66, cut: 147 },
  { name: 'Lever House', file: 'brooklyn', draw: 'leverHouse', x: -1935.5, y: 3287.1, turn: -29.03, r: 44, quiet: [24, 0, 34, 16] },
  { name: 'Apollo Theater', file: 'uptown', draw: 'apollo', x: 11.5, y: 8901.7, turn: -29.24, r: 44, takes: [[-14.3, -41.5, -1, 1.8, -36.6, 99]] },
  { name: 'The Ansonia', file: 'uptown', draw: 'ansonia', x: -2716.7, y: 5568.5, turn: -29.24, r: 52, cut: 9.3 },
  { name: 'Cathedral of St. John the Divine', file: 'uptown', draw: 'stJohn', x: -983.4, y: 8196, turn: -29.24, r: 100, takes: [[-89.5, -38, -1, -85.4, 20, 99]] },
  { name: 'James A. Farley Building (Moynihan Train Hall)', file: 'uptown', draw: 'farley', x: -3876.4, y: 2391.8, turn: -29.24, r: 135, takes: [[112.6, -59.6, -1, 128, 60, 99]], quiet: [112, -60, 130, 60] },
  { name: 'New York County Courthouse', file: 'uptown', draw: 'countyCourt', x: -4354.3, y: -1741.4, turn: -15.67, r: 72, takes: [[-63.5, -25.5, -1, -38.2, 20.7, 99]], quiet: [-64, -25, -38, 20] },
  { name: 'Tweed Courthouse', file: 'uptown', draw: 'tweed', x: -4694.3, y: -1847.3, turn: -119.24, r: 62, takes: [[-39, -10, -1, -27.3, 10.2, 99]], quiet: [-39, -10, -27, 10] },
  { name: 'Low Library', file: 'uptown', draw: 'low', x: -1000, y: 8687.3, turn: 60.76, r: 60, takes: [[-43.5, -20.6, -1, -29.3, 20.6, 99]], quiet: [-43.5, -20, -29, 20] },
  { name: 'Brooklyn Museum', file: 'uptown', draw: 'brooklynMuseum', x: -1160, y: -6558.4, turn: -105.14, r: 110, takes: [[-53.8, -24.2, -1, -45.9, 7, 99]] },
  { name: 'New-York Historical Society', file: 'uptown', draw: 'historical', x: -2050, y: 5475.9, turn: 150.76, r: 50, takes: [[-29.6, -14.2, -1, -26.9, 14.2, 99]] },
  { name: 'Metropolitan Opera House', file: 'uptown', draw: 'opera', x: -2932.2, y: 4755, turn: -29.24, r: 90, takes: [[67.6, -21.6, -1, 69.6, 31.8, 99]] },
  { name: 'Bowery Savings Bank (Capitale)', file: 'uptown', draw: 'bowerySavings', x: -3818.8, y: -1236.2, turn: 163.06, r: 45, cut: 15.6, takes: [[-34.5, -11.2, -1, -31, 4.8, 99]], quiet: [-35, -11, -31, 4.5] },
  { name: 'Gould Memorial Library', file: 'uptown', draw: 'gould', x: 3051.2, y: 14293.3, turn: 154.06, r: 45, takes: [[-29.5, -10, -1, -23.5, 8.3, 99]] },
  { name: "Macy's Herald Square", file: 'uptown', draw: 'macys', x: -3300.6, y: 2311.6, turn: -29.24, r: 125, cut: 10.8 },
  { name: 'Federal Reserve Bank of New York', file: 'uptown', draw: 'fed', x: -4948.6, y: -2401.9, turn: -29.24, r: 80, cut: 13.9 },
  { name: 'Cooper Union Foundation Building', file: 'uptown', draw: 'cooperUnion', x: -3422.4, y: -66.7, turn: -29.24, r: 40, cut: 10.2 },
  { name: 'Saks Fifth Avenue', file: 'uptown', draw: 'saks', x: -2276.3, y: 3112.3, turn: -29.24, r: 48, cut: 10.6 },
  { name: 'Tiffany & Co.', file: 'uptown', draw: 'tiffany', x: -2008.9, y: 3620.4, turn: -29.24, r: 28, cut: 10.4 },
  { name: "Bloomingdale's, 59th Street", file: 'uptown', draw: 'bloomingdales', x: -1451.3, y: 3577.2, turn: -29.24, r: 75, cut: 10 },
  { name: 'Temple Emanu-El', file: 'uptown', draw: 'emanuEl', x: -1651.6, y: 4224.1, turn: -29.24, r: 50, takes: [[-39.6, -17.4, -1, -38.3, 4.5, 99]] },
  { name: 'Madison Square Garden', file: 'brooklyn', draw: 'garden', x: -3666.3, y: 2276.5, turn: -29.24, r: 100, cut: 44.02 },
];

/** The walls of a square that front-places.js may put awnings, stoops and scaffolds on (14 numbers each, see city() in shapes.js): not those of famous buildings. */
export function spared(walls, cell) {
  const [i, j] = cell.split('_').map(Number), bins = FAMOUS.flatMap(p => p.bins || []).filter(([x, y]) => Math.floor(x / 2000) === i && Math.floor(y / 2000) === j).map(([x, y]) => [Math.round(x - i * 2000), -Math.round(y - j * 2000)]); if (!bins.length) return walls;
  const out = []; for (let k = 0; k < walls.length; k += 14) if (!bins.some(([x, y]) => Math.abs(walls[k + 8] - x) < 2 && Math.abs(walls[k + 9] - y) < 2)) out.push(...walls.subarray(k, k + 14)); return new Float32Array(out);
}

/** Does a sign at (x, y) hang where a famous building wants none? */
export const hushed = (x, y) => FAMOUS.some(p => { const q = p.quiet; if (!q || Math.abs(x - p.x) + Math.abs(y - p.y) > 2 * p.r) return false; const a = p.turn * Math.PI / 180, dx = x - p.x, dy = y - p.y, u = dx * Math.cos(a) + dy * Math.sin(a), v = dy * Math.cos(a) - dx * Math.sin(a); return u > q[0] && v > q[1] && u < q[2] && v < q[3]; });
