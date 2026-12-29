"""What stands on the roofs of the tallest towers: cooling fans in their pits, water tanks, window-washing cranes, dishes, masts and open steel. build.py calls crowned() at its end, crowns.txt says where.

crowns.txt has a row for each tower: name | x y of the top (map metres) and the turn of its axes (degrees) | things, all in metres in these axes:
  P z floor x,y x,y ...     a sunken roof: its edge at height z, its floor, its corners
  O z x,y x,y ...           a roof where the drawing has none
  X z x0,y0 x1,y1           a drawn box up to height z that is not there in truth and goes
  F d z x,y ...             fans d wide, in one housing; x,y>x,y*n is a row of n
  T d z x,y                 a wooden water tank up to the tip of its lid; G one of steel
  B z x0,y0,x1,y1           a machine house      C z x0,y0,x1,y1   a flat cooler
  K z x,y x,y               a crane for window washers: its foot and the tip of its arm
  D d z x,y                 a dish      M z x,y   a mast
  N r                       all within r metres of the middle is drawn: on_roofs.py's boxes there go
  L z w h x,y>x,y ...       open steel: bars w wide and h high, x,y>x,y+x,y*n is n of them, each so much further
Heights are above the street. One with + is above the roof under it, and a guess: those towers are younger than the laser scan of 2017.
Places and sizes were read by eye from the city's photos from above of 2016 and 2024, heights measured in the scan. The shapes and colours of cranes, tanks and housings are made up, and the way a crane points is that of the day of the photo.
"""
import json
import os
import sys
import zlib

import numpy as np
import shapely
import shapely.ops

import kit
from kit import circle, rect

HERE = os.path.dirname(os.path.abspath(__file__)); OWN = {}
COLOUR = dict(ring=(.46, .46, .44), case=(.40, .40, .385), vent=(.12, .122, .125), wall=(.30, .295, .28), house=(.33, .325, .31), wood=(.16, .11, .07), lid=(.27, .235, .19), legs=(.05, .05, .05), steel=(.30, .31, .32), white=(.62, .62, .60), dark=(.09, .09, .092))


def look(name):
    """Colours of its own after the parapets', so that phones leave out what is narrow (see drawn() in city-worker.js)."""
    if name not in OWN: OWN[name] = 'crown ' + name; kit.NAMES[OWN[name]] = len(kit.STYLES); c = COLOUR[name]; kit.STYLES.append([1, 1, 3, 0, 0, 0, 0, 0, *c, 0., *c, 0, *c, 0, 0, 0, 0, 0])   # the table may be too long for a moment here, thrifty() comes after
    return OWN[name]


def points(words):
    out = []
    for w in words:
        if '>' in w: a, b = w.split('>'); b, n = b.split('*'); a, b = (np.array([float(v) for v in t.split(',')]) for t in (a, b)); out += [a + (b - a) * k / max(int(n) - 1, 1) for k in range(int(n))]
        else: out.append(np.array([float(v) for v in w.split(',')]))
    return np.array(out)


def rows():
    for line in open(HERE + '/crowns.txt'):
        if line.strip() and line[0] != '#': name, at, things = line.strip().split(' | '); yield name, [float(v) for v in at.split()], [t.split() for t in things.split('; ')]


