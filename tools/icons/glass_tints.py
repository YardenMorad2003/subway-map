"""Glass towers, each in its own tint (job 240).

Most drawn towers of glass had a blue-grey or navy glass, so that from the air four of them side by side looked like one. `tinted()` runs last in build.py and gives every
building whose walls are mostly glass a tint of its own: grey, green, blue-grey, silver, teal, bronze, and only a few blue. The darkness of each wall stays as it was drawn.
Towers of black glass on a black wall, which showed no floors, get a paler line at every floor.

MADE UP: which tower gets which tint (by chance from its name). KNOWN lists the few that are set from memory; glass that was drawn green or bronze before is left alone.
"""
import re, zlib, numpy as np
from kit import STYLES

TINTS = dict(grey=(1., 1.02, 1.04), green=(.70, 1.10, .92), bluegrey=(.80, 1., 1.20), silver=(1., 1.03, 1.07), teal=(.66, 1.08, 1.12), bronze=(1.32, .96, .66), blue=(.62, .95, 1.45), black=(1., 1., 1.02))
SHARE = [('grey', 28), ('green', 20), ('bluegrey', 18), ('silver', 12), ('teal', 9), ('bronze', 7), ('blue', 6)]
# from memory, not looked up
KNOWN = {'3 Times Square (Reuters Building)': 'silver', '5 Times Square': 'grey', 'One World Trade Center': 'bluegrey', '7 World Trade Center': 'silver', '4 World Trade Center': 'silver', '3 World Trade Center': 'bluegrey', 'Bank of America Tower': 'silver', 'One Vanderbilt': 'silver',
         'Solow Building': 'black', 'Metropolitan Tower': 'black', '53 West 53': 'black', 'One Astor Plaza': 'black', 'One Liberty Plaza': 'black', '140 Broadway': 'black', 'Trump Tower': 'bronze',
         '4 Times Square': 'green', 'Times Square Tower (7 Times Square)': 'bluegrey', '1540 Broadway (Bertelsmann Building)': 'green', '1585 Broadway (Morgan Stanley)': 'teal', 'One57': 'blue',
         'Central Park Tower': 'silver', 'Deutsche Bank Center': 'grey', '200 West Street': 'grey', 'Goldman Sachs Tower (30 Hudson Street)': 'teal', 'Bloomberg Tower': 'grey', 'Hearst Tower': 'grey',
         '30 Hudson Yards': 'grey', '10 Hudson Yards': 'grey', '15 Hudson Yards': 'silver', 'One Manhattan West': 'bluegrey', 'Two Manhattan West': 'bluegrey', 'The Spiral (66 Hudson Boulevard)': 'grey',
         'One Penn Plaza': 'grey', 'One Court Square': 'green', '8 Spruce Street': 'silver', '1717 Broadway': 'blue', '425 Park Avenue': 'grey', 'One Manhattan Square': 'bluegrey', 'Jersey City Urby': 'grey', '99 Hudson Street': 'bluegrey'}
LUM = np.array([.2126, .7152, .0722])


def glassy(r): return r[2] != 3 and (r[5] - r[4]) * (r[7] - r[6]) >= .4


def kind(g):
    """What a glass colour (linear) looks like now."""
    r, gg, b = np.maximum(g, 1e-5); m = max(r, gg, b)
    if m < .008: return 'black'
    if b > 1.22 * r and b >= gg: return 'blue'
    if gg > 1.12 * r and gg > 1.02 * b: return 'green'
    if r > 1.12 * b: return 'bronze'
    return 'grey'


def choice(name):
    name = re.sub(r' \(\d+\)$', '', name)
    if name in KNOWN: return KNOWN[name], 1.
    h = zlib.crc32(name.encode()); at = h % 100
    for t, n in SHARE:
        if at < n: return t, (.7, 1., 1.4)[(h >> 8) % 3]
        at -= n


def toned(row, tint, by, lined):
    r = list(row); g = np.array(r[16:19], float); l = float(g @ LUM)
    if tint == 'black': return r
    l = min(max(l, .014), .08) * by * (1.8 if tint == 'silver' else 1.); new = np.array(TINTS[tint]); new = new / (new @ LUM) * l
    r[16:19] = [round(float(v), 4) for v in 1. * new + 0. * g / max(float(g @ LUM), 1e-5) * l]
    if lined:   # black glass on a black wall: a paler line at every floor, as the edge of each floor shows through real glass
        r[6], r[7] = max(r[6], .07), min(r[7], .95); line = np.maximum(np.array(r[8:11], float), np.array(r[16:19]) * 1.9 + .012); r[8:11] = [round(float(v), 4) for v in line]; r[12:15] = [round(float(v), 4) for v in np.maximum(np.array(r[12:15], float), line * .9)]
    return r


def tinted(all_, least=45.):
    rows, made, count = {}, 0, {}
    for b in all_:
        area = {}; high = 0.
        for s, p in b.faces:
            s = int(s); high = max(high, float(p[:, 2].max()))
            if not s or len(p) < 3: continue
            n = np.linalg.norm(np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0)); area[s] = area.get(s, 0.) + n
        walls = {s: a for s, a in area.items() if STYLES[s][2] != 3}
        if high < least or not walls: continue
        main = max(walls, key=walls.get); row = STYLES[main]
        if not glassy(row) or (row[5] - row[4]) * (row[7] - row[6]) < .5: continue
        was = kind(np.array(row[16:19], float))
        name = re.sub(r' \(\d+\)$', '', b.name)
        if was in ('green', 'bronze') and name not in KNOWN: continue   # drawn so on purpose
        tint, by = choice(b.name); dark = max(row[8:11]) < .03 and max(row[16:19]) < .03 and row[7] - row[6] > .9
        if tint == 'black' and not dark: continue
        to = {}
        for s in walls:
            if not glassy(STYLES[s]): continue
            key = (s, tint, by, dark)
            if key not in rows:
                new = toned(STYLES[s], 'grey', 1., True) if tint == 'black' else toned(STYLES[s], tint, by, dark)
                if new == list(STYLES[s]): rows[key] = s
                else: rows[key] = len(STYLES); STYLES.append(new); made += 1; assert len(STYLES) < 65536
            to[s] = rows[key]
        b.faces = [(to.get(int(s), s), p) for s, p in b.faces]; count[tint] = count.get(tint, 0) + 1
    print('glass_tints:', sum(count.values()), 'glass towers,', made, 'new rows', dict(sorted(count.items())))
