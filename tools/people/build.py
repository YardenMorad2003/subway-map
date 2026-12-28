#!/usr/bin/env python3
"""Makes the people of the streets: site/data/person-shapes.json and person-light.webp.

Reads MakeHuman's body, clothes and hair (CC0; fetch.sh loads them), dresses and poses them (dress.py), and makes each small: a near and a middle version of 15 outfits and 16 heads, which any
outfit of the same build can carry, and 5 whole people for far away. What the small shapes lose (seams, folds, faces, the shade in corners) is caught in one grey picture for all. No real person is behind any of them.
    PEOPLE=/tmp/mh python3 tools/people/build.py [--look /tmp/people.jpg]
"""
import base64
import concurrent.futures as cf
import json
import os
import pickle
import sys
import zlib

import numpy as np
import pymeshlab
import xatlas
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

import dress as d
import human as h
from rays import Rays, normals

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../site/data/'); KEEP = os.environ.get('KEEP', '/tmp/people-made/'); WIDE, HIGH = 1024, 1024
NEAR = {'top': 640, 'low': 380, 'shoe': 190, 'skin': 300, 'extra': 130}; MIDDLE = {'top': 250, 'low': 120, 'shoe': 48, 'skin': 84, 'extra': 36}; FAR = {'top': 48, 'low': 34, 'shoe': 12, 'skin': 16, 'extra': 8}
FARS = {'trousers': ('field', 'crop'), 'coat': ('overcoat', 'cap'), 'skirt': ('dress', 'long'), 'woman': ('top', 'tail'), 'child': ('child', 'boy')}; NAMES = {v: k for k, v in d.KIND.items()}


class Scene:
    """Several shapes in one, to send rays at."""
    def __init__(self, shapes):
        self.shapes = shapes; o = np.cumsum([0] + [len(s.V) for s in shapes]); self.V = np.concatenate([s.V for s in shapes]); self.F = np.concatenate([s.F + k for s, k in zip(shapes, o)]); self.W = np.concatenate([s.W for s in shapes])
        self.own = np.concatenate([np.full(len(s.F), i) for i, s in enumerate(shapes)]); self.first = np.cumsum([0] + [len(s.F) for s in shapes]); self.rays = Rays(self.V, self.F); self.N = normals(self.V, self.F)
    def spot(self, f, b):
        l, w, a, fold, kind = np.ones(len(f)), np.zeros(len(f), int), np.ones(len(f)), np.zeros(len(f)), np.zeros(len(f), int)
        for i, s in enumerate(self.shapes):
            m = self.own[f] == i
            if m.any(): l[m], w[m], a[m] = s.spot(f[m] - self.first[i], b[m]); fold[m] = s.fold; kind[m] = s.kind
        return l, w, a, fold, kind
    def hit(self, o, way, far):
        """What a ray meets first that is solid, looking through the gaps between hairs: triangle or -1, place in it."""
        o = o.copy(); F, B, left = np.full(len(o), -1), np.zeros((len(o), 3)), np.full(len(o), far); go = np.arange(len(o))
        for _ in range(7):
            f, t, b = self.rays.cast(o[go], way[go], left[go]); on = f >= 0; go, f, t, b = go[on], f[on], t[on], b[on]
            if not len(go): break
            clear = self.spot(f, b)[2] < .45; F[go[~clear]] = f[~clear]; B[go[~clear]] = b[~clear]; go, t = go[clear], t[clear]; o[go] += way[go] * (t + 2e-4)[:, None]; left[go] -= t + 2e-4; go = go[left[go] > 0]
        return F, B


def around(n, up=-1.):
    """Directions spread evenly over a ball."""
    i = np.arange(n) + .5; y = 1 - 2 * i / n; a = np.pi * (1 + 5 ** .5) * i; r = np.sqrt(1 - y * y); D = np.stack([r * np.cos(a), y, r * np.sin(a)], -1); return D[D[:, 1] > up]