class Top:
    """The top of one tower; places in the axes of crowns.txt."""
    def __init__(self, b, at):
        a = np.radians(at[2]); self.b, self.turn, self.R, self.at = b, at[2], np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]), np.array(at[:2]) - (b.x, b.y); self.inv = b.R.T; self.levels()

    def own(self, p): """Points in these axes, in those of the building."""; return (np.atleast_2d(p) @ self.R + self.at) @ self.inv
    def levels(self): self.flat = [(k, float(p[0, 2]), shapely.Polygon((p[:, :2] - self.at) @ self.R.T).buffer(0)) for k, (s, p) in enumerate(self.b.faces) if len(p) > 2 and np.ptp(p[:, 2]) < .06 and p[0, 2] > 20]

    def under(self, x, y, most=1e9):
        """How high the roof is at a place."""
        c = shapely.Point(x, y); return max((z for _, z, g in self.flat if z < most and g.area > 5 and g.contains(c)), default=None)

    def up(self, word, low): return low + float(word[1:]) if word[0] == '+' else float(word)
    def prism(self, p, low, high, side, roof=None): self.b.prism(self.own(p), low, high, side, roof)
    def bar(self, a, b, w, name): (p, q), (za, zb) = self.own([a[:2], b[:2]]), (a[2], b[2]); self.b.beam((*p, za), (*q, zb), w, look(name))

    def pit(self, z, floor, corners):
        g = shapely.Polygon(corners); gone, add, over = set(), [], []
        for k, h, q in self.flat:
            if abs(h - z) > .35: continue
            part = shapely.intersection(q, g)
            if part.area < .5: continue
            gone.add(k); over.append(part.buffer(.02)); s = self.b.faces[k][0]
            for r in shapely.get_parts(shapely.difference(q, g)):
                if r.geom_type == 'Polygon' and r.area > .05: add += [(s, t, h) for t in ([r] if not r.interiors else shapely.get_parts(shapely.constrained_delaunay_triangles(r)))]
        if not over: return False
        hole = max(shapely.get_parts(shapely.simplify(shapely.union_all(over).buffer(-.02, join_style='mitre'), .05)), key=lambda v: v.area); hole = shapely.Polygon(hole.exterior); inside = hole.buffer(-.05); self.b.faces = [f for k, f in enumerate(self.b.faces) if k not in gone]
        for k, (s, p) in enumerate(self.b.faces):   # what stood on the roof there reaches down to its floor now
            low = np.abs(p[:, 2] - z) < .7
            if low.any() and p[:, 2].max() > z + .8 and all(inside.contains(shapely.Point(*c)) for c in (p[low, :2] - self.at) @ self.R.T): q = p.copy(); q[low, 2] = floor; self.b.faces[k] = (s, q)
        for s, t, h in add: c = np.array(t.exterior.coords)[:-1] @ self.R + self.at; self.b.faces.append((s, np.c_[c, np.full(len(c), h)]))
        c = np.array(shapely.orient_polygons(hole).exterior.coords)[:-1]
        for a, b in zip(c, np.roll(c, -1, 0)): p, q = self.own([b, a]); self.b.wall(p, q, floor, z, look('wall'))
        for t in ([hole] if hole.convex_hull.area < hole.area + .5 else shapely.get_parts(shapely.constrained_delaunay_triangles(hole))): self.b.flat(self.own(np.array(t.exterior.coords)[:-1]), floor, None)
        self.levels(); return True

    def fans(self, d, top, at):
        """A row of fans, or a block of them: a housing with its air coming in below, where they stand higher than the roof, and a ring around each."""
        low = [self.under(*p) for p in at]; low = [v for v in low if v is not None]
        if not low: return
        low = max(low); z = self.up(top, low); e = d / 2 + .3
        if z - low > 1.5:
            deck = z - .7; line = len(at) > 1 and np.linalg.matrix_rank(at - at[0], .3) == 1; v = at[-1] - at[0] if line else np.array([1., 0]); u = v / np.hypot(*v); n = np.array([-u[1], u[0]]); s, t = (at - at[0]) @ u, (at - at[0]) @ n
            box = np.array([at[0] + u * a + n * c for a, c in ((s.min() - e, t.min() - e), (s.max() + e, t.min() - e), (s.max() + e, t.max() + e), (s.min() - e, t.max() + e))])
            if deck - low > 3.3: half = low + (deck - low) * .5; self.prism(box, low, half, look('vent'), False); self.prism(box, half, deck, look('case'))
            else: self.prism(box, low, deck, look('case'))
        else: deck = min(low, z - .5); z = max(z, low + .55)
        for p in at: self.b.prism(self.own(circle(*p, d / 2, 12 if d > 5 else 8, 22.5)), deck, z, look('ring'), False)

    def tank(self, d, top, at, wood):
        for x, y in at:
            low = self.under(x, y)
            if low is None: continue
            z = self.up(top, low); r = d / 2; ring = circle(x, y, r, 10 if d > 5 else 8); cone = min(1.1, .22 * d, .6 * (z - low)); foot = max(low + min(2.2, .3 * (z - low)), z - cone - 1.1 * d - 1) if z - low > 2 else low   # where it hardly looks over the roof the rest of it stands below the edge
            if z - low < .3: continue
            self.prism(ring, foot, z - cone, look('wood' if wood else 'case'), False); lid, p, tip = look('lid' if wood else 'ring'), self.own(ring), (*self.own((x, y))[0], z); self.b.flat(p, z - cone, lid)   # phones leave out the slopes, which are narrow
            for a, b in zip(p, np.roll(p, -1, 0)): self.b.face([(*a, z - cone), (*b, z - cone), tip], lid)
            if foot - low > .4: self.prism(rect(x, y, r * 1.1, r * 1.1), low, foot, look('legs'), False)

    def crane(self, top, foot, tip):
        low = self.under(*foot)
        if low is None: return
        for _ in range(12):   # parked: its arm stays above the roof
            there = self.under(*tip)
            if there is not None and there > low - 1.5: break
            tip = foot + (tip - foot) * .9
        z = self.up(top, low); v = tip - foot; l = np.hypot(*v); u = v / l; n = np.array([-u[1], u[0]]); back = foot - u * min(3.2, .35 * l); square = lambda c, a, w: [c + u * i * a + n * j * w for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.prism(square(foot, 1.2, 1.2), low, z - .5, look('steel')); self.prism(square(back, .9, 1.), z - 1.1, z + .8, look('steel')); self.bar((*back, z), (*tip, z + .05 * l), (.8, .9), 'white'); a, c = tip + n * 2.1, tip - n * 2.1; self.bar((*a, z + .05 * l - .7), (*c, z + .05 * l - .7), .45, 'white')

    def dish(self, d, top, x, y):
        low = self.under(x, y)
        if low is None: return
        z = self.up(top, low) - .4 * d; a = np.radians(-60 - self.turn); face = np.array([np.cos(a) * .77, np.sin(a) * .77, .64]); side = np.array([-np.sin(a), np.cos(a), 0]); over = np.cross(face, side); c = np.array([x, y, z]); ring = [c + d / 2 * (side * np.cos(t) + over * np.sin(t)) for t in np.arange(8) * np.pi / 4]; deep = c - face * .17 * d; put = lambda p: (*self.own(p[:2])[0], p[2])   # towards the satellites in the south, by eye
        for p, q in zip(ring, ring[1:] + ring[:1]): self.b.face([put(deep), put(p), put(q)], look('white'))
        self.prism(rect(x, y, .6, .6), low, deep[2], look('steel'), False)

    def draw(self, kind, w):
        if kind == 'N': return
        if kind == 'O': self.b.flat(self.own(points(w[1:])), float(w[0]), None); return self.levels()
        if kind == 'X':
            z = float(w[0]); g = shapely.box(*points(w[1:]).ravel()); low = max((h for _, h, q in self.flat if h < z - .8 and q.contains(g.centroid)), default=0); g = g.buffer(.8)
            self.b.faces = [(s, p) for s, p in self.b.faces if p[:, 2].min() < low - .8 or p[:, 2].max() > z + 4 or p[:, 2].max() < low + .3 or not all(g.contains(shapely.Point(*c)) for c in (p[:, :2] - self.at) @ self.R.T)]; return self.levels()
        if kind == 'P': return self.pit(float(w[0]), float(w[1]), points(w[2:]))
        if kind == 'F': return self.fans(float(w[0]), w[1], points(w[2:]))
        if kind in 'TG': return self.tank(float(w[0]), w[1], points(w[2:]), kind == 'T')
        if kind == 'K': return self.crane(w[0], *points(w[1:3]))
        if kind == 'D': return self.dish(float(w[0]), w[1], *points(w[2:3])[0])
        if kind == 'M': x, y = points(w[1:2])[0]; low = self.under(x, y); self.prism(rect(x, y, .9, .9), low, low + (self.up(w[0], low) - low) * .4, look('steel'), False); return self.prism(rect(x, y, .4, .4), low, self.up(w[0], low), look('white'))
        if kind in 'BC':
            x0, y0, x1, y1 = (float(v) for v in w[1].split(',')); low = self.under((x0 + x1) / 2, (y0 + y1) / 2)
            if low is not None: self.prism(np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), low, self.up(w[0], low), look('house' if kind == 'B' else 'case')); self.levels()
            return
        for t in w[3:]:   # L
            a, r = t.split('>'); r, s = (r.split('+') + [''])[:2]; s, n = (s.split('*') if s else ('0,0', '1')); a, r, s = (np.array([float(v) for v in q.split(',')]) for q in (a, r, s)); wide, high = float(w[1]), float(w[2]); low = self.under(*((a + r) / 2)); z = self.up(w[0], low or 0)
            for k in range(int(n)): self.bar((*(a + s * k), z - high / 2), (*(r + s * k), z - high / 2), (wide, high), 'steel')


