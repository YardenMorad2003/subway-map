// How the city's houses differ: a table of building styles, each with its own bays, windows, ornament and paint.
//
// Which building has which style comes from the city's records (tools/windows): its list of historic buildings, or else the year, the use and the size. What a style looks like is drawn from general knowledge of such houses: no window here was copied from the real one.
// The shader in facade.js reads this table from a texture, front-places.js from here, so that stoops and air conditioners sit at the right windows. After a change to the names or their order run tools/windows/styles.py again.

// Kinds of sash: two that slide, with 1, 2 or 6 panes in each; many small panes over a large one; casements; a steel grid; two side by side; a wide pane between narrow ones, as in Chicago; a ribbon; tall ones with 9 panes; bars across only; a picture window; one fixed pane.
const [ONE, TWO, SIX, OVER, CASEMENT, STEEL, SLIDE, CHICAGO, RIBBON, NINE, ACROSS, PICTURE, FIXED] = Array.from({ length: 13 }, (_, i) => i);
/** How the windows of a floor follow each other: all alike; in pairs; in threes between piers; narrow ones for bathrooms among wide ones; wider at both ends; wide and narrow in turns; wider in the middle; round the corners. */
export const [EVEN, PAIRS, THREES, MIXED, ENDS, TURNS, CENTRE, CORNERS] = Array.from({ length: 8 }, (_, i) => i);
/** What is over a window: nothing; a flat stone; a small ledge; a wedge with a keystone; bricks on end; boards; boards and shutters; a hood on brackets; stone all round; rough stone. */
export const [BARE, FLAT, LEDGE, KEY, SOLDIERS, BOARDS, SHUTTERS, HOOD, FRAMED, ROUGH] = Array.from({ length: 10 }, (_, i) => i);
// The top of the wall: a coping; a metal cornice on brackets; one of stone; a parapet with a pattern in the brick; a small wooden one; a thin metal edge.
const [COPING, BRACKETS, STONE, PARAPET, WOODEN, EDGE] = Array.from({ length: 6 }, (_, i) => i);
const BASE = 1, TOP = 2, SILLS = 4, SLABS = 8;                         // courses of stone: over the lowest floors, under the top one, at every sill; the edge of every floor
const [OLD, DARK, WHITE, METAL, BRONZE, GREEN, CREAM] = [0, 1, 2, 3, 4, 5, 6];   // paint of the frames; OLD is a mix
const [USUAL, SAME, PALE, BROWN] = [0, 1, 2, 3];                                // what sills, lintels and courses are made of
export const LOW = .14, ROUND = 1, POINTED = 2;                        // arches: a low one, by so many metres; a half circle; a pointed one
export const [ALL, UPPERMOST, PARLOUR, EDGES] = [0, 1, 2, 3];                      // which floors have them: all; the top one; the first and the top one; the top one and the last of the stone base

