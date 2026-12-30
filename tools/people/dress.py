"""Who is made, and what they wear: bodies and heads in full detail, put together from MakeHuman's pieces. build.py makes them small.

A `Shape` holds triangles with, for each corner of each triangle, its place in a picture. Every surface belongs to a KIND, and each kind has three colours that each person brings along; `which` says for a spot of
the picture which of the three it is, so the pictures only keep how light or dark a spot is.
"""
import numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from skimage.measure import marching_cubes

import human as h
from rays import Rays, normals

P = 'makehuman_system_assets/'; C = P + 'clothes/'; HAIR = P + 'hair/'
#        three colours of a kind: see COLOURS in site/js/person-shapes.js
KIND = {'top': 0, 'low': 1, 'skin': 2, 'shoe': 3, 'extra': 4, 'face': 5}
RIGS = {}


def rig(sex):
    if sex not in RIGS: RIGS[sex] = h.Rig(sex)
    return RIGS[sex]


class Shape:
    def __init__(self, V, F, W, kind, uv=None, paint=None, which=None, light=None, fold=0.):
        self.V, self.F, self.W, self.kind, self.fold = V, F, W, KIND[kind], fold; n = len(F)
        self.uv = np.zeros((n, 3, 2)) if uv is None else uv; self.paint = paint
        self.which = which or (lambda rgb, p: np.zeros(len(p), int)); self.light = light
        if paint is not None:   # how light each spot is against the usual for its colour
            f = np.random.default_rng(1).integers(0, n, 20000); rgb = h.sample(paint, self.uv[f].mean(1)); w = self.which(rgb, V[F[f]].mean(1)); a = rgb[:, 3] > .5; l = lum(rgb)
            self.mean = [np.median(l[a & (w == k)]) if (a & (w == k)).sum() > 20 else .5 for k in range(3)]
    def spot(self, f, b):
        """Lightness (1 is usual), which of the three colours, and how solid it is at places in triangles."""
        p = (self.V[self.F[f]] * b[..., None]).sum(1)
        if self.paint is None: w = self.which(np.full((len(f), 4), .5), p); return (np.ones(len(f)) if self.light is None else self.light(None, p, w)), w, np.ones(len(f))
        rgb = h.sample(self.paint, (self.uv[f] * b[..., None]).sum(1)); w = self.which(rgb, p); l = lum(rgb) / np.maximum(np.array(self.mean)[w], .02); return (l if self.light is None else self.light(l, p, w)), w, rgb[:, 3]


def lum(c): return c[..., 0] * .30 + c[..., 1] * .59 + c[..., 2] * .11
def soft(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def pieces(F, n): c = connected_components(coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (n, n)))[1]; return c[F[:, 0]]


class Someone:
    def __init__(self, sex, **about):
        self.sex, self.R, self.V, self.gone, self.shapes = sex, rig(sex if about.get('age') != 'child' else 'child'), h.body(sex, **about), np.zeros(len(h.BASE[0]), bool), []
    def wear(self, name, kind, which=None, light=None, faces=None, edit=None, paint=None, fold=0., hide=True):
        g = h.Garment(name, paint); V = self.R.stand(self.V, h.turn(g.on(self.V)), g.weights()); W = g.weights(); F, uv = g.F, g.T[g.FT]
        if hide: self.gone[g.gone[g.gone < len(self.V)]] = 1
        if faces: m = faces(V[F].mean(1), h.sample(g.paint, uv.mean(1)), pieces(F, len(V))); F, uv = F[m], uv[m]
        if edit: V, W = edit(V.copy(), W.copy(), F); a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); low = np.ptp(V[F][..., 1], axis=1) < 1e-6; F, uv = F[~((a < 1e-9) | low & (V[F][:, 0, 1] < .52))], uv[~((a < 1e-9) | low & (V[F][:, 0, 1] < .52))]
        s = Shape(V, F, W, kind, uv, g.paint, which, light, fold); self.shapes.append(s); return s
    def skin(self, look, low=0., high=1.50):
        """What shows of the body below the head."""
        B = h.BASE; m = B[4] == 'body'; F, FT = B[2][m], B[3][m]; V = self.R.stand(self.V, h.turn(self.V), h.WEIGHTS); y = V[F].mean(1)[:, 1]; ok = ~self.gone[F].all(1) & (y < high) & (y > low)
        # Skin that cloth covers, or that pokes through cloth, goes too (trunk and legs only: a bare arm hangs close beside a dress and must stay).
        cloth = [q for q in self.shapes if q.kind < 2 and len(q.F)]
        if cloth:
            o = np.cumsum([0] + [len(q.V) for q in cloth]); R = Rays(np.concatenate([q.V for q in cloth]), np.concatenate([q.F + k for q, k in zip(cloth, o)])); c = V[F].mean(1); g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-12
            w = h.WEIGHTS[F].mean(1); I = lambda *names: [i for i, b in enumerate(h.ALL) if b.split('.')[0] in names]; legs, trunk = w[:, I('pelvis', 'thigh', 'shin')].sum(1) > .6, w[:, I('pelvis', 'waist', 'chest', 'thigh', 'shin')].sum(1) > .8
            out = R.cast(c + g * .004, g, np.where(legs, .30, .05))[0] >= 0; back = R.cast(c + g * .002, -g, np.full(len(c), .022))[0] >= 0; ok &= ~(trunk & (out | back) & (y < 1.40))
        self.shapes.append(Shape(V, F[ok], h.WEIGHTS, 'skin', B[1][FT[ok]], h.material(h.SRC + '/packs/' + P + 'skins/' + look, None))); return self