LIT = {'Chrysler Building': (264, .6), '40 Wall Street': (223, .62), '20 Exchange Place': (217, .52), 'One Worldwide Plaza': (205, .68), 'CitySpire': (230, .62), 'Waldorf Astoria': (171, .58), 'Bloomberg Tower': (237, .62), 'Deutsche Bank Center': (213, .64),
       '30 Hudson Yards': (351, .52), '570 Lexington Avenue (General Electric Building)': (181, .66), '500 Fifth Avenue': (206, .54), '10 East 40th Street': (170, .6), 'Four Seasons Hotel': (196, .56), '1585 Broadway (Morgan Stanley)': (197, .62), 'Paramount Building': (116, .6),
       'Goldman Sachs Tower (30 Hudson Street)': (206, .64), 'Steinway Tower': (400, .54), 'The Brooklyn Tower': (308, .58), '30 Rockefeller Plaza': (215, .45), 'The Sherry-Netherland': (142, .58), 'The Pierre': (147, .58), 'Barclay Tower': (190, .5), 'Woolworth Building': (205, .6),
       'Manhattan Municipal Building': (141, .6), 'Consolidated Edison Building': (124, .62), 'Helmsley Building': (139, .64), 'One Vanderbilt': (330, .6), 'Citigroup Center': (247, .5), 'Williamsburgh Savings Bank Tower': (142, .62), '383 Madison Avenue': (209, .66),
       'Bank of America Tower': (262, .5)}
