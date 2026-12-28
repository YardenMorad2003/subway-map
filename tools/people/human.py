"""MakeHuman's body, its shapes, clothes and bones, all CC0, as numpy arrays. Used by build.py.

MakeHuman counts in decimetres with x to the body's left, y up and z ahead. We turn that into metres with x ahead, y up and z to the right, as in site/js.
"""
import glob
import gzip
import json
import os
import re

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
SRC = os.environ.get('PEOPLE', '/tmp/mh')   # what fetch.sh has loaded
MP = SRC + '/mpfb/mpfb/data/'


def turn(v):
    """From MakeHuman's axes to ours."""
    v = np.asarray(v, float); return np.stack([v[..., 2], v[..., 1], -v[..., 0]], -1) * .1


def obj(path):
    """Corners, texture corners, and triangles as [three corners], [three texture corners], group."""
    V, T, F, FT, G, g = [], [], [], [], [], ''
    for line in open(path, errors='ignore'):
        p = line.split()
        if not p: continue
        if p[0] == 'v': V.append([float(v) for v in p[1:4]])
        elif p[0] == 'vt': T.append([float(v) for v in p[1:3]])
        elif p[0] in 'go' and len(p) > 1: g = p[1]
        elif p[0] == 'f':
            q = [w.split('/') for w in p[1:]]; a = [int(w[0]) - 1 for w in q]; b = [int(w[1]) - 1 if len(w) > 1 and w[1] else 0 for w in q]
            for i in range(1, len(a) - 1): F.append([a[0], a[i], a[i + 1]]); FT.append([b[0], b[i], b[i + 1]]); G.append(g)
    return np.array(V), np.array(T or [[0, 0]]), np.array(F), np.array(FT), np.array(G)


# --- the body ---
BASE = obj(MP + '3dobjs/base.obj')
_seen = {}


def target(name):
    """Which corners a shape moves, and how far."""
    if name not in _seen:
        i, d = [], []
        for line in gzip.open(MP + 'targets/' + name + '.target.gz', 'rt'):
            p = line.split()
            if len(p) == 4 and p[0] != '#': i.append(int(p[0])); d.append([float(v) for v in p[1:]])
        _seen[name] = np.array(i, int), np.array(d).reshape(-1, 3)
    return _seen[name]


def body(sex='male', age='young', weight=0., muscle=0., tall=0., looks=None, extra=()):
    """All corners of a body in MakeHuman's units. weight, muscle, tall: -1 to 1 round the average; looks: how much of each of MakeHuman's three sets of features; extra: more shapes as (name, how much)."""
    V = BASE[0].copy(); looks = looks or {'caucasian': 1}
    def add(name, k):
        if abs(k) > 1e-3: i, d = target(name); V[i] += d * k
    ages = age if isinstance(age, dict) else {age: 1}
    def split(v, low, mid, high): return {mid: 1 - abs(v), (high if v > 0 else low): abs(v)}
    for a, ka in ages.items():
        for r, kr in looks.items(): add(f'macrodetails/{r}-{sex}-{a}', ka * kr)
        for m, km in split(muscle, 'minmuscle', 'averagemuscle', 'maxmuscle').items():
            for w, kw in split(weight, 'minweight', 'averageweight', 'maxweight').items():
                add(f'macrodetails/universal-{sex}-{a}-{m}-{w}', ka * km * kw)
                if tall: add(f'macrodetails/height/{sex}-{a}-{m}-{w}-{"max" if tall > 0 else "min"}height', ka * km * kw * abs(tall))
    for n, k in extra: add(n, k)
    return V


GROUPS = {k: np.concatenate([np.arange(r[0], r[1] + 1) for r in v]) if v and isinstance(v[0], list) else np.array(v, int) for k, v in json.load(open(MP + 'mesh_metadata/basemesh_vertex_groups.json')).items()}


def joint(V, name): return V[GROUPS['joint-' + name]].mean(0)


# --- bones: few enough to move in a shader, and those of the fingers, which are only bent once, here ---
SIDES = 'lr'
BONES = ['pelvis', 'waist', 'chest', 'neck', 'head'] + [f'{b}.{s}' for s in SIDES for b in ['arm', 'fore', 'hand', 'thigh', 'shin', 'foot', 'toe']]
PARENT = [-1, 0, 1, 2, 3, 2, 5, 6, 0, 8, 9, 10, 2, 12, 13, 0, 15, 16, 17]
FINGERS = [f'f{i}{j}.{s}' for s in SIDES for i in range(1, 6) for j in range(1, 4)]
ALL = BONES + FINGERS