def longer(hem, k_from=1.06, flare=.16, out=.012, arms=.35):
    """Turns a jacket into a coat: what lies below the waist is stretched down to `hem`."""
    def edit(V, W, F):
        a = W[:, [h.ALL.index(b) for b in h.ALL if b.split('.')[0] in ('arm', 'fore', 'hand') or b[0] == 'f' and b[1].isdigit()]].sum(1); used = np.zeros(len(V), bool); used[F] = 1; body = used & (a < arms); low = V[body, 1].min(); N = normals(V, F); V += N * out
        t = np.clip((k_from - V[:, 1]) / (k_from - low), 0, 1.02) * body; V[:, 1] = np.where(t > 0, k_from - (k_from - hem) * t, V[:, 1]); c = V[body].mean(0); V[:, 0] += (V[:, 0] - c[0]) * flare * t; V[:, 2] += V[:, 2] * flare * t; return V, sway(V, W, t > 0)
    return edit


def sway(V, W, m, top=.98, share=.62):
    """Cloth below the hips follows both legs, more the nearer it hangs to one and the lower it is."""
    W = W.copy(); I = h.ALL.index; right = soft(-.09, .09, V[:, 2]); k = share * soft(top, top - .30, V[:, 1]); new = np.zeros_like(W); new[:, I('pelvis')] = 1 - k; new[:, I('thigh.r')] = k * right; new[:, I('thigh.l')] = k * (1 - right); mix = (m & (V[:, 1] < top))[:, None]; return np.where(mix, new, W)


def padded(out=.03, rows=.105, deep=.012, up=.05):
    """Turns a sweater into a quilted jacket with a standing collar."""
    def edit(V, W, F):
        N = normals(V, F); arm = W[:, [h.ALL.index(b) for b in ('arm.l', 'fore.l', 'hand.l', 'arm.r', 'fore.r', 'hand.r')]].sum(1); rim = 1 - soft(1.42, 1.50, V[:, 1]) * (np.hypot(V[:, 0], V[:, 2]) < .10); cuff = soft(.90, .95, np.where(arm > .5, V[:, 1], 2))
        V = V + N * (out * (.55 + .45 * (1 - arm)) * np.where(arm > .5, cuff, 1) * (.4 + .6 * rim) + (deep * (abs(np.sin(V[:, 1] / rows * np.pi)) ** .6 - .6)) * rim)[:, None]; hem = (V[:, 1] < 1.02) & (arm < .3); V[hem, 1] -= .045; return V, W
    return edit


def seams(rows=.105): return lambda l, p, w: 1 - .42 * np.exp(-((np.abs((p[:, 1] / rows + .5) % 1 - .5) * rows / .0055) ** 2)) * (p[:, 1] < 1.46)


def inflate(d):
    def edit(V, W, F): return V + normals(V, F) * d, W
    return edit


def hemmed(hem, V, W, F, part=None):
    """Cuts cloth off at a height: what lies lower is moved up to it, and what becomes flat is left out later."""
    V = V.copy(); m = V[:, 1] < hem; V[m if part is None else m & part, 1] = hem; return V


def smoothed(V, F, m, times=12):
    """Takes the crumples out of a part of a surface."""
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(V), len(V))).tocsr(); d = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
    for _ in range(times): V = np.where(m[:, None], V * .4 + (A @ V) / d[:, None] * .6, V)
    return V


