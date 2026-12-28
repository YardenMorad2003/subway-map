"""Pictures of the insides of shops, for site/js/shops.js: made-up rooms, built here in code and furnished with free models from polyhaven.com (CC0), rendered with Blender.

usage: python3 tools/shops/rooms.py models work [room ...]      needs `pip install bpy numpy pillow`; models: where fetch.py put them; writes work/{room}.png, and for rooms work/{room}_far.png, how far in everything is

A room is 5.2 m wide, 3.0875 m high and 5 m deep; x runs along the window, y into the shop, z up. The camera stands 6 m in front of the middle of the window, whose frame is the edge of the picture, so the shader can work
out where in the picture each point of the room is. "show" pictures hold only what stands right behind the glass, on a clear ground. No names, brands or real shops: labels are patches of colour.
"""
import math
import os
import random
import sys
import zlib


import bpy
import bmesh  # only there once bpy is
import numpy as np
from mathutils import Vector

W, H, DEEP, BACK, PX = 5.2, 3.0875, 5., 6., (768, 456); MODELS, WORK = sys.argv[1], sys.argv[2]; R = random.Random(1)
lin = lambda h: tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)); BRIGHT = 'c8202a e8b420 1d5fa8 2c8a48 f2f0e8 e06a20 7a2a78 111418 d8d0b8 48a8c8 f0e060 b84060'.split(); some = lambda l: lin(R.choice(l))
MATERIAL = {}


def material(name, rough=.6, metal=0., emit=0., glass=0.):
    if name in MATERIAL: return MATERIAL[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; a = t.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'c'; t.links.new(a.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Transmission Weight'].default_value = glass
    if emit: t.links.new(a.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    MATERIAL[name] = m; return m


for n, k in dict(matt={'rough': .8}, satin={'rough': .4}, gloss={'rough': .15}, steel={'rough': .28, 'metal': 1.}, mirror={'rough': .02, 'metal': 1.}, glow={'emit': 5.}, soft={'emit': 1.6}, glass={'rough': .02, 'glass': .9}).items(): material(n, **k)


class Kit:
    """Gathers simple coloured shapes of one material each, and makes them one object."""
    def __init__(self): self.d = {}
    def add(self, made, v, f, c):
        p = self.d.setdefault(made, [[], [], []]); n = len(p[0]); p[0] += v; p[1] += [[i + n for i in q] for q in f]; p[2] += [c] * len(f)
    def box(self, x0, x1, y0, y1, z0, z1, c, made='matt'):
        c = lin(c) if isinstance(c, str) else c; v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; self.add(made, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], c)
    def loft(self, rings, colours, made='matt', lids=True):
        """Rings of points joined into a skin; a colour for each stretch between two."""
        n = len(rings[0]); v = [p for r in rings for p in r]
        for i in range(len(rings) - 1): self.add(made, rings[i] + rings[i + 1], [(q, (q + 1) % n, n + (q + 1) % n, n + q) for q in range(n)], colours[min(i, len(colours) - 1)])
        if lids: self.add(made, rings[-1], [tuple(range(n))], colours[-1]); self.add(made, rings[0], [tuple(range(n))[::-1]], colours[0])
    def turned(self, x, y, prof, colours, made='matt', n=14, flat=1.):
        colours = [lin(c) if isinstance(c, str) else c for c in (colours if isinstance(colours, list) else [colours])]; self.loft([[(x + r * math.cos(a), y + r * flat * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, n, False)] for r, z in prof], colours, made)
    def tube(self, path, r, c, made='steel', n=8):
        c = lin(c) if isinstance(c, str) else c; rings = []
        for i, p in enumerate(path):
            d = (Vector(path[min(i + 1, len(path) - 1)]) - Vector(path[max(i - 1, 0)])).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); rad = r[i] if isinstance(r, (list, tuple)) else r; rings.append([tuple(Vector(p) + u * rad * math.cos(a) + w * rad * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, False)])
        self.loft(rings, [c], made)
    def done(self):
        for made, (v, f, c) in self.d.items():
            m = bpy.data.meshes.new(made); m.from_pydata(v, [], f); a = m.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', np.repeat(np.array([(*x[:3], 1.) for x in c]), [len(q) for q in f], 0).ravel()); m.materials.append(MATERIAL[made]); b = bmesh.new(); b.from_mesh(m); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); b.to_mesh(m); b.free(); m.shade_smooth(); m.set_sharp_from_angle(angle=.7); o = bpy.data.objects.new(made, m); bpy.context.collection.objects.link(o)
        self.d = {}


LOADED = {}
def put(name, x, y, z=0., turn=0., size=1., part=None):
    """A model from Poly Haven, standing at (x, y, z). `part`: only one of its pieces."""
    k = (name, part)
    if k not in LOADED:
        old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{MODELS}/{name}/{name}.gltf'); new = [o for o in bpy.data.objects if o not in old and o.type == 'MESH']; bpy.context.view_layer.update()
        if part is not None: new = sorted(new, key=lambda o: o.name)[part % len(new):][:1]
        c = np.array([o.matrix_world @ Vector(b) for o in new for b in o.bound_box]); at = Vector(((c[:, 0].min() + c[:, 0].max()) / 2, (c[:, 1].min() + c[:, 1].max()) / 2, c[:, 2].min())); LOADED[k] = [(o.data, o.matrix_world.copy()) for o in new], at
        for o in [o for o in bpy.data.objects if o not in old]: bpy.data.objects.remove(o)
    from mathutils import Matrix
    parts, at = LOADED[k]; M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Scale(size, 4) @ Matrix.Translation(-at)
    for d, m in parts: o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o); o.matrix_world = M @ m


# ---- Goods
def bottle(k, x, y, z, h=.30, r=.037, glass=None, label=None):
    g = glass or some('1c3a1c 14240f 3a1a0a c8b070 d8dcd8 5a1018'.split()); l = label or some('f0ead8 e8e0c8 c02028 1a1a1a d8b048 f4f4f4'.split()); k.turned(x, y, [(r, z), (r, z + h * .18), (r * 1.01, z + h * .19), (r * 1.01, z + h * .50), (r, z + h * .51), (r, z + h * .60), (r * .38, z + h * .74), (r * .36, z + h * .9), (r * .42, z + h * .9), (r * .42, z + h)], [g, g, l, g, g, g, g, l, l], 'gloss', 12)
def can(k, x, y, z, h=.11, r=.036): c, d = some(BRIGHT), some(BRIGHT); k.turned(x, y, [(r, z), (r, z + h * .25), (r, z + h * .7), (r, z + h)], [c, d, c], 'satin', 10)
def carton(k, x, y, z, w, d, h):
    c, l = some(BRIGHT), some(BRIGHT); k.box(x - w / 2, x + w / 2, y, y + d, z, z + h, c, 'satin'); a, b = R.uniform(.1, .5), R.uniform(.6, .92); k.box(x - w * .42, x + w * .42, y - .002, y, z + h * a, z + h * b, l, 'satin')
    if h > .12: k.box(x - w * .28, x + w * .28, y - .004, y, z + h * (a + .08), z + h * (a + b) / 2, some(BRIGHT), 'satin')
def jar(k, x, y, z, h=.13, r=.042): c = some('a04018 d89020 58702a b8b0a0 7a1a1a e8d8a0'.split()); k.turned(x, y, [(r, z), (r, z + h * .2), (r * 1.01, z + h * .2), (r * 1.01, z + h * .65), (r, z + h * .65), (r, z + h * .85), (r * .9, z + h * .86), (r * .9, z + h)], [c, c, some(BRIGHT), c, c, c, some(BRIGHT)], 'gloss', 10)