def shown(S):
    """Which triangles can be seen from outside, and those next to them."""
    D = around(90, -.35); c = S.V[S.F].mean(1); n = np.cross(S.V[S.F[:, 1]] - S.V[S.F[:, 0]], S.V[S.F[:, 2]] - S.V[S.F[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; seen = np.zeros(len(c), bool)
    for v in D: m = np.where(~seen & (n @ v > .08))[0]; seen[m] = S.rays.free(c[m] + n[m] * 1e-3, np.broadcast_to(v, (len(m), 3)), 4.)
    for _ in range(2): on = np.zeros(len(S.V), bool); on[S.F[seen]] = 1; seen |= on[S.F].any(1)
    return seen


def hidden(S, kinds):
    """Skin that lies under cloth: it is left out, or it would come through when someone moves."""
    m = np.where(kinds == d.KIND['skin'])[0]; c = S.V[S.F[m]].mean(1); n = S.N[S.F[m]].mean(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; a = np.cross(n, [.3, .9, .2]); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(n, a); under = np.zeros(len(m), int)
    for v in (n, n + a, n - a, n + b, n - b): f, _, _ = S.rays.cast(c + n * 5e-4, v / np.linalg.norm(v, axis=1, keepdims=True), np.full(len(m), .07)); under += (f >= 0) & (kinds[np.maximum(f, 0)] != d.KIND['skin'])
    out = np.zeros(len(kinds), bool); out[m] = under >= 4; on = np.zeros(len(S.V), bool); on[S.F[m[under < 4]]] = 1; out[m] &= ~on[S.F[m]].any(1); return out   # but keep a rim of it, so that no gap shows at the edge


def fewer(V, F, count, weight=None, edge=2., small=0):
    """The same surface with about `count` triangles."""
    m = pymeshlab.MeshSet(verbose=False); u, i = np.unique(F, return_inverse=True); more = {} if weight is None else {'v_scalar_array': weight[u].astype(float)}; m.add_mesh(pymeshlab.Mesh(V[u], i.reshape(-1, 3), **more))
    m.meshing_merge_close_vertices(threshold=pymeshlab.PureValue(2e-4)); m.meshing_remove_duplicate_faces(); m.meshing_remove_null_faces()
    if small: m.meshing_remove_connected_component_by_diameter(mincomponentdiag=pymeshlab.PureValue(small))
    for k, shape in enumerate((.35, .1, .05, 0)):   # first with care, then with less
        if m.current_mesh().face_number() > count * (1.04 if k else 1): m.meshing_decimation_quadric_edge_collapse(targetfacenum=int(count), qualitythr=shape, preserveboundary=False, boundaryweight=edge, preservenormal=k < 2, optimalplacement=True, planarquadric=True, planarweight=.0008, qualityweight=weight is not None and k < 2)
        if k == 1 and m.current_mesh().face_number() > count * 1.04: m.meshing_merge_close_vertices(threshold=pymeshlab.PureValue(.004)); m.meshing_remove_duplicate_faces(); m.meshing_remove_null_faces()
    m.meshing_remove_unreferenced_vertices(); q = m.current_mesh(); return q.vertex_matrix(), q.face_matrix()


def tucked(S, kinds, V, F, over):
    """Skin, or trousers, drawn a little inwards where the clothes of these kinds lie over it."""
    n = normals(V, F); f, _, _ = S.rays.cast(V - n * .004, n, np.full(len(V), .05)); return V - n * (.012 * ((f >= 0) & np.isin(kinds[np.maximum(f, 0)], [d.KIND[k] for k in over])))[:, None]


def neck(V):
    """The end of the body's neck, drawn in a little so that it goes inside the neck of any head."""
    r = V[:, [0, 2]] - [.005, 0]; n = np.linalg.norm(r, axis=1, keepdims=True); V = V.copy(); V[:, [0, 2]] -= r / (n + 1e-9) * (.013 * d.soft(1.474, 1.500, V[:, 1]) * (n[:, 0] < .11))[:, None]; return V


def two(W):
    """The two bones that matter most to each corner, and how much the first of them does, 128 to 255."""
    W = W[:, :len(h.BONES)] + sum_fingers(W); i = np.argsort(-W, 1)[:, :2]; a, b = np.take_along_axis(W, i, 1).T; return i, np.round(255 * a / np.maximum(a + b, 1e-9)).astype(int)


def sum_fingers(W):
    out = np.zeros((len(W), len(h.BONES)))
    for s in h.SIDES: out[:, h.BONES.index('hand.' + s)] = W[:, [h.ALL.index(b) for b in h.FINGERS if b.endswith(s)]].sum(1)
    return out


def weights(S, V, F):
    """The bones of new corners: those of the nearest old surface that faces the same way, so that a sleeve does not follow the coat beside it."""
    N = S.N[S.F].mean(1); n = normals(V, F); t = cKDTree(np.concatenate([S.V[S.F].mean(1), N * .05], 1)); _, i = t.query(np.concatenate([V, n * .05], 1), k=4); return S.W[S.F[i]].mean(2).mean(1)


def apart(F, B):
    """Leaves out triangles that join a forearm to the trunk."""
    top = B[0][:, 0]; arm = np.isin(top, [h.BONES.index(b) for b in h.BONES if b[:4] in ('fore', 'hand')]); trunk = np.isin(top, [h.BONES.index(b) for b in h.BONES if b in ('pelvis', 'waist', 'chest') or b[:4] in ('thig', 'shin')]); return F[~(arm[F].any(1) & trunk[F].any(1))]


def made(what):
    """The full shape and its small versions: {part: (corners, triangles, bones)}."""
    kind, name = what; file = KEEP + kind + '-' + name + '.pickle'; os.makedirs(KEEP, exist_ok=True)
    if os.path.exists(file) and os.path.getmtime(file) > os.path.getmtime(d.__file__): return pickle.load(open(file, 'rb'))
    out = {}
    if kind == 'outfit':
        s = d.outfits()[name](); S = Scene(s.shapes); kinds = np.array([q.kind for q in s.shapes])[S.own]; see = shown(S) & ~hidden(S, kinds); sexes = 'child' if name == 'child' else s.sex
        for size, plan in (('near', NEAR), ('middle', MIDDLE), ('far', FAR)):
            for k, n in plan.items():
                m = see & (kinds == d.KIND[k])
                if m.sum() < 8: continue
                if k == 'skin':   # hands need more than legs
                    c = S.V[S.F].mean(1); hand = (abs(c[:, 2]) > .17) & (c[:, 1] < .92); tag = np.where(hand, 1, 0); bits = [(m & (tag == 1), n * .62), (m & (tag == 0), n * .38 if name not in ('dress', 'office', 'tee', 'top') else n * .75)]
                else: bits = [(m, n)]
                got = [fewer(S.V, S.F[q], c, small={'near': .06 if k == 'skin' else .012, 'middle': .05, 'far': .09}[size]) for q, c in bits if q.sum() > 6]; got = [g for g in got if len(g[1])]
                if k == 'skin': got = [(neck(tucked(S, kinds, g[0], g[1], ('top', 'low', 'shoe', 'extra'))), g[1]) for g in got]
                if k == 'low': got = [(tucked(Scene([q for q in s.shapes if q.kind != d.KIND[k]]), np.concatenate([np.full(len(q.F), q.kind) for q in s.shapes if q.kind != d.KIND[k]]), g[0], g[1], ('top',)), g[1]) for g in got]
                if not got: continue
                V = np.concatenate([g[0] for g in got]); o = np.cumsum([0] + [len(g[0]) for g in got]); F = np.concatenate([g[1] + i for g, i in zip(got, o)]); B = two(weights(Scene([q for q in s.shapes if q.kind == d.KIND[k]]), V, F)); out[size, k] = V, apart(F, B), B
        rough = None
    else:
        sexes, parts, (v, f, W), (eye, mouth) = d.head(name); S = Scene(parts); care = 1 + 5 * d.soft(eye[0] - .075, eye[0] - .03, v[:, 0]) * d.soft(eye[1] - .11, eye[1] - .09, v[:, 1]) * d.soft(eye[1] + .05, eye[1] + .03, v[:, 1]); base = fewer(v, f, 14000); rough = base; tree = cKDTree(v)
        for size, n in (('near', 840), ('middle', 300), ('far', 44)): V, F = fewer(v, f, n, care, .3) if size == 'near' else fewer(*base, n, None, .3, .05); k = d.pieces(F, len(V)); F = F[np.bincount(k)[k] > n * .1]; base = (V, F) if size == 'near' else base; out[size, 'face'] = V, F, two(W[tree.query(V)[1]])
        hat = [q for q in parts if q.kind == d.KIND['extra']]
        if hat:   # which triangles are the hat
            for size in ('near', 'middle', 'far'):
                V, F, B = out[size, 'face']; g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-12; c = V[F].mean(1); t, _ = S.hit(c + g * .02, -g, .06); on = (t >= 0) & (np.array([q.kind for q in parts])[S.own[np.maximum(t, 0)]] == d.KIND['extra'])
                for k, m in (('face', ~on), ('extra', on)): u, i = np.unique(F[m], return_inverse=True); out[size, k] = V[u], i.reshape(-1, 3), (B[0][u], B[1][u])
    pickle.dump((sexes, out, rough), open(file, 'wb')); return sexes, out, rough


def crease(p):
    """Folds of cloth, -1 to 1: most at the elbows, knees, waist and hem of the trousers."""
    x, y, z = p.T; s = np.sign(z); r = np.sin(31 * y + 9 * s + 2.2 * np.sin(17 * z + 3 * s) + 2.6 * np.sin(13 * x + 4 * y)) + .7 * np.sin(57 * y + 21 * x * s + 2 * np.sin(23 * z + 1) + s) + .8 * np.sin(24 * x + 27 * z + 9 * y + 2 * np.sin(19 * y))
    near = lambda a, w: np.exp(-((y - a) / w) ** 2); arm = abs(z) > .185; e = .38 + .62 * np.where(arm, np.maximum(near(1.14, .09), .7 * near(.95, .05)), np.maximum.reduce([near(.50, .09), .8 * near(.90, .08), .9 * near(.14, .07), .55 * near(1.10, .07)])); return np.tanh(r * .9) * e


def baked(job):
    """The picture of one shape: how light each texel is, which colour it takes, and where there is anything."""
    what, texels = job; kind, name = what; _, out, rough = made(what)
    if kind == 'outfit': s = d.outfits()[name](); shapes = s.shapes
    else: shapes = d.head(name)[1] if False else pickle_parts(name)
    S = Scene(shapes); groups = {k: Scene([q for q in shapes if NAMES[q.kind] == k]) for k in {NAMES[q.kind] for q in shapes}}; D = around(110); got = []
    for size, k, at, P, N in texels:
        G = groups[k]; f, b = G.hit(P + N * .022, -N, .05); miss = f < 0
        if miss.any(): f2, b2 = G.hit(P[miss] + N[miss] * .06, -N[miss], .13); f[miss], b[miss] = f2, b2
        ok = f >= 0; l, w, _, fold, _ = G.spot(np.maximum(f, 0), b); p = (G.V[G.F[np.maximum(f, 0)]] * b[..., None]).sum(1); n = (G.N[G.F[np.maximum(f, 0)]] * b[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; n[(n * N).sum(1) < 0] *= -1; p[~ok], n[~ok] = P[~ok], N[~ok]
        light = np.where(ok, l, 1) * (1 + .15 * fold * crease(p)) * np.clip((.62 + .38 * n[:, 1]) / (.62 + .38 * N[:, 1]), .72, 1.3) ** .8
        open_, full = np.zeros(len(p)), np.zeros(len(p))   # how much of the sky it sees
        for v in D: c = n @ v; m = np.where(c > .05)[0]; g = c[m] * (.55 + .45 * v[1]); full[m] += g; open_[m] += g * S.rays.free(p[m] + n[m] * 2.5e-3, np.broadcast_to(v, (len(m), 3)), .45)
        a = open_ / np.maximum(full, 1e-9); got.append((at, light * (.40 + .60 * a ** .8) if k != 'face' else light * (.55 + .45 * a), np.where(ok, w, 1 if k == 'face' else 0) / 2))
    return got


def pickle_parts(name):
    file = KEEP + 'parts-' + name + '.pickle'
    if not os.path.exists(file) or os.path.getmtime(file) < os.path.getmtime(d.__file__):
        parts = d.head(name)[1]; pts = []
        for q in parts:   # as plain numbers: what the picture says at many spots cannot be kept, so keep the picture small
            pts.append(q)
        return parts
    return pickle.load(open(file, 'rb'))


def main():
    jobs = [('outfit', n) for n in d.outfits()] + [('head', n) for n in d.heads()]
    with cf.ProcessPoolExecutor(4) as pool:
        shapes = dict(zip(jobs, pool.map(made, jobs))); at = xatlas.Atlas(); order = []
        for w, (_, out, _) in shapes.items():
            for (size, k), (V, F, B) in out.items():
                if size == 'near' and len(F): at.add_mesh((V * (2.3 if w[0] == 'head' and k == 'face' else 1.5 if w[0] == 'head' else 1)).astype(np.float32), F.astype(np.uint32)); order.append((w, size, k))
        c, p = xatlas.ChartOptions(), xatlas.PackOptions(); c.max_iterations = 3; c.normal_deviation_weight = .5; c.normal_seam_weight = 1.; c.max_cost = 24.; p.padding = 2; p.resolution = WIDE; p.bilinear = True; p.rotate_charts = True
        p.texels_per_unit = float(os.environ.get('DENSE', 92)); at.generate(c, p); print('texels in a metre', round(p.texels_per_unit), 'pages', at.atlas_count, at.width, at.height, 'used', [round(at.get_utilization(i), 2) for i in range(at.atlas_count)], 'charts', at.chart_count)
        TALL = at.height * at.atlas_count; L, M, on = np.zeros((TALL, WIDE)), np.zeros((TALL, WIDE)), np.zeros((TALL, WIDE), bool); texels = {}; flat = {}
        for i, (w, size, k) in enumerate(order):
            old, F, uv = at.get_mesh(i); page = at.get_mesh_vertex_assignment(i); page = np.asarray(page[0] if isinstance(page, tuple) else page).astype(int); V, _, B = shapes[w][1][size, k]; uv = uv * [at.width, at.height] + np.stack([np.zeros(len(uv)), page * at.height], -1); V = V[old]; B = B[0][old], B[1][old]; N = normals(shapes[w][1][size, k][0], shapes[w][1][size, k][1])[old]; F = F.astype(int); flat[w, size, k] = V, F, B, uv
            tri, bary, xy = texel(uv, F); texels.setdefault(w, []).append((size, k, xy, (V[F[tri]] * bary[..., None]).sum(1), unit((N[F[tri]] * bary[..., None]).sum(1))))
        for g in pool.map(baked, texels.items()):
            for xy, l, w in g: L[xy[:, 1], xy[:, 0]], M[xy[:, 1], xy[:, 0]], on[xy[:, 1], xy[:, 0]] = l, w, 1
    pickle.dump((shapes, order, flat, L, M, on), open(KEEP + 'all.pickle', 'wb')); pack(shapes, order, flat, L, M, on)


def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def texel(uv, F):
    """The texels that a surface laid out in the picture covers, a little more than whole ones: triangle, place in it, x and y."""
    T, B, X = [], [], []
    for i, f in enumerate(F):
        a, b, c = uv[f]; lo = np.maximum(np.floor(np.min([a, b, c], 0) - .7), 0).astype(int); hi = np.ceil(np.max([a, b, c], 0) + .7).astype(int); x, y = np.meshgrid(np.arange(lo[0], min(hi[0], WIDE)), np.arange(lo[1], hi[1])); p = np.stack([x.ravel() + .5, y.ravel() + .5], -1); s = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(s) < 1e-9: continue
        v = ((p[:, 0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (p[:, 1] - a[1])) / s; w = ((b[0] - a[0]) * (p[:, 1] - a[1]) - (p[:, 0] - a[0]) * (b[1] - a[1])) / s; q = np.stack([1 - v - w, v, w], -1); r = .75 * max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / abs(s); m = q.min(1) > -r; q = q[m].clip(0); T.append(np.full(m.sum(), i)); B.append(q / q.sum(1, keepdims=True)); X.append(p[m].astype(int))
    return np.concatenate(T), np.concatenate(B), np.concatenate(X)


def pack(shapes, order, flat, L, M, on):
    H = int(-(-(max(np.where(on.any(1))[0]) + 3) // 16) * 16); L, M, on = L[:H], M[:H], on[:H]
    i = ndimage.distance_transform_edt(~on, return_indices=True, return_distances=False); L, M = L[i[0], i[1]], ndimage.median_filter(M[i[0], i[1]], 3);
    # Two grey pictures: how light it is, and which colour. site/js/person-shapes.js puts them in two channels.
    grey = lambda a: Image.fromarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)); grey(L / 2).save(SITE + 'person-light.webp', quality=int(os.environ.get('Q', 42)), method=6); soft = lambda a: ndimage.gaussian_filter(a.astype(float), .75); grey(np.round((soft(M > .25) + soft(M > .75)) * 7) / 14).convert('RGB').save(SITE + 'person-dyes.webp', lossless=True, quality=100, method=6)
    head = {'high': H, 'rigs': {s: {'at': np.round(d.rig(s).at[:len(h.BONES)], 4).tolist(), 'toe': np.round(d.rig(s).to[h.BONES.index('toe.l')], 4).tolist()} for s in ('male', 'female', 'child')}, 'outfits': {}, 'heads': {}, 'far': {}}
    streams = [[] for _ in range(7)]
    def add(parts):
        """Writes a shape: [corners, triangles]. Its corners come in the order the triangles first use them. A corner is guessed from the triangle across the edge, and only the difference is kept.
        Streams: how far back the same corner of the body was (0 if new); x, y and z in millimetres, low and high bytes; the place in the picture (half texels) or light and colour, the same way; two bones and kind; how much the first bone does; triangles."""
        V = np.concatenate([p[0] for p in parts]); o = np.cumsum([0] + [len(p[0]) for p in parts]); F = np.concatenate([p[1] + k for p, k in zip(parts, o)]); I = np.concatenate([p[2][0] for p in parts]); K = np.concatenate([p[2][1] for p in parts]); U = np.concatenate([p[3] for p in parts]); kind = np.concatenate([np.full(len(p[0]), d.KIND[p[4]]) for p in parts]); F = known_first(near_order(F, kind)); u, first = np.unique(F, return_index=True); u = u[np.argsort(first)]; back = np.zeros(len(V), int); back[u] = np.arange(len(u)); F = back[F]
        P = np.round(V[u] * 1000).astype(int); U = np.round(U[u]).astype(int); K = (K[u] - 128) >> 3; I, kind = I[u], kind[u]; same = {}; top = -1; seam = np.zeros(len(u), int); over, across = {}, {}
        for t, f in enumerate(F.tolist()):
            for n, v in enumerate(f):
                streams[6].append(top + 1 - v)
                if v <= top: continue
                top = v; a, b = [q for q in f[n + 1:] + f[:n] if q < v][:2] if sum(q < v for q in f) > 1 else (next((q for q in f if q < v), max(v - 1, 0)),) * 2; key = (*P[v], *I[v], K[v], kind[v]); s = same.setdefault(key, v); seam[v] = s; streams[0].append(v - s); e = tuple(sorted((seam[a], seam[b])))
                if s == v: r = P[v] - (P[a] + P[b] - P[over[e]] if e in over else (P[a] + P[b]) // 2 if v else 0); streams[1].append(r); streams[3].append(I[v][0]); streams[4].append(I[v][1] * 8 + kind[v]); streams[5].append(K[v])
                e = tuple(sorted((a, b))); streams[2].append(U[v] - (U[a] + U[b] - U[across[e]] if e in across else (U[a] + U[b]) // 2 if v else 0))
            for n in range(3): a, b, c = f[n], f[(n + 1) % 3], f[(n + 2) % 3]; over[tuple(sorted((seam[a], seam[b])))] = seam[c]; across[tuple(sorted((a, b)))] = c
        return [len(u), len(F)]
    def plain(w, size):
        """The parts of a smaller shape. It needs no picture: each corner knows its own light, and each triangle its colour."""
        parts = []
        for k in d.KIND:
            got = shapes[w][1].get((size, k))
            if not got or (w, 'near', k) not in flat: continue
            V, F, (I, K) = got; N = flat[w, 'near', k]; pts = N[0][N[1]]; uvs = N[3][N[1]]; mix = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4]]) / np.array([[3], [6], [6], [6]]); P = np.einsum('ab,tbc->tac', mix, pts).reshape(-1, 3); X = np.einsum('ab,tbc->tac', mix, uvs).reshape(-1, 2).astype(int).clip(0, [WIDE - 1, H - 1]); tree = cKDTree(P); l = L[X[:, 1], X[:, 0]]; m = M[X[:, 1], X[:, 0]]
            light = l[tree.query(V, k=7)[1]].mean(1); which = np.round(np.median(m[tree.query(V[F].mean(1), k=5)[1]], 1) * 2).astype(int); far, back = np.unique(F * 3 + which[:, None], return_inverse=True); v = far // 3; parts.append((V[v], back.reshape(-1, 3), (I[v], K[v]), np.stack([np.clip(light[v] * 127, 0, 255), far % 3], -1), k))
        return parts
    for w, (sex, out, _) in shapes.items():
        e = head['outfits' if w[0] == 'outfit' else 'heads'][w[1]] = {'rig': sex}
        for size in ('near', 'middle'): e[size] = add([(*flat[w, size, k][:3], flat[w, size, k][3] * 2, k) for k in d.KIND if (w, size, k) in flat] if size == 'near' else plain(w, size))
    for name, (o, g) in FARS.items(): head['far'][name] = {'rig': shapes['outfit', o][0], 'far': add(plain(('outfit', o), 'far') + plain(('head', g), 'far'))}
    rows = []
    for a in streams:
        a = np.array(a, int); a = a.reshape(len(a), -1).T
        for q in a: z = (q << 1) ^ (q >> 63) if len(a) > 1 else q; rows += [z & 255, z >> 8] if z.max() > 255 else [z]
    assert len(rows) == 17, len(rows); head['streams'] = [len(r) for r in rows]; data = np.concatenate(rows).astype(np.uint8).tobytes(); z = zlib.compressobj(9, zlib.DEFLATED, -15); z = z.compress(data) + z.flush(); head['data'] = base64.b64encode(z).decode(); json.dump(head, open(SITE + 'person-shapes.json', 'w'), separators=(',', ':'))
    size = {f: os.path.getsize(SITE + f) // 1024 for f in ('person-shapes.json', 'person-light.webp', 'person-dyes.webp')}; size['person-shapes.json gzipped'] = len(zlib.compress(open(SITE + 'person-shapes.json', 'rb').read(), 9)) // 1024
    print('triangles', {k: [e[s][1] for e in head[k].values() for s in ('near', 'middle', 'far') if s in e] for k in ('outfits', 'heads', 'far')}); print('KB', size, 'picture', WIDE, H)


def near_order(F, kind):
    """Triangles one next to the other, so that few corners are worked out twice."""
    left = {i: set(map(int, f)) for i, f in enumerate(F)}; at = {}
    for i, f in left.items():
        for v in f: at.setdefault(v, set()).add(i)
    out, recent = [], []
    while left:
        best = max((i for v in recent for i in at[v]), key=lambda i: sum(3 + (len(recent) - recent.index(v)) * .1 for v in left[i] if v in recent) - .05 * sum(len(at[v]) for v in left[i]), default=None)
        if best is None: best = next(iter(left))
        f = left.pop(best); out.append(best)
        for v in f: at[v].discard(best); recent = [q for q in recent if q != v] + [v]
        recent = recent[-14:]
    return F[out]


def known_first(F):
    """Turns each triangle so that its newest corner comes last."""
    age, out = {}, []
    for f in F.tolist():
        a = [age.get(v, 1e9) for v in f]; n = sum(q == 1e9 for q in a); k = a.index(1e9) if n == 1 else (next(i for i in range(3) if a[i] < 1e9) + 2) % 3 if n == 2 else a.index(max(a)); f = f[(k + 1) % 3:] + f[:(k + 1) % 3]; out.append(f)
        for v in f: age.setdefault(v, len(age))
    return np.array(out)


if __name__ == '__main__':
    if '--pack' in sys.argv: pack(*pickle.load(open(KEEP + 'all.pickle', 'rb')))
    else: main()