def ring(at, rx, rz, r, h_, n=40, m=14, lump=.0, tilt=.0, seed=1, kind='extra', bone='neck'):
    """A scarf or a collar: a soft ring round the neck."""
    q = np.random.default_rng(seed); a = np.linspace(0, 2 * np.pi, n, endpoint=False); b = np.linspace(0, 2 * np.pi, m, endpoint=False); A, B = np.meshgrid(a, b, indexing='ij'); w = 1 + lump * (np.sin(A * 3 + 1) * np.cos(B * 2) + .7 * np.sin(A * 7 + B * 2 + 2))
    V = np.stack([at[0] + np.cos(A) * (rx + np.cos(B) * r * w), at[1] + np.sin(B) * h_ * w - tilt * np.cos(A), np.sin(A) * (rz + np.cos(B) * r * w)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(n), np.arange(m), indexing='ij'); g = lambda i, j: (i % n) * m + j % m
    F = np.concatenate([np.stack([g(i, j), g(i, j + 1), g(i + 1, j + 1)], -1).reshape(-1, 3), np.stack([g(i, j), g(i + 1, j + 1), g(i + 1, j)], -1).reshape(-1, 3)]); W = np.zeros((len(V), len(h.ALL))); W[:, h.ALL.index(bone)] = .5; W[:, h.ALL.index('chest')] = .5; return Shape(V, F, W, kind, fold=.6)


def tail(x, z, top, hem, wide, thick=.02, kind='extra'):
    """The end of a scarf hanging down the front."""
    n = 14; y = np.linspace(top, hem, n); s = np.array([[-1, 0], [-.5, 1], [.5, 1], [1, 0], [.5, -.6], [-.5, -.6]]); V = np.array([[x(v) + q[1] * thick, v, z + q[0] * wide * (1 + .12 * np.sin(v * 30))] for v in y for q in s]); m = len(s); F = []
    for i in range(n - 1):
        for j in range(m): a, b, c, d = i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j; F += [[a, b, c], [a, c, d]]
    e = (n - 1) * m; F += [[e, e + 1, e + 2], [e, e + 2, e + 3], [e, e + 3, e + 4], [e, e + 4, e + 5]]; W = np.zeros((len(V), len(h.ALL))); W[:, h.ALL.index('chest')] = 1; return Shape(V, np.array(F), W, kind, fold=.4)


# --- what is what in the pictures ---
flat = lambda l, p, w: np.ones(len(p))
soften = lambda k: (lambda l, p, w: 1 + (np.clip(l, 0, 2) - 1) * k)
def suit(rgb, p):   # 0 cloth, 1 shirt, 2 tie
    r = rgb[:, :3]; l = lum(rgb); y, z = p[:, 1], abs(p[:, 2]); v = (p[:, 0] > .02) & (z < np.interp(y, [1.13, 1.20, 1.44, 1.52], [.012, .045, .085, .10])); tie = v & (z < np.interp(y, [1.14, 1.36, 1.405, 1.43, 1.47], [.034, .026, .014, .020, .022])) & ((l > .20) | (r[:, 0] > r[:, 1] * 1.3)); return np.where(tie, 2, np.where((l > .45) & (v | (y > 1.46) | (y < 1.0)), 1, 0))
def shirted(rgb, p): r = rgb[:, :3]; return np.where((r[:, 0] > r[:, 1] * 1.12) | (lum(rgb) > .5) | (p[:, 0] > .03) & (p[:, 1] > .96) & (abs(p[:, 2]) < np.interp(p[:, 1], [.96, 1.2, 1.40, 1.46], [.014, .018, .035, .05])), 1, 0)
def belted(rgb, p): return np.where((abs(p[:, 1] - 1.015) < .024) & (rgb[:, 0] > rgb[:, 2] * .95), 1, 0)
def sole(at=.018): return lambda rgb, p: np.where(p[:, 1] < at, 1, 0)
def sneaker(rgb, p): return np.where(p[:, 1] < .020, 2, np.where(lum(rgb) < .33, 1, 0))
def sash(rgb, p): return np.zeros(len(p), int)
jeans = lambda V, c, k: (V[:, 1] < 1.10) & (c[:, 2] > c[:, 0] * 1.25)


def outfits():
    """Each: a function that dresses someone. The names are only for us."""
    M, W = 'young_caucasian_male', 'young_caucasian_female'
    def shoes(s, n='shoes05', which=sneaker): return s.wear(C + n if '/' not in n else n, 'shoe', which, faces=lambda V, c, k: ~np.isin(k, [i for i in range(k.max() + 1) if V[k == i][:, 1].mean() > .12]) if n.startswith('shoes') else np.ones(len(V), bool))
    def suited():
        s = Someone('male', age={'young': .6, 'old': .4}, weight=.25); s.wear(C + 'male_elegantsuit01', 'top', suit, soften(.8), lambda V, c, k: k != 0, fold=.3); s.wear(C + 'male_elegantsuit01', 'low', None, soften(.8), lambda V, c, k: k == 0, fold=.8); shoes(s, 'shoes03', sole()); return s.skin(M)
    def overcoat():
        s = Someone('male', weight=.1); n = 'suits01/clothes/toigo_male_double-breasted_suit'; coat = lambda V, c, k: ~np.isin(k, [i for i in range(k.max() + 1) if V[k == i][:, 1].mean() < .75])
        s.wear(n, 'top', lambda rgb, p: np.where((lum(rgb) > .42) & (p[:, 1] > .8), 1, 0), soften(.25), coat, longer(.56), fold=1.); s.wear(n, 'low', None, soften(.25), lambda V, c, k: ~coat(V, c, k), fold=.8); shoes(s, 'shoes01/clothes/toigo_ankle_boots_male', sole(.022)); s.shapes += [ring((.018, 1.485, 0), .078, .082, .024, .040, lump=.16, tilt=.018), tail(lambda y: .125 + .02 * soft(1.0, 1.35, y) - .05 * soft(1.38, 1.47, y), .035, 1.47, 1.12, .038)]; return s.skin(M)
    def field():
        s = Someone('male', weight=.1, muscle=.1); n = C + 'male_casualsuit05'; s.wear(n, 'top', shirted, soften(.9), lambda V, c, k: k != 3, fold=.5); s.wear(n, 'low', None, soften(1.), lambda V, c, k: k == 3, fold=.5); shoes(s, 'shoes02', sole(.02)); return s.skin(M)
    def tee():
        s = Someone('male', muscle=.4, weight=-.1); n = C + 'male_casualsuit06'; s.wear(n, 'top', None, lambda l, p, w: np.where((p[:, 0] > 0) & (p[:, 1] > 1.22) & (p[:, 1] < 1.40) & (abs(p[:, 2]) < .16), np.maximum(l, .97), np.where((p[:, 0] < 0) & (abs(p[:, 2]) < .12) & (p[:, 1] > 1.15) & (p[:, 1] < 1.45), 1, l)), lambda V, c, k: k == 0, fold=.8); s.wear(n, 'low', None, None, lambda V, c, k: k == 1, fold=.5); shoes(s); return s.skin(M)
    def hoodie():
        s = Someone('male', weight=-.3, muscle=-.2); s.wear('shirts01/clothes/toigo_fisherman_sweater', 'top', None, flat, edit=lambda V, W, F: (inflate(.016)(V, W, F)[0], W), fold=1.2); s.wear('suits02/clothes/donitz_monk_robe_hood_off', 'top', None, flat, edit=lambda V, W, F: (np.stack([V[:, 0] * .92 + .012, (V[:, 1] - 1.50) * .72 + 1.475, V[:, 2] * .95], -1), W), fold=.8, hide=False); q = s.shapes[-1]; q.V = smoothed(q.V, q.F, np.ones(len(q.V), bool), 6); s.wear(C + 'male_casualsuit02', 'low', None, None, lambda V, c, k: k == 0, fold=.6); shoes(s); return s.skin(M)
    def puffer():
        s = Someone('male', weight=.5); s.wear('shirts01/clothes/toigo_fisherman_sweater', 'top', None, seams(), edit=padded(), fold=.7); s.shapes.append(ring((.018, 1.500, 0), .083, .086, .016, .040, lump=.05, tilt=.014, kind='top')); s.wear('pants01/clothes/toigo_wool_pants', 'low', None, soften(.3), fold=1.); shoes(s, 'shoes02', sneaker); return s.skin(M)
    def stout():
        s = Someone('male', age={'young': .4, 'old': .6}, weight=.8); n = C + 'male_casualsuit01'; at = lambda V: (V[:, 1] > 1.005) | (abs(V[:, 2]) > .20) & (V[:, 1] > .8)
        s.wear(n, 'top', None, soften(.9), lambda V, c, k: at(V), fold=.4); s.wear(n, 'low', belted, soften(.9), lambda V, c, k: ~at(V), fold=.4); shoes(s, 'shoes01', sole()); return s.skin(M)
    def top():
        s = Someone('female'); n = C + 'female_casualsuit01'; s.wear(n, 'top', None, flat, lambda V, c, k: k == 0, fold=.9); s.wear(n, 'low', None, None, lambda V, c, k: k == 1, fold=.5); shoes(s); return s.skin(W)
    def wrap():
        s = Someone('female', weight=.1)
        def edit(V, W_, F): a = W_[:, [h.ALL.index(b) for b in ('arm.l', 'fore.l', 'hand.l', 'arm.r', 'fore.r', 'hand.r')]].sum(1) < .3; V = smoothed(V, F, a & (V[:, 1] < .92), 10); t = soft(1.0, .4, V[:, 1]) * a; V = hemmed(.44, V + normals(V, F) * (.012 + .020 * soft(1.02, .85, V[:, 1]) * a)[:, None], W_, F); V[:, [0, 2]] *= (1 + .08 * t)[:, None]; return V, sway(V, W_, a)
        s.wear('dress01/clothes/mindfront_kimono', 'top', None, soften(.35), edit=edit, fold=1.1); s.shapes.append(ring((.010, 1.475, 0), .070, .074, .022, .042, lump=.18, tilt=.02)); s.wear('pants01/clothes/toigo_wool_pants', 'low', None, soften(.3), lambda V, c, k: V[:, 1] < .96, edit=inflate(-.006), fold=.8); shoes(s, 'shoes01/clothes/toigo_ankle_boots_female', sole(.022)); return s.skin(W)
    def tailored():
        s = Someone('female', weight=-.2, age={'young': .7, 'old': .3}); n = 'suits01/clothes/toigo_female_suit_2'; coat = lambda V, c, k: ~np.isin(k, [i for i in range(k.max() + 1) if V[k == i][:, 1].mean() < .70])
        s.wear(n, 'top', lambda rgb, p: np.where((rgb[:, 1] > .45) | (p[:, 0] > .03) & (abs(p[:, 2]) < np.interp(p[:, 1], [1.27, 1.32, 1.42, 1.48], [0, .014, .035, .045])) & (p[:, 1] > 1.27), 1, 0), soften(.3), coat, longer(.60, 1.02, .10, .008), fold=1.); s.wear(n, 'low', None, soften(.3), lambda V, c, k: ~coat(V, c, k), fold=.8); shoes(s, 'shoes01/clothes/toigo_ankle_boots_female', sole(.022)); return s.skin(W)
    def dress():
        s = Someone('female', weight=-.1); s.wear('dress01/clothes/toigo_camisole_dress_with_full_skirt', 'top', None, soften(.45), edit=lambda V, W_, F: (hemmed(.505, smoothed(V, F, V[:, 1] < .60, 4), W_, F), sway(V, W_, V[:, 1] < .98, share=.5)), fold=1.); shoes(s, 'shoes01/clothes/toigo_ballet_flats', sole(.008)); return s.skin(W)
    def office():
        s = Someone('female', age={'young': .6, 'old': .4}, weight=.2); n = C + 'female_elegantsuit01'; s.wear(n, 'top', None, soften(.35), lambda V, c, k: k == 1, fold=.6); s.wear(n, 'low', None, soften(.6), lambda V, c, k: k == 0, edit=lambda V, W_, F: (V, sway(V, W_, V[:, 1] < .95, .92, .75)), fold=.5); shoes(s, 'shoes01/clothes/toigo_ballet_flats', sole(.008)); return s.skin(W)
    def knit():
        s = Someone('female', age={'young': .2, 'old': .8}, weight=.6); s.wear('shirts01/clothes/toigo_fisherman_sweater', 'top', None, soften(.35), edit=inflate(.012), fold=.8); s.wear('skirts01/clothes/toigo_long_full_skirt', 'low', None, soften(.22), edit=lambda V, W_, F: (np.stack([V[:, 0] * .86, V[:, 1] + .02 * (V[:, 1] < .5), V[:, 2] * .86], -1), sway(V, W_, V[:, 1] < 1.0, share=.45)), fold=.6); shoes(s, 'shoes01/clothes/toigo_ankle_boots_female', sole(.022)); return s.skin(W)
    def sporty():
        s = Someone('female', muscle=.2); s.wear('shirts01/clothes/toigo_fisherman_sweater', 'top', None, seams(.085), edit=padded(.020, .085, .011), fold=.6); s.shapes.append(ring((.010, 1.482, 0), .072, .076, .014, .034, lump=.04, tilt=.014, kind='top')); s.wear(C + 'female_sportsuit01', 'low', lambda rgb, p: np.where(lum(rgb) > .5, 1, 0), None, lambda V, c, k: k == 1, fold=.35); shoes(s); return s.skin(W)
    def child():
        s = Someone('male', age='child'); s.wear('shirts01/clothes/toigo_fisherman_sweater', 'top', None, flat, edit=inflate(.014), fold=1.); s.wear(C + 'male_casualsuit02', 'low', None, None, lambda V, c, k: k == 0, fold=.6); shoes(s); return s.skin(M)
    return {k: v for k, v in locals().items() if callable(v) and k not in ('shoes',)}


# --- heads ---
def heads():
    f, m = 'female', 'male'; A, E, B = {'african': 1}, {'asian': 1}, {'caucasian': 1}
    #         body, features, age, skin, hair, more
    return {'crop': (m, B, 'young', 'young_caucasian_male', HAIR + 'short01', {}), 'fringe': (m, E, 'young', 'young_asian_male', HAIR + 'short02', {}), 'afro': (m, A, 'young', 'young_african_male', HAIR + 'afro01', {}),
        'fade': (m, {'african': .7, 'caucasian': .3}, {'young': .7, 'old': .3}, 'middleage_african_male', None, {'buzz': 1, 'beard': 1}), 'grey': (m, B, {'young': .2, 'old': .8}, 'old_caucasian_male', HAIR + 'short04', {}),
        'cap': (m, {'caucasian': .5, 'asian': .5}, {'young': .5, 'old': .5}, 'middleage_caucasian_male', None, {'buzz': .6, 'hat': 'hats01/clothes/toigo_maga_hat'}), 'beanie': (m, {'caucasian': .7, 'african': .3}, 'young', 'young_caucasian_male2', HAIR + 'short01', {'knit': 1, 'beard': 1.2}),
        'long': (f, B, 'young', 'young_caucasian_female', HAIR + 'long01', {}), 'bob': (f, E, 'young', 'young_asian_female', 'hair01/hair/toigo_inverted_bob_with_bangs', {}), 'tail': (f, {'caucasian': .6, 'asian': .4}, 'young', 'young_caucasian_female2', HAIR + 'ponytail01', {}),
        'curls': (f, A, 'young', 'young_african_female', HAIR + 'afro01', {}), 'braid': (f, {'african': .7, 'caucasian': .3}, {'young': .7, 'old': .3}, 'middleage_african_female', HAIR + 'braid01', {}), 'silver': (f, {'caucasian': .7, 'asian': .3}, {'young': .1, 'old': .9}, 'old_caucasian_female', HAIR + 'short03', {}),
        'knitted': (f, {'caucasian': .5, 'african': .2, 'asian': .3}, 'young', 'young_caucasian_female', 'hair01/hair/toigo_curled_under_bob', {'knit': 1}), 'boy': ('child', {'caucasian': .5, 'african': .5}, 'child', 'young_caucasian_male', HAIR + 'short02', {}), 'girl': ('child', {'asian': .5, 'caucasian': .5}, 'child', 'young_asian_female', HAIR + 'ponytail01', {})}


CUT = 1.462   # the neck of a head ends here, inside the clothes


def head(name):
    """The parts of a head: skin with eyes and brows, hair, hat; and one closed surface round all of them."""
    who, looks, age, skin, hair, more = heads()[name]; sex = 'male' if name == 'boy' else 'female' if who == 'child' else who; s = Someone(sex, age=age, looks=looks); R, V = s.R, s.V; B = h.BASE; m = B[4] == 'body'
    N3 = R.stand(V, h.turn(V), h.WEIGHTS); F, FT = B[2][m], B[3][m]; ok = N3[F].mean(1)[:, 1] > CUT - .05; F, FT = F[ok], FT[ok]
    at = lambda n: R.stand(V, h.turn(h.joint(V, n))[None], np.eye(len(h.ALL))[[4]])[0]
    mouth, eye, top = at('mouth'), (at('l-eye') + at('r-eye')) / 2, N3[F][..., 1].max(); size = top - mouth[1]; q = lambda p: (p - [eye[0], eye[1], 0]) / size   # places in heads: ahead of the eyes, above them, to the side
    line = lambda p: soft(0, .06, q(p)[:, 1] - np.interp(q(p)[:, 0], [-1.6, -1.05, -.62, -.50, -.40, -.25, 0, .2], [-.55, -.50, -.02, -.10, .02, .30, .40, .42]) - .03 * np.sin(p[:, 2] * 90))   # where hair begins
    jaw = lambda p: (lambda x, y: soft(0, .05, np.interp(x, [-.70, -.52, -.36, -.12, .10], [.02, -.02, -.34, -.43, -.44]) + .015 * np.sin(p[:, 2] * 110) - y) * soft(0, .05, y - np.interp(x, [-.70, -.5, -.3, 0], [-.25, -.45, -.66, -.76])) * soft(-.68, -.62, x) + soft(-.455, -.435, y) * soft(-.335, -.355, y) * soft(.030, .022, abs(p[:, 2])) * soft(-.25, -.2, x))(q(p)[:, 0], q(p)[:, 1])
    buzz, beard = more.get('buzz', 0), more.get('beard', 0); paint = h.material(h.SRC + '/packs/' + P + 'skins/' + skin, None); usual = np.median(lum(h.sample(paint, B[1][FT[(q(N3[F].mean(1))[:, 1] < .1) & (N3[F].mean(1)[:, 1] > CUT + .05)]].mean(1)))); red = lambda c: c[:, 0] / np.maximum(c[:, 1], .02); face = h.sample(paint, B[1][FT].mean(1)); warm = np.median(red(face))
    def which(rgb, p):
        lips = (red(rgb) > warm * 1.10) & (np.linalg.norm((p - [eye[0], eye[1] - .070, 0]) * [.6, 1.5, .8], axis=1) < .025); hairy = np.zeros(len(p), bool)
        if buzz: hairy |= line(p) > .5
        if beard: hairy |= jaw(p) > .5
        return np.where(lips, 0, np.where(hairy, 2, 1))
    side = abs(at('l-eye')[2])
    def light(l, p, w): return np.where(w == 2, 1 + .22 * np.sin(p[:, 0] * 900) * np.sin(p[:, 1] * 1100 + p[:, 2] * 700), np.where(w == 0, l * 1.15, (1 + (l - 1) * .9) * (1 - .5 * soft(.004, .010, p[:, 0] - eye[0]) * soft(.0045, .0025, abs(p[:, 1] - eye[1] - .0075)) * soft(.017, .013, abs(abs(p[:, 2]) - side)))))   # a line of lashes over each eye
    skin_ = Shape(N3, F, h.WEIGHTS, 'face', B[1][FT], paint, which, None); skin_.mean = [usual] * 3; skin_.light = light; parts = [skin_]
    e = h.Garment(P + 'eyes/low-poly', '../materials/brown.mhmat'); parts.append(Shape(R.stand(V, h.turn(e.on(V)), e.weights()), e.F, e.weights(), 'face', e.T[e.FT], e.paint, lambda c, p: np.ones(len(p), int), lambda l, p, w: np.where(l > .9, 2., .25))); parts[-1].mean = [.62] * 3
    w = h.Garment(P + 'eyebrows/eyebrow' + ('001' if sex == 'male' else '006')); parts.append(Shape(R.stand(V, h.turn(w.on(V)), w.weights()), w.F, w.weights(), 'face', w.T[w.FT], w.paint, lambda c, p: np.full(len(p), 2), lambda l, p, w_: np.full(len(p), .46)))
    cover = []
    if hair:
        g = h.Garment(hair); gw = g.weights().copy(); I = [i for i in range(len(h.ALL)) if i > 4]; gw[:, 2] += gw[:, I].sum(1); gw[:, I] = 0; gv = R.stand(V, h.turn(g.on(V)), gw)   # hair does not follow the arms
        if name == 'silver': gv = gv + [-.010, .022, 0]
        parts.append(Shape(gv, g.F, g.weights(), 'face', g.T[g.FT], g.paint, lambda c, p: np.full(len(p), 2), lambda l, p, w_: 1 + (np.clip(l, 0, 2.2) - 1) * .75)); cover.append(parts[-1])
    hat = None
    if 'hat' in more: g = h.Garment(more['hat']); hat = Shape(R.stand(V, h.turn(g.on(V)), g.weights()) , g.F, g.weights(), 'extra', None, None, None)
    if 'knit' in more:   # a woollen hat: the skull above the brow, a little larger
        n = normals(N3, F); pick = lambda p: q(p)[:, 1] > np.interp(q(p)[:, 0], [-1.2, -.5, 0], [-.10, .10, .26]); Q = N3.copy(); u = q(N3)[:, 1]; Q += n * (.017 + .012 * soft(.5, .95, u))[:, None]; Q[:, 1] += .030 * soft(.55, 1.0, u); Q[:, 0] -= .012 * soft(.3, .9, u); keep = pick(N3[F].mean(1)); edge = lambda p: np.interp(q(p)[:, 0], [-1.2, -.5, 0], [-.10, .10, .26])
        hat = Shape(Q, F[keep], h.WEIGHTS, 'extra', None, None, None, lambda l, p, w_: (1 - .16 * (np.sin(np.arctan2(p[:, 2], p[:, 0] - .03) * 58) > .1)) * np.where(q(p)[:, 1] - edge(p) < .30, 1.08, 1) * np.where(abs(q(p)[:, 1] - edge(p) - .30) < .025, .7, 1))
        for c in cover: ok = q(c.V[c.F].mean(1))[:, 1] < edge(c.V[c.F].mean(1)) + .06; c.F, c.uv = c.F[ok], c.uv[ok]
    # One closed skin round everything: fill a grid of 2.5 mm cells and take its surface.
    cell = .0025; Vb, Fb = N3, F; pts = [Vb[np.unique(Fb)]]; soup = []
    for c in cover:   # where hair is solid
        r = np.random.default_rng(3); a = np.linalg.norm(np.cross(c.V[c.F[:, 1]] - c.V[c.F[:, 0]], c.V[c.F[:, 2]] - c.V[c.F[:, 0]]), axis=1); f = r.choice(len(a), 900000, p=a / a.sum()); b = r.dirichlet([1, 1, 1], len(f)); p = (c.V[c.F[f]] * b[..., None]).sum(1); soup.append(p[(c.spot(f, b)[2] > .45) & (p[:, 1] > 1.30) & (np.hypot(p[:, 0] + .03, p[:, 2]) < .165)])
    if hat: r = np.random.default_rng(4); a = np.linalg.norm(np.cross(hat.V[hat.F[:, 1]] - hat.V[hat.F[:, 0]], hat.V[hat.F[:, 2]] - hat.V[hat.F[:, 0]]), axis=1); f = r.choice(len(a), 600000, p=a / a.sum()); hs = (hat.V[hat.F[f]] * r.dirichlet([1, 1, 1], len(f))[..., None]).sum(1)
    lo = np.min([p.min(0) for p in pts + soup + ([hs] if hat else [])], 0) - .02; hi = np.max([p.max(0) for p in pts + soup + ([hs] if hat else [])], 0) + .02; n = np.ceil((hi - lo) / cell).astype(int); G = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3) * cell + lo
    ray = Rays(Vb, Fb); near = (G[:, 1] < top + .003); solid = np.zeros(len(G), bool); I = np.where(near)[0]; votes = np.zeros(len(I), int)
    for d in ([0, 0, 1.], [0, 0, -1.], [0, 1., 0], [1., 0, 0], [-1., 0, 0]):   # inside if one meets a wall every way one looks
        f, t, _ = ray.cast(G[I], np.broadcast_to(d, (len(I), 3))); g_ = np.cross(Vb[Fb[f, 1]] - Vb[Fb[f, 0]], Vb[Fb[f, 2]] - Vb[Fb[f, 0]]); votes += (f >= 0) & ((g_ @ np.array(d)) > 0)
    solid[I] = votes >= 4; grid = ndimage.binary_closing(solid.reshape(n), iterations=2)   # closes the lips
    # The shoulders belong to the clothes: of the body only the neck stays, as a stump that gets thinner and ends inside collars. An open collar shows the skin of the body.
    y = G[:, 1]; ring_ = solid & (abs(y - 1.515) < .004) & (np.hypot(G[:, 0], G[:, 2]) < .085); cx = G[ring_, 0].mean() if ring_.any() else .005; grid &= ((y > 1.525) | (y > CUT) & (np.hypot(G[:, 0] - cx + (1.515 - y) * .30, G[:, 2]) < np.interp(y, [CUT, 1.500, 1.525], [.042, .060, .085]))).reshape(n)
    def rough(p, r):
        g_ = np.zeros(n, bool); i = ((p - lo) / cell).round().astype(int); g_[i[:, 0], i[:, 1], i[:, 2]] = 1; return ndimage.distance_transform_edt(~g_) < r
    if buzz or beard:
        i = np.where(ndimage.binary_dilation(grid, iterations=3).ravel() & ~solid)[0]; p = G[i]; k = np.maximum(line(p) * buzz * .8, jaw(p) * beard); grow = np.zeros(len(G), bool); d = ndimage.distance_transform_edt(~grid).ravel()[i]; grow[i] = d < k * 2.6; grid = grid | grow.reshape(n)
    for p in soup: k = 9 if name == 'silver' else 4; a = rough(p, 1.6); a = a | grid; grid = ndimage.binary_erosion(ndimage.binary_dilation(a, iterations=k), iterations=k, border_value=1) if name not in ('tail', 'girl', 'braid') else ndimage.binary_erosion(ndimage.binary_dilation(a, iterations=2), iterations=2, border_value=1); grid |= a
    if hat: grid |= rough(hs, 1.3); parts.append(hat)
    f = ndimage.gaussian_filter(grid.astype(np.float32), .9); v, F2, _, _ = marching_cubes(f, .5); v = v * cell + lo; F2 = F2[:, ::-1]
    F2 = F2[v[F2].min(1)[:, 1] > CUT - (.2 if hair and ('long' in hair or 'tail' in hair or 'braid' in hair or 'bob' in hair) else 0)]; own = v[F2].mean(1); drop = (own[:, 1] < CUT) & (np.hypot(own[:, 0] - .0, own[:, 2]) < .068); F2 = F2[~drop]; k = pieces(F2, len(v)); big = np.bincount(k); F2 = F2[big[k] > 400]
    # What nobody can see goes too.
    k = pieces(F2, len(v)); big = np.bincount(k); see = Rays(v, F2); f = np.cross(v[F2[:, 1]] - v[F2[:, 0]], v[F2[:, 2]] - v[F2[:, 0]]); f /= np.linalg.norm(f, axis=1, keepdims=True) + 1e-12; mid = v[F2].mean(1); ok = np.zeros(len(big), bool)
    for p in np.where(big > 400)[0]: some = np.where(k == p)[0][::max(1, big[p] // 300)]; ok[p] = see.free(mid[some] + f[some] * 1e-3, f[some], 2.).mean() > .12
    F2 = F2[ok[k]]
    W = np.zeros((len(v), len(h.ALL))); t = soft(1.535, 1.475, v[:, 1]) * (np.hypot(v[:, 0] - .01, v[:, 2]) < .075); W[:, h.ALL.index('neck')] = t; W[:, h.ALL.index('head')] = 1 - t; far = soft(1.50, 1.38, v[:, 1]) * (np.hypot(v[:, 0] - .01, v[:, 2]) >= .075); W *= (1 - .75 * far)[:, None]; W[:, h.ALL.index('chest')] += .75 * far
    return who, parts, (v, F2, W), (eye, mouth)