def shelves(k, x0, x1, y, z0=.12, z1=2.1, rows=5, deep=.38, goods='mix', frame='e8e8e4', back=None, turn=0):
    """Shelves full of goods, their front at y looking to the window. turn 1: along the left wall, looking right, x0..x1 then run into the shop; -1 the right wall."""
    s = Kit(); s.box(x0, x1, y + deep, y + deep + .02, 0, z1 + .15, back or frame); s.box(x0, x1, y + .01, y + deep, 0, z0 - .02, frame); step = (z1 - z0) / rows
    for i in range(rows + 1): s.box(x0, x1, y, y + deep, z0 - .025 + i * step, z0 + i * step, frame, 'satin'); s.box(x0, x1, y - .006, y, z0 - .03 + i * step, z0 + .012 + i * step, 'f6f0d0' if goods != 'wine' else frame, 'satin')
    for x in (x0, x1 - .03): s.box(x, x + .03, y, y + deep, 0, z1 + .1, frame)
    if turn: s.box(x0 - .04, x0 - .01, y - .01, y + deep + .02, 0, z1 + .16, frame)   # the end that faces the window
    for i in range(rows):
        x, z = x0 + .05, z0 + i * step
        while x < x1 - .09:
            what = goods if goods != 'mix' else R.choice(['carton', 'carton', 'can', 'jar', 'bottle']); many = R.randint(2, 5); w, h = R.uniform(.09, .2), min(step * .82, R.uniform(.14, .32)); keep = R.getstate()
            for q in range(many):
                R.setstate(keep); gap = {'carton': w + .008, 'can': .08, 'jar': .092, 'bottle': .085, 'wine': .085, 'pack': .11, 'book': R.uniform(.02, .05)}[what]
                if x + gap > x1 - .05: x = x1; break
                X = x + gap / 2
                for dep in ((.03,) if what in ('carton', 'book') else (.05, .14)):
                    R.setstate(keep); Y = y + dep
                    if what == 'carton': carton(s, X, Y, z, w, .2, h)
                    elif what == 'can': can(s, X, Y + .04, z); (can(s, X, Y + .04, z + .115) if step > .27 else None)
                    elif what == 'jar': jar(s, X, Y + .04, z)
                    elif what in ('bottle', 'wine'): bottle(s, X, Y + .04, z, min(step * .85, .31))
                    elif what == 'pack': carton(s, X, Y, z, .095, .05, min(step * .7, .17))
                    elif what == 'book': R.random(); h2 = min(step * .85, R.uniform(.2, .3)); s.box(x, x + gap - .002, Y, Y + .16, z, z + h2, some('7a2a20 20406a 2c5a3a d8c8a0 1a1a1c b89040 e8e4d8 6a3a6a c05a30'.split()), 'satin')
                x += gap
                if what == 'book': keep = R.getstate() 
            R.seed(zlib.crc32(repr((x, i, y, turn)).encode()))
    for made, (v, f, c) in s.d.items(): k.add(made, [(x, yy, z) if not turn else (y * 2 + deep - yy, x, z) if turn > 0 else (W - y * 2 - deep + yy, x, z) for x, yy, z in v], [q[::-1] if turn < 0 else q for q in f], c[0]); k.d[made][2][-len(c):] = c