# From what height a crown is lit at night, and how strongly: below .55 icons.js floodlights the wall in its own colour, from there to .85 that turns into a lamp. That these are lit is common knowledge, how strongly is a guess.


RED = 'warning light'


def lit(all_):
    """Light on the crowns at night. build.py calls it before the ground floors and parapets get walls of their own."""
    held, n = {}, 0; kit.NAMES[RED] = len(kit.STYLES); kit.STYLES.append([1, 1, 3, 0, 0, 0, 0, 0, .15, .15, .15, 0., .15, .15, .15, 0, .15, .15, .15, 0, 0, 0, 0, 1.6])   # here already, or it would count as a parapet and go from afar; icons.js makes it red from 1.5 up
    for b in all_:
        if b.name not in LIT: continue
        z, night = LIT[b.name]; out = []
        for s, p in b.faces:
            if not s or p[:, 2].max() < z + .5 or kit.STYLES[s][23] in (night, 1.2): out.append((s, p)); continue
            if (s, night) not in held: held[s, night] = len(kit.STYLES); kit.STYLES.append([*kit.STYLES[s][:23], night])
            if p[:, 2].min() > z - 2.5: out.append((held[s, night], p)); continue
            for q in kit.sliced(p, z): out.append((held[s, night] if q[:, 2].mean() > z else s, q))
        b.faces = out; n += 1
    print(n, 'crowns are lit at night,', len(held), 'styles'); assert n == len(LIT) or len(all_) < 1000, set(LIT) - {b.name for b in all_}