const plain = { bay: 2.7, floor: 3.1, deep: .2, pane: [.29, .71, .28, .80], sash: ONE, rhythm: EVEN, by: 0, arch: 0, where: ALL, over: FLAT, sill: .07, quoins: 0, courses: 0, frame: OLD, panel: 1, pier: 0, crown: COPING, attic: 0, stone: 0, balcony: 0, escape: 0, trim: USUAL, glass: 0, rough: 0, low: 0 };
/** An entry with two values, as [KEY, FLAT], has the second on some of the houses. `stone`: floors of stone at the foot, -1: more of them the taller the house. `low`: a row house without a high stoop. `escape`: how many have a fire escape on the front. */
const list = [
  // 0: apartments and lofts of brick
  [0, 'old tenement', { bay: 1.88, floor: 3.05, pane: [.25, .75, .19, .80], sash: [TWO, ONE], over: [HOOD, LEDGE, KEY], sill: .10, crown: BRACKETS, escape: .92, deep: .22 }],
  [0, 'tenement with arches', { bay: 2.0, floor: 3.15, pane: [.23, .77, .18, .82], arch: ROUND, where: UPPERMOST, over: ROUGH, courses: SILLS, crown: BRACKETS, escape: .88, deep: .26, trim: [BROWN, USUAL] }],
  [0, 'new law tenement', { bay: 2.35, floor: 2.95, pane: [.28, .72, .19, .82], rhythm: MIXED, by: .06, over: [KEY, FLAT, FRAMED], courses: BASE + TOP, quoins: .3, crown: BRACKETS, stone: 1, escape: .88, trim: PALE }],
  [0, 'grand apartment house', { bay: 2.55, floor: 3.25, pane: [.25, .75, .19, .83], rhythm: PAIRS, by: .13, arch: ROUND, where: EDGES, over: [FRAMED, KEY], courses: BASE + TOP, quoins: .85, crown: STONE, stone: -1, trim: PALE, deep: .28, balcony: 1, frame: CREAM }],
  [0, 'Georgian apartment house', { bay: 2.95, floor: 3.1, pane: [.30, .70, .22, .81], sash: SIX, over: [KEY, SOLDIERS], courses: BASE + TOP, quoins: .3, crown: [STONE, PARAPET], stone: -1, trim: PALE, frame: CREAM }],
  [0, 'six storeys, 1920s', { bay: 2.45, floor: 2.95, pane: [.28, .72, .24, .81], sash: [SIX, ONE], rhythm: MIXED, by: .12, over: [SOLDIERS, FLAT, BARE], crown: PARAPET, stone: 1, escape: .8, courses: BASE }],
  [0, 'Tudor apartment house', { bay: 2.8, floor: 2.95, pane: [.20, .80, .28, .81], sash: CASEMENT, rhythm: TURNS, by: .12, over: [FLAT, FRAMED], quoins: .7, crown: PARAPET, stone: 1, frame: DARK, trim: PALE }],
  [0, 'Art Deco apartment house', { bay: 2.9, floor: 2.9, pane: [.17, .83, .29, .82], sash: [CASEMENT, PICTURE], rhythm: CORNERS, by: .1, over: BARE, sill: .04, panel: .58, pier: .07, crown: PARAPET, stone: 1, frame: [DARK, METAL], trim: PALE }],
  [0, 'garden apartments', { bay: 3.05, floor: 2.75, pane: [.24, .76, .30, .80], sash: [SIX, ACROSS], rhythm: TURNS, by: .10, over: [SOLDIERS, FLAT], crown: COPING, frame: WHITE, deep: .12 }],
  [0, 'brick loft', { bay: 1.62, floor: 3.85, pane: [.09, .91, .19, .84], rhythm: THREES, by: .05, arch: LOW, where: ALL, over: [SOLDIERS, ROUGH], courses: BASE + TOP, crown: BRACKETS, stone: 1, deep: .34, pier: .16, panel: .86, escape: .3 }],
  [0, 'recent brick house', { bay: 3.5, floor: 2.9, pane: [.17, .83, .24, .83], sash: SLIDE, rhythm: ENDS, by: -.10, over: BARE, sill: .03, crown: EDGE, balcony: 2, frame: [BRONZE, WHITE, METAL], deep: .12 }],
  [0, 'school', { bay: 1.75, floor: 4.1, pane: [.07, .93, .22, .84], sash: NINE, rhythm: THREES, by: .04, over: FRAMED, courses: BASE + TOP, quoins: .8, crown: PARAPET, stone: 1, trim: PALE, frame: [WHITE, BRONZE], pier: .10 }],
  [0, 'plain brick', { bay: 2.65, floor: 2.95, pane: [.31, .69, .22, .81], sash: ONE, over: [FLAT, SOLDIERS], crown: COPING, escape: .4 }],
  // 1: row houses
  [1, 'Federal house', { bay: 2.0, floor: 2.9, pane: [.27, .73, .24, .79], sash: SIX, over: [FLAT, LEDGE], sill: .06, crown: WOODEN, attic: 1, deep: .16, frame: [CREAM, DARK], trim: [BROWN, PALE] }],
  [1, 'Greek Revival house', { bay: 2.1, floor: 3.25, pane: [.26, .74, .20, .81], sash: SIX, over: FLAT, sill: .07, crown: WOODEN, attic: 1, frame: [DARK, CREAM], trim: BROWN }],
  [1, 'Italianate house', { escape: .1, bay: 2.05, floor: 3.5, pane: [.25, .75, .16, .82], sash: TWO, arch: LOW, where: ALL, over: [HOOD, HOOD, FRAMED], sill: .14, crown: BRACKETS, deep: .28, frame: [DARK, OLD] }],
  [1, 'neo-Grec house', { escape: .1, bay: 2.0, floor: 3.35, pane: [.25, .75, .18, .80], sash: [ONE, TWO], over: [LEDGE, HOOD, FRAMED], sill: .13, crown: BRACKETS, deep: .26, frame: [DARK, OLD], courses: [0, BASE] }],
  [1, 'Romanesque house', { bay: 2.25, floor: 3.4, pane: [.17, .83, .18, .84], sash: [ONE, OVER], arch: ROUND, where: PARLOUR, over: ROUGH, courses: SILLS, crown: BRACKETS, deep: .32, rough: 1, trim: BROWN, frame: DARK }],
  [1, 'Queen Anne house', { bay: 2.15, floor: 3.2, pane: [.20, .80, .20, .81], sash: OVER, rhythm: TURNS, by: .08, arch: LOW, where: PARLOUR, over: ROUGH, courses: SILLS + TOP, crown: BRACKETS, frame: [DARK, GREEN], trim: BROWN }],
  [1, 'limestone house', { bay: 2.2, floor: 3.35, pane: [.22, .78, .17, .81], over: FRAMED, courses: BASE + TOP, crown: STONE, deep: .30, frame: [DARK, CREAM], trim: [SAME, PALE] }],
  [1, 'plain row house', { escape: .15, bay: 1.98, floor: 3.05, pane: [.28, .72, .24, .80], over: [FLAT, LEDGE, SOLDIERS], crown: BRACKETS, frame: OLD }],
  [1, 'two-family house, 1910s', { bay: 1.72, floor: 2.95, pane: [.13, .87, .25, .83], sash: [ONE, OVER], over: [FLAT, SOLDIERS], courses: SILLS, crown: [BRACKETS, PARAPET], trim: PALE, frame: [WHITE, OLD], deep: .18 }],
  [1, 'attached house, 1950s', { low: 1, bay: 2.95, floor: 2.75, pane: [.17, .83, .33, .81], sash: [PICTURE, SLIDE], rhythm: TURNS, by: .12, over: BARE, sill: .05, crown: EDGE, frame: [WHITE, METAL], deep: .09, trim: PALE }],
  [1, 'recent row house', { low: 1, bay: 2.8, floor: 2.9, pane: [.20, .80, .20, .82], sash: [SLIDE, FIXED], over: [SOLDIERS, BARE], sill: .04, crown: EDGE, frame: [BRONZE, WHITE], balcony: 1, deep: .12 }],
  [1, 'Tudor row house', { low: 1, bay: 2.5, floor: 2.85, pane: [.18, .82, .28, .80], sash: CASEMENT, rhythm: TURNS, by: .10, over: [SOLDIERS, FLAT], quoins: .5, crown: PARAPET, frame: DARK, trim: PALE }],
  // 2: stone
  [2, 'palazzo of offices', { bay: 1.95, floor: 3.75, pane: [.13, .87, .19, .85], rhythm: THREES, by: .07, arch: ROUND, where: EDGES, over: FLAT, courses: BASE + TOP, crown: STONE, stone: -1, deep: .32, pier: .16, panel: .86 }],
  [2, 'Beaux-Arts house', { bay: 2.35, floor: 3.8, pane: [.24, .76, .09, .82], sash: CASEMENT, arch: ROUND, where: EDGES, over: [FRAMED, KEY], courses: BASE + TOP, quoins: .9, crown: STONE, stone: -1, balcony: 1, deep: .32, attic: 1, frame: DARK, trim: SAME }],
  // Also the churches of tools/windows/churches.py. Tall windows with round heads, a whole hall high.
  [2, 'bank or temple', { bay: 3.9, floor: 6.2, pane: [.25, .75, .13, .86], sash: STEEL, arch: ROUND, where: ALL, over: FRAMED, courses: BASE + TOP, crown: STONE, stone: 1, deep: .5, pier: .30, frame: BRONZE, trim: SAME, attic: 2 }],
  [2, 'limestone apartment house', { bay: 2.65, floor: 3.2, pane: [.25, .75, .22, .81], sash: [SIX, ONE], rhythm: PAIRS, by: .12, over: BARE, sill: .05, courses: BASE + TOP, crown: PARAPET, stone: -1, frame: CREAM, trim: SAME }],
  [2, 'stepped tower', { bay: 2.05, floor: 3.6, pane: [.21, .79, .24, .82], over: BARE, sill: 0, panel: .46, pier: .16, crown: PARAPET, stone: -1, deep: .26, frame: BRONZE, trim: SAME }],
  [2, 'neo-Gothic', { bay: 1.75, floor: 3.6, pane: [.22, .78, .20, .83], sash: CASEMENT, rhythm: PAIRS, by: .08, arch: POINTED, where: EDGES, over: FRAMED, panel: .74, pier: .18, crown: PARAPET, stone: -1, deep: .32, frame: DARK, trim: PALE }],
  [2, 'Chicago windows', { bay: 4.9, floor: 3.8, pane: [.10, .90, .22, .83], sash: CHICAGO, over: FLAT, courses: SILLS, crown: STONE, stone: -1, deep: .30, pier: .10, panel: .90, frame: [GREEN, BRONZE] }],
  [2, 'modern stone', { bay: 2.0, floor: 3.7, pane: [.24, .76, .14, .86], sash: FIXED, over: BARE, sill: 0, crown: EDGE, deep: .5, frame: BRONZE, trim: SAME }],
  [2, 'plain stone', { bay: 2.3, floor: 3.5, pane: [.29, .71, .22, .81], over: [FLAT, LEDGE], courses: BASE, crown: [BRACKETS, PARAPET], deep: .28 }],
  // 3: glass
  [3, 'glass, 1950s', { bay: 1.45, floor: 3.75, pane: [.04, .96, .32, .97], sash: FIXED, over: BARE, panel: 1.25, crown: EDGE, deep: .05, frame: METAL }],
  [3, 'bronze and glass', { bay: 1.4, floor: 3.7, pane: [.06, .94, .16, .97], sash: FIXED, over: BARE, panel: .45, pier: .12, crown: EDGE, deep: .08, frame: BRONZE, glass: -.35 }],
  [3, 'bands of glass', { bay: 1.6, floor: 3.85, pane: [0, 1, .36, .98], sash: RIBBON, over: BARE, panel: .72, crown: EDGE, deep: .02, frame: METAL, glass: .2 }],
  [3, 'glass apartments', { bay: 1.75, floor: 3.15, pane: [.03, .97, .08, .95], sash: FIXED, over: BARE, panel: 1.6, courses: SLABS, crown: EDGE, balcony: 2, deep: .05, frame: METAL, glass: .1 }],
  [3, 'tall panes', { bay: 1.52, floor: 4.15, pane: [.02, .98, .05, .985], sash: FIXED, over: BARE, panel: .8, crown: EDGE, deep: .03, frame: METAL, glass: .3 }],
  // 4: after the war
  [4, 'towers in a park', { bay: 2.85, floor: 2.65, pane: [.27, .73, .31, .80], sash: [ONE, ACROSS], rhythm: MIXED, by: .13, over: BARE, sill: .04, crown: COPING, deep: .11, frame: [METAL, BRONZE] }],
  [4, 'white brick', { bay: 3.7, floor: 2.8, pane: [.13, .87, .34, .84], sash: [SLIDE, PICTURE], rhythm: TURNS, by: .14, over: BARE, sill: .04, crown: COPING, balcony: 2, deep: .12, frame: [METAL, BRONZE] }],
  [4, 'slab with balconies', { bay: 3.4, floor: 2.7, pane: [.14, .86, .34, .85], sash: SLIDE, rhythm: ENDS, by: -.12, over: BARE, sill: .03, courses: SLABS, crown: EDGE, balcony: 2, deep: .12, frame: METAL, trim: PALE }],
  [4, 'six storeys, 1950s', { bay: 3.15, floor: 2.8, pane: [.16, .84, .32, .81], sash: [CASEMENT, PICTURE, ACROSS], rhythm: MIXED, by: .06, over: BARE, sill: .06, crown: COPING, escape: .3, deep: .14, frame: [METAL, WHITE] }],
  [4, 'concrete grid', { bay: 1.8, floor: 2.8, pane: [.10, .90, .12, .90], sash: FIXED, over: BARE, sill: 0, crown: EDGE, deep: .60, frame: BRONZE, trim: SAME }],
  [4, 'ribbon windows', { bay: 1.55, floor: 3.6, pane: [0, 1, .36, .80], sash: RIBBON, over: BARE, sill: .05, crown: COPING, deep: .14, frame: [METAL, BRONZE], trim: PALE }],
  [4, 'recent apartments', { bay: 3.0, floor: 2.95, pane: [.12, .88, .16, .86], sash: [SLIDE, FIXED], rhythm: TURNS, by: .15, over: BARE, sill: 0, panel: .72, crown: EDGE, balcony: 2, deep: .14, frame: BRONZE }],
  // 5: houses with a garden
  [5, 'Victorian frame house', { bay: 2.45, floor: 3.0, pane: [.31, .69, .22, .82], sash: [TWO, OVER], over: BOARDS, deep: .10, frame: CREAM }],
  [5, 'Colonial house', { bay: 2.85, floor: 2.8, pane: [.33, .67, .28, .81], sash: SIX, over: SHUTTERS, deep: .10, frame: WHITE }],
  [5, 'Tudor house', { bay: 3.1, floor: 2.75, pane: [.22, .78, .32, .80], sash: CASEMENT, rhythm: TURNS, by: .10, over: FLAT, deep: .14, frame: DARK }],
  [5, 'bungalow', { bay: 2.95, floor: 2.7, pane: [.27, .73, .30, .80], sash: OVER, rhythm: TURNS, by: .08, over: BOARDS, deep: .10, frame: WHITE }],
  [5, 'ranch house', { bay: 3.7, floor: 2.7, pane: [.20, .80, .34, .81], sash: [PICTURE, SLIDE], rhythm: TURNS, by: .14, over: [BOARDS, SHUTTERS], deep: .09, frame: WHITE }],
  [5, 'recent house', { bay: 3.1, floor: 2.95, pane: [.27, .73, .22, .82], sash: [SLIDE, ONE], rhythm: CENTRE, by: .12, over: FRAMED, deep: .12, frame: WHITE, balcony: 1 }],
  [5, 'two-family house, 1950s', { bay: 3.3, floor: 2.75, pane: [.18, .82, .32, .81], sash: [SLIDE, PICTURE, ONE], rhythm: ENDS, by: -.08, over: [BARE, FLAT], sill: .05, deep: .09, frame: [WHITE, METAL] }],
  [5, 'wooden row house', { bay: 1.95, floor: 3.0, pane: [.27, .73, .20, .80], sash: [ONE, TWO], over: [BOARDS, LEDGE], crown: [WOODEN, BRACKETS], attic: 1, deep: .12, frame: [WHITE, CREAM], trim: PALE }],   // Union City, Jersey City
  // 6: works, garages, stores
  [6, 'daylight factory', { bay: 5.0, floor: 4.3, pane: [.06, .94, .27, .90], sash: STEEL, over: BARE, sill: .06, pier: .12, crown: PARAPET, deep: .22, frame: GREEN, courses: SLABS }],
  [6, 'brick mill', { bay: 2.7, floor: 4.0, pane: [.24, .76, .22, .80], sash: [NINE, STEEL], arch: LOW, where: ALL, over: SOLDIERS, crown: [PARAPET, BRACKETS], deep: .30, frame: [GREEN, DARK], pier: .10 }],
  [6, 'garage', { bay: 5.1, floor: 4.6, pane: [.14, .86, .46, .84], sash: STEEL, over: FLAT, crown: PARAPET, deep: .18, frame: GREEN }],
  [6, 'warehouse', { bay: 6.0, floor: 5.2, pane: [.16, .84, .62, .82], sash: RIBBON, over: BARE, sill: .03, crown: EDGE, deep: .12, frame: METAL }],
  // 7: cast iron
  [7, 'cast iron with arches', { bay: 1.72, floor: 4.15, pane: [.17, .83, .15, .87], sash: TWO, arch: ROUND, where: ALL, over: BARE, sill: .1, crown: BRACKETS, deep: .36, frame: [DARK, GREEN] }],
  [7, 'cast iron', { bay: 1.85, floor: 4.0, pane: [.15, .85, .16, .86], sash: [ONE, TWO], arch: [0, LOW], where: ALL, over: BARE, sill: .1, crown: BRACKETS, deep: .34, frame: [DARK, GREEN] }],
  [7, 'store and loft', { bay: 1.62, floor: 4.0, pane: [.09, .91, .18, .86], rhythm: THREES, by: .05, over: BARE, sill: .1, crown: BRACKETS, deep: .32, pier: .16, panel: .8, frame: [DARK, GREEN] }],
  // 8: panels
  [8, 'panels and ribbons', { bay: 1.5, floor: 3.75, pane: [0, 1, .38, .86], sash: RIBBON, over: BARE, sill: 0, crown: EDGE, deep: .09, frame: BRONZE, trim: SAME }],
  [8, 'panels with a grid', { bay: 2.5, floor: 3.6, pane: [.13, .87, .18, .86], sash: FIXED, over: BARE, sill: 0, crown: EDGE, deep: .34, frame: BRONZE, trim: SAME }],
  [8, 'panels, apartments', { bay: 2.7, floor: 3.05, pane: [.12, .88, .09, .90], sash: [FIXED, SLIDE], rhythm: TURNS, by: .16, over: BARE, sill: 0, panel: .6, crown: EDGE, balcony: 2, deep: .12, frame: [BRONZE, METAL], trim: SAME }],
];
/** Two choices in one number: the first, and the sixteenths say what the others are. */
const either = v => Array.isArray(v) ? v[0] + (v[1] + 1) / 16 + (v.length > 2 ? (v[2] + 1) / 256 : 0) : v, KEYS = ['bay', 'floor', 'deep', 'sash', ...['l', 'r', 'b', 't'], 'rhythm', 'by', 'arch', 'where', 'over', 'sill', 'quoins', 'courses', 'frame', 'panel', 'pier', 'crown', 'attic', 'stone', 'balcony', 'escape', 'trim', 'glass', 'rough', 'low'];
/** Every style: its kind of wall, name, and 28 numbers in the order of KEYS. */
export const STYLES = list.map(([kind, name, own]) => { const s = { ...plain, ...own }, [l, r, b, t] = s.pane; Object.assign(s, { l, r, b, t }); return { kind, name, arch: s.arch, numbers: KEYS.map(k => k === 'arch' && Array.isArray(s.arch) ? s.arch[1] : either(s[k])) }; });
/** Which style is the first of each kind; and how many there are of it. */
export const FIRST_OF = Array.from({ length: 9 }, (_, k) => STYLES.findIndex(s => s.kind === k)), MANY = FIRST_OF.map((_, k) => STYLES.filter(s => s.kind === k).length);
export const WIDE = KEYS.length / 4;   // texels
/** A style for a building without one, by its kind of wall, its height and its own number, 0 to 1. */
export function likely(kind, high, own) {
  const of = { 0: high < 20 ? [0, 2, 5, 8, 12] : [2, 4, 5, 7, 10], 1: [2, 3, 6, 7, 8, 9], 2: high > 60 ? [4, 6, 7] : [0, 3, 8], 3: high < 60 ? [3, 4, 2] : [0, 1, 2, 3, 4], 4: high > 24 ? [0, 1, 2, 6] : [3, 0, 5], 5: [0, 1, 2, 3, 3, 4, 5, 6], 6: [0, 1, 2, 3], 7: [0, 1, 2], 8: [0, 1, 2] }[kind]; return of ? of[Math.floor(own * of.length * .999)] : 0;
}