def cloth(k, x, y, z, h, w, c, turn=0.):
    """A garment on a hanger, seen edge on."""
    n = 5; r = [[(x + (t * (.030 + .012 * math.sin(i * 2.1 + x * 40))) * math.cos(turn), y + u * w * (.55 + .45 * min(1, i / 1.5)) / 2, z - h * i / n) for t, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for i in range(n + 1)]; k.loft(r, [c], 'matt')
def rail(k, x0, x1, y, z=1.5, tones='1c1c22 e8e2d4 8a2a2a 2a3a5a b89a70 4a5a48 c8b8a8 5a4a3a d8d8dc'.split(), legs=True):
    k.tube([(x0, y, z), (x1, y, z)], .014, 'c8c8c8'); [k.tube([(x, y, 0), (x, y, z)], .014, 'c8c8c8') for x in (x0, x1)] if legs else None; x = x0 + .06; c = some(tones)
    while x < x1 - .05:
        if R.random() < .35: c = some(tones)
        cloth(k, x, y, z - .05, R.uniform(.6, 1.0), .42, tuple(min(1, v * R.uniform(.85, 1.15)) for v in c)); x += R.uniform(.045, .085)
def figure(k, x, y, z=.45, kind=0, c='8a2a2a', c2='1c1c22', turn=0., skin='e8e4dc'):
    """A shop-window figure without a head, 1.55 m tall, in a dress, a coat or trousers and a jumper."""
    S = lin(skin); C, C2 = lin(c), lin(c2); ca, sa = math.cos(turn), math.sin(turn)
    def ring(z_, a, b, dx=0., wave=0., n=36): return [(x + (dx + a * (1 + wave * math.sin(q * 9)) * math.cos(q)) * ca - b * (1 + wave * math.sin(q * 9)) * math.sin(q) * sa, y + (dx + a * math.cos(q)) * sa + b * (1 + wave * math.sin(q * 9)) * math.sin(q) * ca, z + z_) for q in np.linspace(0, 2 * math.pi, n, False)]
    k.loft([ring(1.38, .055, .055), ring(1.52, .05, .05), ring(1.53, .045, .045)], [S], 'satin'); k.turned(x, y, [(.16, z), (.16, z + .015)], 'b0b0b0', 'steel')
    for s in (-1, 1):   # legs, arms
        k.loft([ring(.02, .035, .05, s * .08), ring(.10, .04, .045, s * .08), ring(.35, .055, .055, s * .085), ring(.75, .075, .08, s * .08), ring(.86, .08, .09, s * .075)], [C2 if kind == 2 else S], 'matt' if kind == 2 else 'satin') if kind != 1 else k.loft([ring(.02, .035, .05, s * .08), ring(.6, .055, .055, s * .085)], [C2], 'matt')
        sh = lambda t: tuple(np.array((x + s * (.145 + .10 * t ** .6) * ca, y + s * (.145 + .10 * t ** .6) * sa, z + 1.345 - .58 * t)) + np.array((0, -.05 * t * t, 0))); k.tube([sh(t) for t in np.linspace(0, 1, 6)], [.062, .058, .05, .046, .042, .038] if kind else [.048, .042, .036, .032, .028, .022], C if kind else S, 'matt' if kind else 'satin', 12)
    top = [ring(1.42, .06, .055), ring(1.37, .15, .085), ring(1.30, .185, .105), ring(1.15, .17, .12), ring(1.0, .14, .105)]
    if kind == 0: k.loft((top + [ring(.86, .17, .13, 0, .02), ring(.65, .22, .18, 0, .05), ring(.42, .28, .24, 0, .08)])[::-1], [C])
    elif kind == 1: k.loft((top[:3] + [ring(1.1, .19, .14), ring(.85, .2, .15), ring(.5, .23, .18, 0, .02)])[::-1], [C]); k.box(x - .006, x + .006, y - .19, y - .1, z + .5, z + 1.3, C2)
    else: k.loft((top[:3] + [ring(1.1, .185, .13), ring(.9, .175, .13), ring(.80, .165, .125)])[::-1], [C])


# ---- Rooms
def shell(k, floor='8a8278', wall='e6e2d8', back=None, ceil='e8e6e0', tiles=None):
    k.box(0, W, 0, DEEP, -.05, 0, floor, 'satin'); k.box(0, W, DEEP, DEEP + .05, 0, H, back or wall); k.box(-.05, 0, 0, DEEP, 0, H, wall); k.box(W, W + .05, 0, DEEP, 0, H, wall); k.box(0, W, 0, DEEP, H, H + .05, ceil)
    if tiles:
        size, tone = tiles; n = int(W / size) + 1
        for i in range(n):
            for j in range(int(DEEP / size) + 1):
                if tone[1] == 'plank': c = np.array(lin(tone[0])) * R.uniform(.7, 1.25); k.box(i * size, min(W, (i + 1) * size - .004), 0, DEEP, 0, .002, tuple(c), 'satin'); break
                if (i + j) % 2: k.box(i * size, min(W, (i + 1) * size), j * size, min(DEEP, (j + 1) * size), 0, .002, tone[0], 'satin')
def tubes(k, n=3, c='fff6e6'):   # strip lights in the ceiling
    for i in range(n): x = W * (i + .5) / n; [k.box(x - .3, x + .3, y, y + 1.1, H - .03, H - .01, c, 'glow') for y in (.5, 2.1, 3.7)]
def lamp(k, x, y, z=2.0, r=.16, c='d8a848', inner='ffd8a0', cord=True):
    k.turned(x, y, [(r, z), (r * .7, z + .12), (.03, z + .22)], c, 'satin'); k.turned(x, y, [(r * .62, z + .01), (r * .6, z + .015)], inner, 'glow'); (k.tube([(x, y, z + .2), (x, y, H)], .005, '1a1a1a', 'matt') if cord else None)
    l = bpy.data.lights.new('l', 'POINT'); l.energy = 38; l.color = (1, .80, .56); l.shadow_soft_size = .08; o = bpy.data.objects.new('l', l); o.location = (x, y, z - .05); bpy.context.collection.objects.link(o)
def board(k, x0, x1, y, z0, z1, c='1a1c1c', ink='f0e8d0', cols=3, made='satin'):   # a menu on the wall: lines, no words
    k.box(x0, x1, y - .04, y, z0, z1, c, made)
    for q in range(cols):
        a = x0 + (x1 - x0) * (q + .08) / cols; b = x0 + (x1 - x0) * (q + .92) / cols; z = z1 - .07; k.box(a, a + (b - a) * .5, y - .045, y - .04, z - .035, z, 'e0a030', 'soft'); z -= .09
        while z > z0 + .05: e = a + (b - a) * R.uniform(.45, .7); k.box(a, e, y - .045, y - .04, z - .014, z, ink, made); k.box(b - .09, b, y - .045, y - .04, z - .014, z, ink, made); z -= .042
def counter(k, x0, x1, y0, y1, h=1.0, c='6a4a30', top='d8d4cc', panels=True):
    k.box(x0, x1, y0 + .04, y1, 0, h - .04, c, 'satin'); k.box(x0 - .02, x1 + .02, y0, y1 + .02, h - .04, h, top, 'gloss')
    if panels:
        n = max(1, round((x1 - x0) / .6)); [k.box(x0 + (x1 - x0) * (i + .1) / n, x0 + (x1 - x0) * (i + .9) / n, y0 + .025, y0 + .04, .12, h - .14, tuple(v * 1.25 for v in lin(c)), 'satin') for i in range(n)]
def fridge(k, x0, x1, y, doors=3):
    k.box(x0, x1, y, y + .7, 0, 2.15, '2a2c30', 'satin'); w = (x1 - x0) / doors; k.box(x0, x1, y - .01, y, 1.98, 2.15, some('c8202a 1d5fa8 2c8a48'.split()), 'soft'); s = Kit()
    k.box(x0 + .03, x1 - .03, y - .005, y, .14, 1.95, 'b8c4cc', 'soft')
    for r in range(5):
        z = .18 + r * .35; k.box(x0, x1, y - .10, y - .005, z - .02, z, 'e0e0e0'); x = x0 + .07; c = l = None; n = 0
        while x < x1 - .05:
            if n <= 0: n, c, l = R.randint(2, 5), some('c8202a e8b420 2c8a48 f2f0e8 e06a20 d8d8d8 48a8c8 5a2a10'.split()), some(BRIGHT)
            bottle(k, x, y - .055, z, .26, .032, c, l); x += .074; n -= 1
    for i in range(doors + 1): k.box(x0 + i * w - .025, x0 + i * w + .025, y - .15, y - .1, .1, 1.98, '1c1e20', 'satin')
def ware(names, x0, x1, y, z, step, turn=True):
    x = x0
    while x < x1: put(R.choice(names), x, y, z, R.uniform(0, 6) if turn else 0.); x += step


def deli(k):
    shell(k, 'b8b0a0', 'e8e4d8', tiles=(.4, ('8a8478', ''))); tubes(k); fridge(k, 1.6, 4.4, DEEP - .75, 4); shelves(k, .5, 3.9, 0., .15, 2.2, 6, .4, turn=1, frame='d8d8d4'); shelves(k, 1.6, 3.4, 2.4, .12, 1.45, 4, .4, frame='d0d0cc'); counter(k, 4.1, 5.0, 1.0, 3.2, 1.05, '8a3a24', 'c8c0b0'); put('CashRegister_01', 4.5, 1.6, 1.05, math.pi); shelves(k, .9, 3.2, 0., 1.2, 2.5, 5, .22, 'pack', turn=-1); [carton(k, 4.2 + i * .12, 1.05, 1.05, .1, .12, R.uniform(.12, .3)) for i in range(4)]
    k.box(3.95, 5.1, 1.4, 1.5, 2.45, 2.8, 'd8e8ff', 'soft'); ware(['bananas'], 4.2, 4.4, 2.5, 1.05, .3)
def market(k):
    shell(k, 'd0ccc2', 'eceae4', tiles=(.6, ('c4c0b6', ''))); tubes(k, 4, 'f6fbff')
    for x in (.9, 2.6, 4.3):
        s = Kit(); shelves(k, 1.4, 4.8, x - .4, .12, 1.75, 5, .38, turn=1, frame='dcdcd8'); shelves(k, 1.4, 4.8, W - x - .4, .12, 1.75, 5, .38, turn=-1, frame='dcdcd8'); shelves(k, x - .42, x + .42, 1.0, .12, 1.6, 4, .38, frame='d8d8d4')
    for i, x in enumerate((1.75, 3.45)): k.box(x - .35, x + .35, 2.4, 2.44, 2.3, 2.62, ['1d6a3a', '1d6a3a'][i], 'soft')
    fridge(k, .2, 5.0, DEEP - .7, 7)
def cafe(k):
    shell(k, '8a5a36', 'efe8da', back='2c3a34', ceil='2a2826', tiles=(.14, ('8a5a34', 'plank'))); counter(k, 1.5, 5.0, 3.0, 3.6, 1.05, '3a2c22', 'd8c8a8'); put('CoffeeCart_01', 3.2, 4.4, 1.0, 0, .45); board(k, 1.6, 4.9, DEEP - .01, 1.95, 2.8); [lamp(k, x, 3.2, 2.05) for x in (1.9, 2.9, 3.9, 4.8)]; [lamp(k, x, 1.4, 2.15) for x in (.8, 2.2)]
    k.box(1.7, 3.1, 2.95, 3.0, 1.05, 1.42, 'ffffff', 'glass'); [put(R.choice(['croissant', 'carrot_cake', 'strawberry_chocolate_cake', 'hamburger_buns']), 1.85 + i * .22, 3.25, 1.06, i) for i in range(6)]; put('CashRegister_01', 4.2, 3.3, 1.05, math.pi)
    for x, y in ((.75, 1.3), (.8, 2.6), (2.4, 1.4)): put('round_wooden_table_02', x, y); [put('dining_chair_02', x + dx, y + dy, 0, t) for dx, dy, t in ((-.05, -.62, math.pi), (.05, .62, 0))]
    [bottle(k, 1.7 + i * .11, DEEP - .15, 1.62, .28) for i in range(28)]; k.box(1.6, 4.9, DEEP - .28, DEEP, 1.58, 1.62, '8a6238'); put('potted_plant_01', .45, 4.3); put('potted_plant_02', 4.75, .9)
def table(k, x, y, cloth_='f4f0e8', chairs=2):
    k.box(x - .38, x + .38, y - .38, y + .38, .74, .765, cloth_); [k.add('matt', [(x + s * .385, y - .385, .765), (x + s * .385, y + .385, .765), (x + s * .4, y + .4, .48), (x + s * .4, y - .4, .48)], [(0, 1, 2, 3)], lin(cloth_)) for s in (-1, 1)]; k.add('matt', [(x - .385, y - .385, .765), (x + .385, y - .385, .765), (x + .4, y - .4, .48), (x - .4, y - .4, .48)], [(0, 1, 2, 3)], lin(cloth_)); k.tube([(x, y, 0), (x, y, .74)], .04, '2a2420')
    for s in (-1, 1): k.turned(x, y + s * .2, [(.11, .767), (.13, .775)], 'fafafa', 'gloss', 20); k.turned(x + .17, y + s * .12, [(.03, .766), (.006, .77), (.006, .84), (.035, .88), (.038, .95)], 'f0f0f0', 'glass', 12); put('dining_chair_02', x + s * .68, y, 0, s * math.pi / 2)
    k.turned(x, y, [(.03, .766), (.03, .83)], 'ffc070', 'soft', 10)
def restaurant(k):   # benches along the walls and few loose things: chairs in the middle tear when looked at from the side. The walls are pale, the map gives them a colour.
    shell(k, '5a3a24', 'd8d0c0', back='d8d0c0', ceil='d8ccb8', tiles=(.12, ('6a4226', 'plank'))); counter(k, 1.3, 3.9, 3.9, 4.35, 1.1, '3a2014', '2a1a12'); [k.box(1.3, 3.9, DEEP - .22, DEEP, z, z + .03, '3a2014') for z in (1.3, 1.7, 2.1)]; [bottle(k, 1.38 + i * .1, DEEP - .12, z, .3) for i in range(25) for z in (1.33, 1.73)]
    for s in (1, -1):
        at = lambda a, b: (a, b) if s > 0 else (W - b, W - a)
        k.box(*at(0, .10), 0, DEEP, 0, 1.05, '3a2014', 'satin'); k.box(*at(.10, .58), .25, 4.6, .12, .46, '7a2a22', 'satin'); k.box(*at(.10, .22), .25, 4.6, .46, .98, '8a3228', 'satin')
        for y in (.75, 1.75, 2.75, 3.75): x = .98 if s > 0 else W - .98; k.box(x - .33, x + .33, y - .33, y + .33, .52, .76, 'f4f0e8', 'matt'); k.box(x - .05, x + .05, y - .05, y + .05, 0, .52, '1c1410'); k.box(x - .03, x + .03, y - .03, y + .03, .76, .85, 'ffd8a0', 'soft'); k.turned(x + .02, y - .19, [(.11, .762), (.12, .77)], 'fbf8f0', 'gloss', 18); k.turned(x + .02, y + .19, [(.11, .762), (.12, .77)], 'fbf8f0', 'gloss', 18)
        for i, y in enumerate((.7, 1.9, 3.1, 4.2)): k.box(*at(0, .04), y - .3, y + .3, 1.4, 2.05, '2a1a10', 'satin'); k.box(*at(.04, .045), y - .25, y + .25, 1.45, 2.0, some('c8a050 8a9a88 3a5a5a b8583a d8c8a8'.split()), 'satin')
        for y in (1.3, 2.5, 3.65): k.turned(.12 if s > 0 else W - .12, y, [(.07, 1.75), (.10, 1.98)], 'ffd8a0', 'soft', 14)
    for x in (.65, 4.55): put('fancy_picture_frame_01', x, DEEP - .03, 1.5, 0, 1.2); [lamp(k, x, y, 2.98, .10, 'd8d0c0', cord=False) for x in (.95, 2.6, 4.25) for y in (1.2, 3.4)]
def bar(k):
    shell(k, '3a2818', '2c2420', back='4a2c20', ceil='1c1816', tiles=(.12, ('4a3018', 'plank'))); counter(k, 1.4, 5.1, 2.6, 3.2, 1.12, '4a2814', '6a3a1c'); [put('bar_chair_round_01', x, 2.25) for x in (1.8, 2.5, 3.2, 3.9, 4.6)]; [lamp(k, x, 2.8, 2.0, .13, '2a5a3a') for x in (1.8, 2.8, 3.8, 4.8)]; k.box(1.4, 5.1, DEEP - .02, DEEP, 1.1, 2.5, 'f8c880', 'soft')
    for z in (1.15, 1.6, 2.05): k.box(1.4, 5.1, DEEP - .25, DEEP - .03, z - .03, z, '2a1810'); [bottle(k, 1.5 + i * .095, DEEP - .14, z, R.uniform(.26, .34), .035, some('8a4a10 1c3a1c d8b060 c8d0c8 5a1018 b87020'.split())) for i in range(37)]
    [k.tube([(3.0 + i * .12, 2.8, 1.12), (3.0 + i * .12, 2.8, 1.45), (3.0 + i * .12, 2.68, 1.47)], .018, 'e0b050') for i in range(5)]; [table(k, .7, y, '4a2c18') for y in (1.0, 2.8)]; lamp(k, .7, 1.0); lamp(k, .7, 2.8); k.box(.02, .05, 3.6, 4.6, 1.5, 2.1, '3070d8', 'soft')
def pizza(k):
    shell(k, 'c8c0b0', 'f0ece2', back='b8302a', tiles=(.35, ('8a2a24', ''))); tubes(k, 3, 'fff0d8'); counter(k, .9, 5.1, 2.7, 3.4, 1.0, 'd8d8d4', 'e8e8e4', False); k.box(1.2, 4.0, 2.66, 2.7, .5, 1.36, 'ffffff', 'glass'); [board(k, 1.0 + i * 1.35, 2.25 + i * 1.35, 4.0, 2.1, 2.85, 'f8f0d8' if i != 1 else 'b01c1c', '202020' if i != 1 else 'fff0d0', 2, 'soft') for i in range(3)]
    for i in range(6): x = 1.45 + i * .45; k.turned(x, 3.05, [(.19, 1.02), (.2, 1.04), (.185, 1.045)], ['c89048', 'c89048', some('d8a030 c84a20 e0b848'.split())], 'satin', 24); [k.turned(x + .1 * math.cos(a), 3.05 + .1 * math.sin(a), [(.025, 1.047), (.025, 1.052)], 'a02818', 'satin', 8) for a in (0, 1.3, 2.6, 3.9, 5.2)]
    k.box(1.0, 2.6, DEEP - .9, DEEP - .2, .3, 1.75, 'b8bcc0', 'steel'); [k.box(1.1, 2.5, DEEP - .93, DEEP - .9, z, z + .3, '3a3c3e', 'steel') for z in (.7, 1.2)]; [k.box(3.2 + i * .4, 3.55 + i * .4, DEEP - .5, DEEP - .2, 1.0, 1.0 + .045 * n, 'e8dcc0') for i, n in enumerate((14, 9, 17, 6))]
    k.box(0, .35, .4, 2.5, 1.0, 1.05, 'c8c8c4', 'gloss'); [put('wooden_stool_01', .55, y, 0, 0, 1.5) for y in (.8, 1.5, 2.2)]; fridge(k, 4.3, 5.1, DEEP - .7, 1)
def clothes(k):
    shell(k, 'c8b8a0', 'f2eee6', tiles=(.16, ('c0a078', 'plank'))); [lamp(k, x, y, 2.6, .07, 'f0f0f0', 'fff2dc') for x in (1, 2.6, 4.2) for y in (1., 2.6, 4.)]; rail(k, .9, 2.3, 3.4); rail(k, 3.0, 4.6, 3.6, tones='2a3a5a c8d0d8 e8e4dc 1c1c22'.split()); rail(k, 1.5, 3.7, 4.7, 1.9, legs=False); k.box(1.6, 3.6, 1.7, 2.6, .72, .78, 'a87c4c', 'satin'); [k.box(x, x + .06, y, y + .06, 0, .72, '8a6238') for x in (1.65, 3.5) for y in (1.75, 2.5)]
    for i in range(5):
        for j in range(2):
            c = some('d8cfc0 8a2a2a 2a3a5a e8e8e8 6a7a5a c89860 1c1c22'.split()); [k.box(1.72 + i * .37 + R.uniform(-.01, .01), 2.02 + i * .37, 1.8 + j * .4, 2.1 + j * .4, .78 + q * .045, .82 + q * .045, tuple(v * R.uniform(.85, 1.1) for v in c)) for q in range(R.randint(2, 6))]
    s = Kit(); [k.box(0, .35, .8, 3.8, z, z + .03, 'b08a58') for z in (.4, .9, 1.4, 1.9)]; [k.box(.04, .3, y, y + .28, z + .03, z + .03 + .045 * R.randint(1, 5), some('d8cfc0 8a2a2a 2a3a5a e8e8e8 6a7a5a c89860 1c1c22'.split())) for z in (.4, .9, 1.4) for y in np.arange(.85, 3.6, .36)]; put('ornate_mirror_01', 4.75, DEEP - .04, .4, 0, 2.2); put('modern_arm_chair_01', 4.5, 1.9, 0, -.7); put('pachira_aquatica_01', .5, 4.5)
def books(k):
    shell(k, '7a5232', 'e8dcc4', ceil='e8e0d0', tiles=(.13, ('7a5030', 'plank'))); [lamp(k, x, y, 2.3, .15, '2a4a3a') for x in (1.3, 3.0, 4.4) for y in (1.4, 3.2)]; shelves(k, .3, 4.9, 0, .12, 2.6, 8, .28, 'book', '6a4426', turn=1); shelves(k, .3, 4.9, 0, .12, 2.6, 8, .28, 'book', '6a4426', turn=-1); shelves(k, .3, 4.9, 4.6, .12, 2.6, 8, .28, 'book', '6a4426'); shelves(k, 1.3, 3.0, 2.9, .12, 1.2, 4, .28, 'book', '7a5230')
    k.box(1.3, 3.9, 1.3, 2.2, .7, .75, '8a5c34', 'satin'); [k.box(x + .05, x + .27, y, y + .3, .75, .75 + .03 * R.randint(1, 9), some(BRIGHT), 'satin') for x in np.arange(1.35, 3.6, .32) for y in (1.36, 1.78)]; put('modern_arm_chair_01', 4.3, 3.2, 0, -.6)
def pharmacy(k):
    shell(k, 'dcdad4', 'f4f6f6', tiles=(.6, ('d0d0ca', ''))); tubes(k, 4, 'f2faff'); [shelves(k, 1.2, 3.6, W * t - .4, .12, 1.55, 6, .34, 'pack', 'f4f4f2', turn=1) or shelves(k, 1.2, 3.6, W * (1 - t) - .4, .12, 1.55, 6, .34, 'pack', 'f4f4f2', turn=-1) for t in (.33, .67)]; shelves(k, .6, 4.4, 0, .12, 2.2, 7, .3, 'mix', 'f0f0ee', turn=1); shelves(k, .6, 4.4, 0, .12, 2.2, 7, .3, 'pack', 'f0f0ee', turn=-1)
    counter(k, .8, 4.4, 4.0, 4.4, 1.15, 'f0f4f4', 'd0d8d8', False); shelves(k, .6, 4.6, 4.65, 1.2, 2.1, 4, .3, 'pack', 'f4f4f2'); k.box(.3, 4.9, 4.0, 4.06, 2.35, 2.75, '1a7a50', 'soft'); k.box(2.45, 2.75, 3.98, 4.0, 2.5, 2.6, 'ffffff', 'soft'); k.box(2.55, 2.65, 3.98, 4.0, 2.4, 2.7, 'ffffff', 'soft')
def bank(k):
    shell(k, 'b0aca4', 'eceae6', back='22507e', tiles=(.8, ('a8a49c', ''))); tubes(k, 3); counter(k, 1.0, 4.8, 3.8, 4.4, 1.15, '8a6a48', 'e0e0dc'); [k.box(1.0 + i * .95, 1.03 + i * .95, 3.8, 4.4, 1.15, 1.9, 'd0e0e8', 'glass') for i in range(5)]
    for i in range(3): y = .8 + i * .95; k.box(0, .55, y, y + .7, 0, 1.75, '30363c', 'satin'); k.box(.55, .56, y + .15, y + .55, 1.05, 1.4, '80c0ff', 'soft'); k.box(.55, .62, y + .1, y + .6, .85, .9, 'a8acb0', 'steel'); k.box(0, .57, y, y + .7, 1.75, 2.05, '22507e', 'soft')
    [k.tube([(x, 3.0, 0), (x, 3.0, .95)], .025, 'd0d0d0') for x in (1.8, 2.9, 4.0)]; k.box(1.8, 4.0, 2.99, 3.01, .85, .9, '22405e'); put('sofa_02', 4.4, 1.8, 0, -math.pi / 2, .9); put('pachira_aquatica_01', 4.7, .6, 0, 0, .9); k.box(2.0, 3.6, DEEP - .05, DEEP - .01, 2.0, 2.6, 'f0f4f8', 'soft')
def salon(k):
    shell(k, '4a4846', 'f0ece6', tiles=(.45, ('d8d4cc', ''))); tubes(k, 3, 'fff6ea')
    for i in range(4): y = .7 + i * 1.05; k.box(0, .03, y, y + .8, .95, 2.1, 'f0f0f0', 'mirror'); k.box(0, .3, y - .05, y + .85, .8, .85, '2a2a2c', 'gloss'); [bottle(k, .12, y + .1 + q * .09, .85, .2, .028, some(BRIGHT), some(BRIGHT)) for q in range(5)]; k.box(0, .04, y - .06, y - .02, .95, 2.1, 'fff0d8', 'soft'); put('BarberShopChair_01', 1.15, y + .35, 0, -math.pi / 2)
    for i in range(3): y = 1.2 + i * 1.1; k.box(W - .03, W, y, y + .8, .95, 2.1, 'f0f0f0', 'mirror'); put('BarberShopChair_01', W - 1.1, y + .35, 0, math.pi / 2)
    counter(k, 2.0, 3.5, 4.0, 4.4, 1.05, '1c1c1e', 'e8e8e8', False); shelves(k, 1.6, 4.0, 4.65, .9, 2.2, 4, .25, 'bottle', '2a2a2c'); put('potted_plant_02', 3.3, 4.2, 1.05, 0, .7)
def spa(k):
    shell(k, 'b89a80', 'f0dce0', back='c89aa8', ceil='f4f0ee', tiles=(.15, ('b08a68', 'plank'))); [lamp(k, x, y, 2.3, .2, 'f4e8e0', 'fff0e0') for x in (1.2, 2.6, 4.) for y in (1.2, 3.)]
    for i in range(3): x = 1.0 + i * 1.6; k.box(x - .5, x + .5, 1.6, 2.0, .72, .76, 'faf6f4', 'gloss'); k.box(x - .45, x + .45, 1.65, 1.95, 0, .72, 'f0e8e6'); put('modern_arm_chair_01', x, 1.05, 0, math.pi, .85); put('dining_chair_02', x, 2.4); lamp(k, x + .3, 1.8, 1.0, .07, 'f0f0f0', cord=False)
    shelves(k, .4, 4.8, 4.6, .9, 2.4, 9, .2, 'can', 'faf4f4'); [put('ArmChair_01', x, 3.7, 0, 0, .9) for x in (.9, 2.0, 3.1, 4.2)]; put('anthurium_botany_01', .4, 4.3, .5)
def laundry(k):
    shell(k, 'c0c4c4', 'e8eef0', tiles=(.4, ('8aa0a8', ''))); tubes(k, 4, 'f2faff')
    def machine(x, y, z, side): 
        s = Kit(); s.box(x, x + .68, y, y + .7, z, z + 1.0, 'f0f0ee', 'gloss'); n = 24; cx, cz = x + .34, z + .48
        for r, d, c, m in ((.25, .03, 'c0c4c8', 'steel'), (.2, .035, '1a2228', 'gloss')): s.add(m, [(cx + r * math.cos(a), y - d, cz + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, False)], [tuple(range(n))], lin(c))
        s.box(x + .04, x + .64, y - .01, y, z + .82, z + .95, '2a5a8a', 'satin'); s.box(x + .4, x + .6, y - .015, y - .01, z + .85, z + .92, 'a0f0b0', 'soft'); t = .16; s.add('satin', [(cx + t * math.cos(a), y - .04, cz - .05 + t * .7 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9, False)], [tuple(range(9))], some('c8d0e0 b04040 5070a0 e8e0d0'.split()))
        for made, (v, f, c) in s.d.items(): k.add(made, [(a, b, q) if not side else (b, a, q) if side > 0 else (W - b, a, q) for a, b, q in v], f, c[0]); k.d[made][2][-len(c):] = c
    for i in range(7): machine(.05 + i * .73, 4.25, .1, 0); machine(.05 + i * .73, 4.25, 1.12, 0)
    k.box(1.7, 3.5, 1.6, 2.5, .82, .87, 'e8e4d8', 'satin'); [k.box(x, x + .06, y, y + .06, 0, .82, 'a0a0a0', 'steel') for x in (1.75, 3.4) for y in (1.65, 2.4)]; [k.box(1.9 + i * .5, 2.25 + i * .5, 1.8, 2.2, .87, .87 + .05 * n, some('e8e8f0 c0d0e8 e8c8c0'.split())) for i, n in enumerate((4, 2, 6))]
    [put('dining_chair_02', .5, y, 0, math.pi / 2) for y in (1.0, 1.7, 2.4)]; shelves(k, 1., 3., 0, .9, 1.7, 2, .25, 'bottle', 'd8d8d8', turn=-1); board(k, .1, 1.4, 4.24, 2.35, 2.9, 'f4f4f0', '2040a0', 1)
def wine(k):
    shell(k, '6a4a30', 'e8dcc8', ceil='d8ccb8', tiles=(.14, ('7a5030', 'plank'))); [lamp(k, x, y, 2.35, .13, '1c1c1c') for x in (1.3, 2.6, 3.9) for y in (1.3, 3.2)]; shelves(k, .3, 4.9, 0, .2, 2.5, 6, .32, 'wine', '7a5230', turn=1); shelves(k, .3, 4.9, 0, .2, 2.5, 6, .32, 'wine', '7a5230', turn=-1); shelves(k, .3, 4.9, 4.55, .2, 2.5, 6, .32, 'wine', '7a5230'); [put('wine_barrel_01', x, 2.0) for x in (1.8, 3.4)]; [bottle(k, x + dx, 2.0 + dy, .87) for x in (1.8, 3.4) for dx, dy in ((-.15, 0), (0, .1), (.14, -.05), (0, -.15))]; [put('wooden_crate_01', 2.6, 3.1 + i * .45, 0) for i in range(2)]; [bottle(k, 2.3 + i * .12, 3.1, .12) for i in range(6)]
def thrift(k):
    shell(k, 'b0aca0', 'e8e4d4', tiles=(.4, ('9a968a', ''))); tubes(k, 4); [shelves(k, .5, 4.4, a, .1, 2.3, 7, .4, turn=t, frame='c8c8c4') for a, t in ((0, 1), (0, -1))]; shelves(k, 1.3, 3.9, 4.5, .1, 2.4, 7, .4, frame='c8c8c4'); shelves(k, 1.5, 3.7, 2.2, .1, 1.3, 4, .4, frame='b8b8b4'); [carton(k, 1.4 + i * .5, 1.0, 0, .42, .35, R.uniform(.3, .6)) for i in range(6)]; [k.turned(x, 3.2, [(.2, 2.3), (.24, 2.55), (.1, 2.7)], some(BRIGHT), 'gloss') for x in (1., 2., 3., 4.)]
def phones(k):
    shell(k, 'd8d4cc', 'f8f8f8', ceil='fafafa', tiles=(.18, ('c8b090', 'plank'))); tubes(k, 4, 'f8fcff')
    for x in (1.0, 2.6, 4.2): k.box(x - .45, x + .45, 1.2, 3.4, .86, .92, 'c8a878', 'satin'); k.box(x - .38, x + .38, 1.3, 3.3, 0, .86, 'f0ece6'); [(k.box(x - .3 + i * .5, x - .3 + i * .5 + .09, y, y + .17, .925, .935, '101014', 'gloss'), k.box(x - .29 + i * .5, x - .3 + i * .5 + .08, y + .01, y + .16, .935, .937, some('4080e0 e080c0 60d0c0 f0c060'.split()), 'soft')) for i in range(2) for y in np.arange(1.35, 3.2, .32)]
    [k.box(0, .02, y, y + 1.0, 1.2, 1.9, some('3060d0 d04080 20a0a0 e0a030'.split()), 'soft') for y in (.6, 1.9, 3.2)]; [k.box(W - .02, W, y, y + 1.0, 1.2, 1.9, some('3060d0 d04080 20a0a0'.split()), 'soft') for y in (.6, 1.9, 3.2)]; k.box(1.2, 4.0, DEEP - .03, DEEP, 1.2, 2.4, '2a50b8', 'soft'); counter(k, 1.8, 3.4, 4.1, 4.5, 1.0, 'f0f0f0', 'e0e0e0', False)
def office(k):
    shell(k, '7a7c80', 'eceae4', back='c8d0d0'); tubes(k, 3); counter(k, 1.6, 3.8, 3.6, 4.1, 1.1, 'b08a5c', 'f0f0ee'); put('classic_laptop', 3.2, 3.8, 1.0, math.pi, .6); [put('mid_century_lounge_chair', .7, y, 0, math.pi / 2, .85) for y in (1.2, 2.4)]; put('sofa_02', 4.5, 2.0, 0, -math.pi / 2); put('side_table_01', .6, 1.8); put('pachira_aquatica_01', 4.7, 3.7); put('potted_plant_02', 1.9, 3.85, 1.1, 0, .7); [put('fancy_picture_frame_01', x, DEEP - .03, 1.5, 0, 1.5) for x in (1.2, 4.2)]; k.box(2.0, 3.4, DEEP - .06, DEEP - .01, 1.7, 2.3, 'f8f8f4', 'soft')
def empty(k):
    shell(k, '6a665e', 'b8b2a6', ceil='8a867c'); lamp(k, 2.4, 2.5, 2.2, .05, '3a3a3a'); [carton(k, 3.6 + i * .2, 3.2 + i * .4, 0, .5, .4, .4) for i in range(3)]; k.box(.3, 2.2, 4.6, 4.7, 0, 2.2, 'c8a878'); [k.tube([(1.2 + s * .25, 3 + d, 0), (1.2 + s * .15, 3, 1.8)], .025, 'c8a050', 'satin') for s in (-1, 1) for d in (-.4, .4)]; [k.box(1.0, 1.4, 2.7 + z * .15, 2.78 + z * .15, z, z + .03, 'c8a050') for z in (.4, .8, 1.2)]; k.box(3.0, 3.35, 2, 2.35, 0, .38, 'e8e8e8')


# ---- What stands right behind the glass: y from .1 to .7, on a sill .4 m up
SILL = .42
def ledge(k, c='c8b89a'): k.box(0, W, .08, .75, SILL - .05, SILL, c, 'satin')
def show_food(k):
    ledge(k, 'b8bab8'); x = .15
    while x < W - .2:
        t = R.random(); s = R.randint(2, 4)
        if t < .5: c = R.getstate(); w = R.uniform(.16, .26); h = R.uniform(.18, .3); [(R.setstate(c), carton(k, x + w / 2, .3, SILL + q * (h + .003), w, .2, h)) for q in range(s)]; x += w + .03
        elif t < .8: [(can(k, x + .05 + i * .09, .35, SILL + q * .115)) for i in range(4) for q in range(s + 1)]; x += .4
        else: [bottle(k, x + .05 + i * .1, .35, SILL, .3, .045) for i in range(4)]; x += .44
def show_cakes(k):
    ledge(k, 'e8dcc8')
    for i in range(7): x = .4 + i * .73; h = R.choice([.12, .22, .34]); k.turned(x, .4, [(.09, SILL), (.02, SILL + .02), (.02, SILL + h), (.17, SILL + h + .01), (.17, SILL + h + .02)], 'f4f0ec', 'gloss', 24); put(R.choice(['carrot_cake', 'strawberry_chocolate_cake']), x, .4, SILL + h + .02, i, 1.15) if i % 2 else [put('croissant', x + dx, .4 + dy, SILL + h + .02 + dz, dx * 20) for dx, dy, dz in ((-.06, 0, 0), (.06, .02, 0), (0, -.04, .05))]
    put('wicker_basket_01', 1.15, .3, SILL, 0, .9); put('potted_plant_04', 4.95, .4, SILL)
def show_curtain(k):
    z1 = 1.35; k.tube([(0, .3, z1 + .02), (W, .3, z1 + .02)], .012, 'c8a050'); n = 700; a = [(x, .3 + .025 * math.sin(x * 34) + .012 * math.sin(x * 81 + 1), z) for x in np.linspace(0, W, n) for z in (.3, z1)]; k.add('matt', a, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)], lin('e8e0d0')); [put('potted_plant_04', x, .5, z1 - .1, x) for x in (.7, 4.4)]