def warned(all_, least=150, half=.65):
    """The red lights that planes are warned with at night: at the tip of a mast or spire, else at the corners of the highest roof. Every tower as tall as this has some; where they stand here is made up."""
    towers = n = 0
    for b in all_:
        top = max(p[:, 2].max() for _, p in b.faces)
        if top < least: continue
        flat = [(p[0, 2], g) for _, p in b.faces if np.ptp(p[:, 2]) < .06 and p[0, 2] > .6 * top and (g := shapely.Polygon(p[:, :2]).buffer(0)).area > 5]; at = []; towers += 1
        for z in [*sorted({z for z, _ in flat}, reverse=True), 0]:   # the highest roof of 60 square metres, also one in pieces around a sunken part
            g = shapely.union_all([q.buffer(.3) for h, q in flat if abs(h - z) < .3]) if z else None   # not its hull: lamps stood in the air there
            if not z or sum(q.area for h, q in flat if abs(h - z) < .3) > 60: break
        if top > z + 12: tip = np.concatenate([p for _, p in b.faces]); at = [(*tip[tip[:, 2] > top - .3][:, :2].mean(0), top - 2 * half)]
        if g is not None and top < z + 60:
            inner = g.buffer(-.7); inner = g if inner.is_empty else inner; c = np.array(shapely.oriented_envelope(g).exterior.coords)[:4]; all_p = np.concatenate([p for _, p in b.faces]); all_p = all_p[(all_p[:, 2] > z - .1) & (all_p[:, 2] < z + 5)]
            for q in c if g.area > 900 else c[::2]:
                x, y = shapely.get_coordinates(shapely.ops.nearest_points(inner, shapely.Point(*q))[0])[0]; near = np.hypot(all_p[:, 0] - x, all_p[:, 1] - y) < 1.6; at.append((x, y, max(all_p[near, 2], default=z) + .2))   # on the parapet
        for x, y, h in at:
            s = kit.NAMES[RED]; p = np.array([(x - half, y - half), (x + half, y - half), (x + half, y + half), (x - half, y + half)]); n += 1
            b.faces += [(s, np.array([(*u, h), (*v, h), (*v, h + 2 * half), (*u, h + 2 * half)])) for u, v in zip(p, np.roll(p, -1, 0))] + [(s, np.c_[p, np.full(4, h + 2 * half)])]
    print(n, 'red warning lights on', towers, 'towers')


# Finished after the city's last photo of spring 2024, which shows boards, steel and cranes there: those that tools/photo/sites.py found, and a few more seen by eye.
SITES = """270 Park Avenue|8 Carlisle Street|520 Fifth Avenue|The Orchard|262 Fifth Avenue|50 West 66th Street|Lumen|45 Park Place|The Everly|The Brook|255 East 77th Street|The Rocklyn (625 Fulton Street)
Tower on Bridge Street|125 West 57th Street|32 West 48th Street|1520 First Avenue|The Riverie (1 Java Street)|Aura (23-10 42nd Road)|The Delecor, 250 East 83rd Street|The Remi, 1026 Third Avenue
The Treadwell, 249 East 62nd Street|280 Kent Avenue (being built)|104 Fleet Place|106 Fleet Place|277 Flatbush Avenue Extension|163 Willoughby Street|165 Willoughby Street|288 East 88th Street
North Cove (375 West 207th Street)|10 West 55th Street|1440 Amsterdam Avenue|538 Third Avenue|One Nine Rockwell|Ray Harlem (National Black Theatre, 2033 Fifth Avenue)|147-35 95th Avenue
La Central tower (Brook Avenue)|The Arches (224 East 135th Street)|Williamsburg Wharf (1)|Williamsburg Wharf (4)|Williamsburg Wharf (2)|570 Fulton Street|The Duchess, 300 East 83rd Street
1357 Second Avenue|34 West 38th Street|Nevins Landing South|Westmark (395 Carroll Street)|498 Sackett Street|420 Carroll Street|Nevins Landing North|Trylon Tower|200 East 75th Street
201 East 23rd Street|870 Atlantic Avenue|63rd Road tower|6208 Eighth Avenue (being built)|60 Norfolk Street|Beach 32nd Street house, Arverne|204 4th Avenue|33-71 Prince Street
Miramar, north tower (415 West 207th Street)|64 University Place|544 Carroll Street|35 Jay Street|251 Douglass Street|1162 Broadway|280 Eighth Avenue|14 East 16th Street|971 Dean Street
South Elliot Street|47 Willoughby Street|Maison 78 (1487 First Avenue)|250 West 49th Street|131-02 40th Road (1)|80 Clarkson Street|570 Washington Street|729 Second Avenue|300 East 50th Street|656 Lexington Avenue|2005 Third Avenue|94-15 Sutphin Boulevard|45-40 Vernon Boulevard|110 John Street, new tower|644 East 14th Street|2330 Broadway|31 Porte Plaza"""
NEW = {'new white': (.34, .33, .305), 'new grey': (.235, .226, .208), 'new gravel': (.15, .142, .128), 'new slate': (.105, .102, .098)}   # membrane, paving, gravel: made up, and which house has which