const { floor, min } = Math, fract = v => v - floor(v);
/** One of two or three choices, see either(); `a` is the building's own number for it. */
export const choice = (v, a) => { const b = floor(fract(v) * 16 + .001), c = floor(fract(v * 16) * 16 + .01); return c > 0 && a > .72 ? c - 1 : b > 0 && a > .45 ? b - 1 : floor(v); };
/** What style() in facade.js finds for a wall on a street. */
export function styleOf(kind, sub, seed) {
  const n = STYLES[FIRST_OF[kind] + min(sub, MANY[kind] - 1)].numbers, at = k => n[KEYS.indexOf(k)], a = fract(seed * 61.7);
  return { bay: at('bay') * (.92 + .16 * fract(seed * 3.7)), floor: at('floor') * (.95 + .10 * seed), pane: n.slice(4, 8), rhythm: at('rhythm'), by: at('by'), arch: at('arch'), where: at('where'), over: choice(at('over'), a), attic: at('attic'), balcony: at('balcony'), escape: at('escape'), low: at('low'), sash: choice(at('sash'), fract(seed * 23.3)), trim: choice(at('trim'), a), pier: at('pier'), stone: at('stone'), crown: choice(at('crown'), fract(seed * 31.1)), sill: at('sill'), courses: choice(at('courses'), fract(seed * 47.9)) };
}

/** Do the windows of a wall stand in groups? 0 one like the other, 1 two and two, 2 three and three, 3 one, two, one and so on: made up, by chance from house to house, for windows in brick or stone whose rhythm nobody looked up (-1 in the fourth column of the table, where the thick piers are, says that somebody did; -2 only that there are no balconies, -3 and -4 that they stand in pairs and threes, as far apart as the column of the thickness says). Only where whole groups fit without much stretching. See styled(). */
export function together(style, whim, long) {
  const [bay, , kind, every, x0, x1, y0, y1] = style, share = x1 - x0; if (every < -2) return -every - 2; if (every && every !== -2 || kind > 1 || style[11] >= .3 || style[21] <= .05 || bay < 1.7 || bay > 4.4 || share < .28 || share > .72 || y1 - y0 > .72 || share * bay > 2.7) return 0;
  for (const by of share > .5 ? whim < .22 ? [0] : [3] : whim < .26 ? [0] : whim < .56 ? [1] : whim < .82 ? [3, 1] : [2, 1]) { const m = by > 2 ? 4 : by + 1, n = Math.round(long / bay / m), f = long / (n * m * bay); if (!by || n > (m > 3 ? 0 : 1) && f > .84 && f < 1.19) return by; } return 0;
}