def show_figures(k):
    k.box(0, W, .05, 1.1, .1, .18, 'f0ece4', 'satin'); tones = [('8a2a2a', '1c1c22', 0), ('b89a70', '2a2a30', 1), ('e8e2d4', '2a3a5a', 2), ('2a4a44', '1c1c22', 0)]
    for i, (c, c2, kind) in enumerate(tones): figure(k, .75 + i * 1.23, .5 + .1 * (i % 2), .18, kind, c, c2, R.uniform(-.4, .4))
def show_gifts(k):
    ledge(k, 'a87c4c'); [k.box(x, x + .4, .25, .6, SILL, SILL + h, 'e8e0d0', 'satin') for x, h in ((.5, .25), (1.9, .45), (3.3, .2), (4.4, .35))]
    for x, h, m in ((.7, .25, 'ceramic_vase_01'), (2.1, .45, 'brass_vase_01'), (3.5, .2, 'ceramic_vase_02'), (4.6, .35, 'ceramic_vase_03'), (1.25, 0, 'tea_set_01'), (1.6, 0, 'ceramic_vase_03'), (2.6, 0, 'potted_plant_04'), (3.05, 0, 'ceramic_vase_01')): put(m, x, .42, SILL + h, x)
    for x in (.2, 2.95, 4.0, 5.0): [k.box(x - .09, x + .09, .3, .33, SILL, SILL + .25, some(BRIGHT), 'satin') for q in range(1)]