def finished(all_):
    """A plain new roof for them, with a machine house, fans and coolers, tanks on some and a window-washing crane on tall ones. All made up, but always the same for a building."""
    names, plain, done, things = set(SITES.replace('\n', '|').split('|')), [], 0, 0
    for b in all_:
        if b.name not in names: continue
        flat = [(k, float(p[0, 2]), shapely.Polygon(p[:, :2]).buffer(.02)) for k, (s, p) in enumerate(b.faces) if not s and len(p) > 2 and np.ptp(p[:, 2]) < .3 and p[0, 2] > 9]; names.discard(b.name)
        if not flat: plain.append(b.name); continue
        most = {}
        for _, z, g in flat: most[round(z)] = most.get(round(z), 0) + g.area
        main = max((z for z, a in most.items() if a > max(90, .12 * max(most.values()))), default=max(most)); main = max(z for _, z, _ in flat if round(z) == main); COLOUR.update(NEW); rng = np.random.default_rng(zlib.crc32(b.name.encode())); top, low, mat = [('new white', 'new grey', 'new grey'), ('new grey', 'new gravel', 'new white'), ('new gravel', 'new grey', 'new grey'), ('new white', 'new gravel', 'new gravel'), ('new slate', 'new grey', 'new grey')][rng.integers(5)]
        for k, z, _ in flat: b.faces[k] = (kit.NAMES[look(top if z > main - 1 else low)], b.faces[k][1])
        done += 1; g = max(shapely.get_parts(shapely.union_all([q for _, z, q in flat if abs(z - main) < .8])), key=lambda q: q.area); e = np.diff(np.array(g.exterior.coords), axis=0); e = e[np.hypot(*e.T).argmax()]; turn = np.degrees(np.arctan2(e[1], e[0]))
        m = np.array(g.centroid.coords[0]); t = Top(b, (b.x + m[0], b.y + m[1], turn))
        free = shapely.transform(g, lambda c: (c - m) @ t.R.T).buffer(-1.6); taken = [q for _, z, q in t.flat if z > main + 1]; free = shapely.difference(free, shapely.union_all(taken).buffer(1.2)) if taken else free; tall = main > 150

        def spot(w, h, stay=True):
            """A free place for something so large, along the roof or across it."""
            nonlocal free
            if free.is_empty: return None
            x0, y0, x1, y1 = free.bounds
            for _ in range(60):
                u, v = (w, h) if rng.random() < .7 else (h, w); x, y = rng.uniform(x0, x1), rng.uniform(y0, y1); q = shapely.box(x - u / 2, y - v / 2, x + u / 2, y + v / 2)
                if free.contains(q): free = shapely.difference(free, q.buffer(.9)) if stay else free; return x, y, u, v
        box = lambda s: ','.join(f'{v:.1f}' for v in (s[0] - s[2] / 2, s[1] - s[3] / 2, s[0] + s[2] / 2, s[1] + s[3] / 2)); size = np.sqrt(g.area)
        for _ in range(1 + int(min(3, g.area / 700))):   # a terrace or walkway of another kind, a foot high
            if s := spot(rng.uniform(.25, .5) * size, rng.uniform(.12, .35) * size, False): t.prism(rect(*s), main, main + .3, look(mat), look(mat)); t.levels()
        if not taken and (s := spot(.42 * size, .28 * size) or spot(.3 * size, .2 * size)): t.draw('B', ['+4.2', box(s)]); things += 1
        d = min(3.4, max(2, .13 * size)); n = min(4, max(2, int(size / 9)))
        if s := spot(n * (d + .5) + .3, d + .6): v = np.array([1., 0]) if s[2] > s[3] else np.array([0, 1.]); c, w = np.array(s[:2]), v * (n - 1) * (d + .5) / 2; t.draw('F', [f'{d:.1f}', '+3.2', '{:.2f},{:.2f}>{:.2f},{:.2f}*{}'.format(*(c - w), *(c + w), n)]); things += 1
        if not tall and rng.random() < .55 and (s := spot(4.6, 4.6)): t.draw('T', ['4.2', '+6.2', f'{s[0]:.1f},{s[1]:.1f}']); things += 1
        if tall and (s := spot(3.4, 3.4)): c = np.array(free.centroid.coords[0]) if not free.is_empty else np.zeros(2); v = c - s[:2]; v = v / max(np.hypot(*v), .1); t.draw('K', ['+3.4', f'{s[0]:.1f},{s[1]:.1f}', f'{s[0] + v[0] * .4 * size:.1f},{s[1] + v[1] * .4 * size:.1f}']); things += 1
        for _ in range(int(min(24, 1 + g.area / 90))):
            if s := spot(rng.uniform(1.6, 3.2), rng.uniform(1.2, 2)): t.draw('C', [f'+{rng.uniform(.9, 1.7):.1f}', box(s)]); things += 1
    print(done, 'roofs of new houses instead of their building sites, with', things, 'made-up things on them; roofs of their own already:', plain, 'not there:', names)