def _own(n):
    """Which of our bones follow one of MakeHuman's."""
    m = re.match(r'(.*?)\.?([LR])?$', n); b, s = m[1], '.' + (m[2] or 'L').lower()
    if b in ('root', 'pelvis', 'spine05'): return {'pelvis': 1}
    if b == 'spine04': return {'pelvis': .35, 'waist': .65}
    if b == 'spine03': return {'waist': 1}
    if b in ('spine02', 'spine01', 'breast', 'clavicle'): return {'chest': 1}
    if b == 'shoulder01': return {'chest': .45, 'arm' + s: .55}
    if b.startswith('neck'): return {'neck': 1}
    if b.startswith('upperarm'): return {'arm' + s: 1}
    if b.startswith('lowerarm'): return {'fore' + s: 1}
    if b == 'wrist' or b.startswith('metacarpal'): return {'hand' + s: 1}
    if b.startswith('finger'): return {f'f{b[6]}{b[8]}{s}': 1}
    if b.startswith('upperleg'): return {'thigh' + s: 1}
    if b.startswith('lowerleg'): return {'shin' + s: 1}
    if b == 'foot': return {'foot' + s: 1}
    if b.startswith('toe'): return {'toe' + s: 1}
    return {'head': 1}


def _weights():
    W = np.zeros((len(BASE[0]), len(ALL)))
    for n, l in json.load(open(MP + 'rigs/standard/weights.default.json'))['weights'].items():
        l = np.array(l)
        if len(l):
            for b, k in _own(n).items(): np.add.at(W[:, ALL.index(b)], l[:, 0].astype(int), l[:, 1] * k)
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


WEIGHTS = _weights()


def joints(V):
    """Where each bone begins, and where it points to, in our axes."""
    at, to = {}, {}; J = lambda n: turn(joint(V, n))
    at['pelvis'] = J('pelvis'); at['waist'] = J('spine-3'); at['chest'] = J('spine-2'); at['neck'] = J('neck'); at['head'] = J('head'); to['head'] = J('head-2')
    for a, b in [('pelvis', 'waist'), ('waist', 'chest'), ('chest', 'neck'), ('neck', 'head')]: to[a] = at[b]
    for s in SIDES:
        l = [J(f'{s}-{n}') for n in ('shoulder', 'elbow', 'hand')]; palm = np.mean([J(f'{s}-finger-{i}-1') for i in range(2, 6)], 0)
        for n, a, b in zip(('arm', 'fore', 'hand'), l, l[1:] + [palm]): at[f'{n}.{s}'], to[f'{n}.{s}'] = a, b
        l = [J(f'{s}-{n}') for n in ('upper-leg', 'knee', 'ankle', 'foot-1')]; tip = J(f'{s}-toe-2-3')
        for n, a, b in zip(('thigh', 'shin', 'foot', 'toe'), l, l[1:] + [tip]): at[f'{n}.{s}'], to[f'{n}.{s}'] = a, b
        for i in range(1, 6):
            for j in range(1, 4): at[f'f{i}{j}.{s}'], to[f'f{i}{j}.{s}'] = J(f'{s}-finger-{i}-{j}'), J(f'{s}-finger-{i}-{j + 1}')
    return np.array([at[b] for b in ALL]), np.array([to[b] for b in ALL])


# --- clothes ---
def material(folder, name):
    """The picture a piece of clothing is painted with."""
    mats = glob.glob(glob.escape(folder) + '/' + (name or '*.mhmat'))
    for m in mats + glob.glob(glob.escape(folder) + '/*.mhmat'):
        for line in open(m, errors='ignore'):
            p = line.split(None, 1)
            if p and p[0] == 'diffuseTexture':
                f = os.path.join(os.path.dirname(m), p[1].strip())
                if os.path.exists(f): return np.asarray(Image.open(f).convert('RGBA'))
    f = [q for q in glob.glob(glob.escape(folder) + '/*.png') if not re.search('normal|bump|spec|thumb|ao|disp', q, re.I)]
    return np.asarray(Image.open(f[0]).convert('RGBA')) if f else np.full((4, 4, 4), 200, np.uint8)


class Garment:
    """A piece of clothing or hair that follows a body: how each corner hangs on three corners of the body."""
    def __init__(self, folder, paint=None):
        folder = SRC + '/packs/' + folder; path = glob.glob(glob.escape(folder) + '/*.mhclo')[0]; refs, scale, gone, mode, ob, mat = [], {}, [], '', None, None
        for line in open(path, errors='ignore'):
            p = line.split()
            if not p or p[0][0] == '#': continue
            if p[0] == 'obj_file': ob = line.split(None, 1)[1].strip()
            elif p[0] == 'material': mat = line.split(None, 1)[1].strip()
            elif p[0] in ('x_scale', 'y_scale', 'z_scale'): scale['xyz'.index(p[0][0])] = int(p[1]), int(p[2]), float(p[3])
            elif p[0] == 'verts': mode = 'v'
            elif p[0] == 'delete_verts': mode = 'd'
            elif mode == 'v' and re.match(r'^\d', p[0]):
                if len(p) == 1: refs.append([int(p[0])] * 3 + [1, 0, 0, 0, 0, 0])
                elif len(p) >= 6: refs.append([float(v) for v in p[:9]] + [0] * (9 - len(p[:9])))
            elif mode == 'd':
                for a, b in re.findall(r'(\d+)(?:\s*-\s*(\d+))?', line): gone.extend(range(int(a), int(b or a) + 1))
        r = np.array(refs, float); self.i, self.w, self.d, self.scale, self.gone = r[:, :3].astype(int), r[:, 3:6], r[:, 6:9], scale, np.array(sorted(set(gone)), int)
        _, self.T, self.F, self.FT, self.G = obj(folder + '/' + ob); self.paint = material(folder, paint or mat); self.name = os.path.basename(folder)

    def on(self, V):
        d = self.d.copy()
        for k, (a, b, l) in self.scale.items(): d[:, k] *= abs(V[a, k] - V[b, k]) / l
        return (V[self.i] * self.w[..., None]).sum(1) + d

    def weights(self): return np.einsum('ijk,ij->ik', WEIGHTS[self.i], self.w / np.maximum(self.w.sum(1, keepdims=True), 1e-9)).clip(0)