def show_bottles(k):
    ledge(k, '7a5230'); [put('wooden_crate_01', x, .45, SILL, 0, .8) for x in (.6, 2.7, 4.6)]; [bottle(k, x, y, SILL + (.14 if any(abs(x - c) < .33 for c in (.6, 2.7, 4.6)) else 0), .33, .04) for x in np.arange(.14, W - .1, .125) for y in (.35, .5)]
def show_care(k):
    ledge(k, 'f4f4f4'); [k.box(x, x + .9, .55, .58, SILL + .1, SILL + 1.25, c, 'satin') for x, c in ((.3, '2a9a6a'), (2.2, 'e8f0f4'), (4.0, '3a78b8'))]; [k.box(x + .15, x + .75, .54, .55, SILL + z, SILL + z + .08, 'ffffff') for x in (.3, 4.0) for z in (.9, .75)]; [k.turned(x + .45, .5, [(.16, SILL + .3), (.2, SILL + .5), (.12, SILL + .62)], 'f0d0b8', 'satin') for x in (2.2,)]
    for x in np.arange(.1, W - .1, .16): [carton(k, x + .06, .3, SILL + q * .16, .12, .1, .155) for q in range(R.randint(1, 3))]
def show_plants(k):
    ledge(k, '8a6a48'); [put(m, x, .4, SILL, x, s) for x, m, s in ((.4, 'potted_plant_02', .8), (1.0, 'potted_plant_04', 1.3), (1.5, 'anthurium_botany_01', .55), (2.2, 'calathea_orbifolia_01', .9), (2.8, 'potted_plant_04', 1.2), (3.3, 'potted_plant_02', .7), (3.9, 'calathea_orbifolia_01', .8), (4.6, 'anthurium_botany_01', .6))]; [k.turned(x, .4, [(.07, SILL), (.1, SILL + .16)], 'b06038') for x in (1.5, 2.2, 3.9, 4.6)]