def crowned(all_):
    """Puts them on, for all drawn buildings together."""
    by = {b.name: b for b in all_}; n = sum(len(b.faces) for b in all_); towers = 0
    for name, at, things in rows():
        b = by.get(name)
        if not b: continue
        t = Top(b, at); towers += 1
        for kind, *w in things: t.draw(kind, w)
    finished(all_); print(towers, 'tall towers got what stands on their roofs,', sum(len(b.faces) for b in all_) - n, 'faces,', len(OWN), 'styles')


ROUND = {'Madison Square Garden': ((-3671.3, 2278.6), ((9, 41.4), (48.4, 45.3), (61.9, 42.5)), 59.)}   # a round roof with steps: its middle on the map; the height of each floor and the radius up to which it reaches; from where on what the scan found is only the raised rim, which is drawn


def levels(tops, packed, unzip):
    """What the scan found on a round roof moves to the floor it stands on, its top stays where it was. The boxes that were laid round pieces of the rim go."""
    for (x, y), floors, edge in ROUND.values():
        k = f'{int(x // 2000)}_{int(y // 2000)}'; raw = unzip(tops.get(k, '')) if k in tops else b''
        if len(raw) < 5: continue
        n = int(np.frombuffer(raw[:4], '<u4')[0]); b = np.frombuffer(raw[4:], np.uint8).reshape(-1, n).copy(); two = lambda q: b[q].astype(int) | b[q + 1].astype(int) << 8; z, high = two(0) / 10, b[9] / 10
        far = np.hypot(two(2) / 10 + x // 2000 * 2000 - x, two(4) / 10 + y // 2000 * 2000 - y); mine = (far < floors[-1][0] + 1) & (np.abs(z - np.mean([f[1] for f in floors])) < 4); rim = mine & (z + high > 46) & ((far > edge) | (np.maximum(b[6], b[7]) * .4 > 15))
        floor = np.select([far < r for r, _ in floors], [f for _, f in floors], floors[-1][1]); top = np.maximum(z + high - floor, .3); b[0], b[1] = (v := np.where(mine, np.round(floor * 10), two(0)).astype(int)) & 255, v >> 8; b[9] = np.where(mine, np.clip(np.round(top * 10), 0, 255), b[9]).astype(np.uint8); tops[k] = packed(np.uint32((~rim).sum()).tobytes() + b[:, ~rim].tobytes())


def clear(site):
    """What tools/shapes/on_roofs.py found in the same places goes, and what stands in a pit goes down to its floor. on_roofs.py calls this at its end, build.py too; safe to run again."""
    sys.path.insert(0, HERE + '/../shapes'); from on_roofs import packed, unzip
    tops = json.load(open(f'{site}/tops.json')); fans, tanks_, pits, houses = [], [], [], []
    for name, at, things in rows():
        a = np.radians(at[2]); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); there = lambda g: shapely.transform(g, lambda c: c @ R + at[:2])
        discs = [shapely.Point(*p).buffer(float(w[0]) / 2 + 1.5) for kind, *w in things if kind in 'TGD' for p in points(w[2:])]
        if discs: tanks_ += [there(g) for g in shapely.get_parts(shapely.union_all(discs).buffer(-1))]
        for kind, *w in things:
            if kind in 'FD': fans.append(there(shapely.union_all([shapely.Point(*p).buffer(float(w[0]) / 2 + .5) for p in points(w[2:])]).convex_hull))
            elif kind == 'B' and w[0][0] != '+': houses.append((there(shapely.box(*map(float, w[1].split(',')))), float(w[0])))
            elif kind == 'N': houses.append((there(shapely.Point(0, 0).buffer(float(w[0]))), 9999))
            elif kind == 'P': pits.append((there(shapely.Polygon(points(w[2:]))), float(w[0]), float(w[1])))
    gone = down = 0; levels(tops, packed, unzip); tree, drums, deep = shapely.STRtree(fans), shapely.STRtree(tanks_), shapely.STRtree([p[0] for p in pits])
    for k, v in tops.items():
        raw = unzip(v); n = int(np.frombuffer(raw[:4], '<u4')[0]); i, j = map(int, k.split('_'))
        if not n: continue
        b = np.frombuffer(raw[4:], np.uint8).reshape(-1, n).copy(); two = lambda q: b[q].astype(int) | b[q + 1].astype(int) << 8; p = shapely.points(two(2) / 10 + i * 2000, two(4) / 10 + j * 2000); keep = np.ones(n, bool); z = two(0).copy(); q, _ = tree.query(p, 'within'); tanks = b[7] == 0; keep[q[~tanks[q]]] = False; q, h = drums.query(p, 'within'); wide = np.where(tanks, 3.14 * (b[6] / 5.) ** 2, b[6] * .4 * b[7] * .4); keep[q[wide[q] < 2.2 * shapely.area(drums.geometries[h])]] = False; keep[[o for o in range(n) if any(z[o] / 10 < top - 1 and g.contains(p[o]) for g, top in houses)]] = False; gone += int((~keep).sum())   # a tank may stand on top of a large box
        for q, h in zip(*deep.query(p, 'within')):
            edge, floor = pits[h][1:]
            if abs(two(0)[q] / 10 - edge) < .45: z[q] = round(floor * 10); down += 1
            elif two(0)[q] / 10 > edge and any(abs(two(0)[o] / 10 + b[9][o] / 10 - two(0)[q] / 10) < .3 and p[o].distance(p[q]) < max(b[6][o], b[7][o]) / 5 + .5 and abs(two(0)[o] / 10 - edge) < .45 for o in np.flatnonzero(shapely.contains(pits[h][0], p))): z[q] += round((floor - edge) * 10)   # on top of one that went down
        if keep.all() and (z == two(0)).all(): continue
        b[0], b[1] = z & 255, z >> 8; tops[k] = packed(np.uint32(keep.sum()).tobytes() + b[:, keep].tobytes())
    json.dump(tops, open(f'{site}/tops.json', 'w'), separators=(',', ':')); print(gone, 'boxes and tanks gave way to drawn ones,', down, 'things stand on the floor of a sunken roof')


if __name__ == '__main__': clear(sys.argv[1])