def sample(paint, uv):
    """The colours of a picture at texture places, 0 to 1."""
    h, w = paint.shape[:2]; x = (uv[..., 0] % 1 * w).astype(int).clip(0, w - 1); y = ((1 - uv[..., 1] % 1) * h).astype(int).clip(0, h - 1); return paint[y, x] / 255.


# --- one skeleton for all men and one for all women, standing with the arms down, so that one set of movements fits everybody ---
def _unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def between(a, b):
    """The shortest turn from one direction to another, as a matrix."""
    a, b = _unit(a), _unit(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


def about(axis, a):
    x, y, z = _unit(np.asarray(axis, float)); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


TALL = 1.75


class Rig:
    def __init__(self, sex):
        V = body('male' if sex == 'child' else sex, 'child' if sex == 'child' else 'young'); at, to = joints(V); own = turn(V[GROUPS['body']]); k = TALL / np.ptp(own[:, 1]); low = own[:, 1].min(); at = (at - [0, low, 0]) * k; to = (to - [0, low, 0]) * k
        self.k, self.at, self.to, self.turns = k, at.copy(), to.copy(), {}; A, T = self.at, self.to; I = ALL.index
        for s, side in zip(SIDES, (-1, 1)):   # l lies to the left, which is -z
            hip = I('thigh.' + s); p = A[hip].copy()
            for n, d in [('thigh', (.012, -1, -.035 * side)), ('shin', (-.045, -1, -.045 * side))]: i = I(f'{n}.{s}'); l = np.linalg.norm(to[i] - at[i]); A[i] = p; p = p + _unit(np.array(d)) * l; T[i] = p
            i = I('foot.' + s); turn_ = about([0, 1, 0], -.10 * side); d = to[i] - at[i]; d[2] = 0; A[i] = p; p = p + turn_ @ d; T[i] = p; i = I('toe.' + s); d = to[i] - at[i]; d[2] = 0; A[i] = p; T[i] = p + turn_ @ d
            p = A[I('arm.' + s)].copy()
            for n, d in [('arm', (-.06, -1, .15 * side)), ('fore', (.20, -1, .02 * side)), ('hand', (.16, -1, -.10 * side))]: i = I(f'{n}.{s}'); l = np.linalg.norm(to[i] - at[i]); A[i] = p; p = p + _unit(np.array(d)) * l; T[i] = p
            i = I('hand.' + s); H = between(to[I('fore.' + s)] - at[I('fore.' + s)], T[I('fore.' + s)] - A[I('fore.' + s)]); H = between(H @ (to[i] - at[i]), T[i] - A[i]) @ H
            across = _unit(H @ (at[I('f51.' + s)] - at[I('f21.' + s)])) * -side
            for f in range(1, 6):
                p = A[i] + H @ (at[I(f'f{f}1.{s}')] - at[i]); bend = 0
                for j, more in zip((1, 2, 3), (.10, .12, .10) if f == 1 else (.26 + .05 * f, .42, .30)):
                    b = I(f'f{f}{j}.{s}'); bend += more; R = about(across, bend) @ H; self.turns[b] = R; A[b] = p; p = p + R @ (to[b] - at[b]); T[b] = p
            self.turns[i] = H
    def stand(self, V, P, W):
        """Bring corners P (in our axes) of a body V, which hang on the bones by W, into this skeleton."""
        at, to = joints(V); out = np.zeros_like(P); low = turn(V[GROUPS['body']])[:, 1].min(); up = np.array([0, low, 0]); at, to, P = at - up, to - up, P - up
        for b, n in enumerate(ALL):
            w = W[:, b]
            if w.max() < 1e-6: continue
            a, d, D = at[b], to[b] - at[b], self.to[b] - self.at[b]; l, L = np.linalg.norm(d), np.linalg.norm(D); long = n.split('.')[0] in ('arm', 'fore', 'thigh', 'shin', 'neck', 'waist', 'chest')
            R = self.turns[b] if b in self.turns else between(d, D) if long or b >= 5 else np.eye(3); R = R if n not in ('waist', 'chest', 'pelvis', 'head') else np.eye(3); u = d / l
            S = np.eye(3) * self.k; S = S + np.outer(u, u) * (L / l - self.k) if long else S; out += w[:, None] * ((P - a) @ (R @ S).T + self.at[b])
        return out