def show_shoes(k):
    for i in range(6):
        x = .45 + i * .86; h = R.choice([.35, .6, .85]); k.box(x - .18, x + .18, .25, .6, .1, h, 'f0ece6', 'satin'); c = some('6a3418 1a1a1c a8241c d8c8a8 24406a'.split())
        if i % 2:   # a bag
            k.loft([[(x + a * (.17 - .03 * t), .42 + b * (.07 - .02 * t), h + .24 * t) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for t in (0, .1, .9, 1)], [c], 'satin'); k.tube([(x - .09, .42, h + .22), (x - .07, .42, h + .36), (x + .07, .42, h + .36), (x + .09, .42, h + .22)], .009, c, 'satin')
        else:
            for s in (-.07, .07): k.loft([[(x + s + .037 * w * math.cos(a), .42 + dy , h + .012 + z * (.5 + .5 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 12, False)] for dy, w, z in ((-.13, .5, .03), (-.10, .95, .045), (-.03, 1., .06), (.03, .9, .10), (.08, .85, .115), (.12, .6, .11))], [c], 'gloss')
def show_tools(k):
    ledge(k, 'c8c8c4'); shelves(k, .1, 5.1, .3, SILL + .02, SILL + .72, 2, .3, frame='d8d8d4')
    for i in range(6): lamp(k, .5 + i * .85, .4, 2.35, .14, R.choice(BRIGHT))
def show_seats(k):   # a bar along the window with stools, cups
    k.box(0, W, .1, .42, 1.0, 1.05, '9a6a3c', 'satin'); [put('bar_chair_round_01', .6 + i * .8, .75, 0, i) for i in range(6)]; [k.turned(x, .28, [(.03, 1.05), (.042, 1.13)], 'f8f8f4', 'gloss') for x in (.7, 1.55, 3.1, 4.5)]; put('potted_plant_04', 2.3, .28, 1.05); put('potted_plant_04', 5.0, .28, 1.05); put('classic_laptop', 3.75, .28, .97, 3.1, .5)


# ---- For outside: a grocer's sloping boxes seen from above, and flowers
def fruit(k):
    from itertools import product
    kinds = ['food_apple_01', 'lemon', 'food_avocado_01', 'food_lime_01', 'food_pomegranate_01', 'food_kiwi_01', 'yellow_onion', 'sweet_potato', 'bananas', 'food_pears_asian_01']; k.box(0, W, .0, .02, 0, H, '3a2a18')
    for n, (i, j) in enumerate(product(range(5), range(2))):
        x0, z0 = i * W / 5, j * H / 2; name = kinds[n]; [k.box(*b, 'a8845a') for b in ((x0, x0 + W / 5, -.10, 0, z0, z0 + .04), (x0, x0 + W / 5, -.10, 0, z0 + H / 2 - .04, z0 + H / 2), (x0, x0 + .035, -.10, 0, z0, z0 + H / 2), (x0 + W / 5 - .035, x0 + W / 5, -.10, 0, z0, z0 + H / 2))]; s = 2.1 if name != 'bananas' else 1.6; d = .165 if name != 'bananas' else .30
        for a in np.arange(x0 + .1, x0 + W / 5 - .06, d):
            for q, b in enumerate(np.arange(z0 + .1, z0 + H / 2 - .06, d * .9)):
                for lay in range(2): put(name, a + (q + lay) % 2 * d * .5 + R.uniform(-.01, .01), -.05 - lay * .06, b - .05 + R.uniform(-.01, .01), R.uniform(0, 6), s * R.uniform(.92, 1.08), part=R.randint(0, 3))
def flowers(k):   # six buckets of bunches
    for i in range(6):
        x = .43 + i * .87; k.turned(x, .4, [(.22, 0), (.30, .75), (.31, .78)], ['3a4a44', '3a4a44'], 'satin', 24); tone = [lin(c) for c in (['e02850', 'f06080'], ['f8d020', 'f8a010'], ['f8f4ec', 'f0e8d8'], ['f090b0', 'e85080'], ['8a40b0', 'b070d0'], ['f06020', 'f89040'])[i]]
        for q in range(75):
            a, r = R.uniform(0, 6.28), .46 * math.sqrt(R.random()); top = (x + r * math.cos(a), .4 + r * math.sin(a) * .6, 2.05 - r * r * 2.2 + R.uniform(-.25, .2)); k.tube([(x + r * .3 * math.cos(a), .4, .6), top], .012, '3a6a28', 'matt', 5); c = R.choice(tone)
            for ring_, (rr, up) in enumerate(((.105, 0), (.075, .025), (.04, .045))): k.loft([[(top[0] + rr * w * math.cos(t), top[1] + rr * w * math.sin(t), top[2] + up + z + .02 * math.sin(t * 5)) for t in np.linspace(0, 2 * math.pi, 15, False)] for w, z in ((.2, -.03), (.8, 0), (1, .035))], [tuple(v * (1 - .16 * ring_) for v in c)], 'matt', False)
            for _ in range(3): b = R.uniform(0, 6.28); z = R.uniform(1.0, 1.9); p = (x + r * .8 * math.cos(a), .4 + r * .5 * math.sin(a), z); k.add('matt', [p, (p[0] + .12 * math.cos(b), p[1] + .05, z + .07), (p[0] + .24 * math.cos(b), p[1] + .06 * math.sin(b), z + .05), (p[0] + .12 * math.cos(b), p[1] - .05, z - .02)], [(0, 1, 2, 3)], tuple(v * R.uniform(.7, 1.3) for v in lin('3f7a2c')))


ROOMS = [deli, market, cafe, restaurant, bar, pizza, clothes, books, pharmacy, bank, salon, spa, laundry, wine, thrift, phones, office, empty]
SHOWS = [show_food, show_cakes, show_curtain, show_figures, show_gifts, show_bottles, show_care, show_plants, show_shoes, show_tools, show_seats, fruit, flowers]


def draw(f):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    R.seed(f.__name__); s = bpy.context.scene; show = f in SHOWS; k = Kit(); f(k); k.done(); c = bpy.data.cameras.new('c'); c.sensor_width = 36; c.lens = 36 * BACK / W; o = bpy.data.objects.new('c', c); o.location = (W / 2, -BACK, H / 2); o.rotation_euler = (math.pi / 2, 0, 0); s.collection.objects.link(o); s.camera = o
    if s.world is None: s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True
    b = s.world.node_tree.nodes.get('Background') or s.world.node_tree.nodes.new('ShaderNodeBackground'); b.inputs[0].default_value = (.75, .85, 1, 1); b.inputs[1].default_value = .55 if show else .25
    if show:
        for at, e, z in (((W / 2, -2.5, 3.6), 260, 4.), ((W / 2, 2.2, 2.9), 60, 3.)): l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.size = z; l.color = (1, .95, .87); q = bpy.data.objects.new('a', l); q.location = at; q.rotation_euler = (Vector((W / 2, .4, .8)) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(q)
    r = s.render; r.engine = 'CYCLES'; s.cycles.samples = int(os.environ.get('SPP', '64')); s.cycles.use_denoising = True; s.cycles.max_bounces = 5; r.resolution_x, r.resolution_y = PX; r.film_transparent = show and f is not fruit; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA' if show else 'RGB'; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = float(os.environ.get('EV', '.6')); r.filepath = f'{WORK}/{f.__name__}.png'; bpy.ops.render.render(write_still=True)
    if not show:   # how far in each thing is, 0 at the window to 255 at the back wall
        d = bpy.context.evaluated_depsgraph_get(); w, h = 256, 152; far = np.full((h, w), 255, np.uint8); eye = Vector((W / 2, -BACK, H / 2))
        for y in range(h):
            for x in range(w):
                way = Vector(((x + .5) / w * W - W / 2, BACK, H / 2 - (y + .5) / h * H)).normalized(); hit, at, *_ = s.ray_cast(d, eye + way * BACK * .98, way)
                if hit: far[y, x] = max(0, min(255, round(at.y / DEEP * 255)))
        from PIL import Image
        Image.fromarray(far).save(f'{WORK}/{f.__name__}_far.png')


if __name__ == '__main__':
    os.makedirs(WORK, exist_ok=True); want = sys.argv[3:]
    for f in ROOMS + SHOWS:
        if not want or f.__name__ in want: draw(f)
