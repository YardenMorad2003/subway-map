"""Rays against triangles (Embree), and small pictures of shapes made with them, to look at the work without a browser."""
import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh


class Rays:
    def __init__(self, V, F): self.V, self.F = np.asarray(V, np.float32), np.asarray(F, np.int32); self.scene = rtcs.EmbreeScene(); TriangleMesh(self.scene, self.V[self.F])
    def cast(self, o, d, far=None):
        """The triangle each ray meets first (-1: none), how far away, and the place in it."""
        r = self.scene.run(np.asarray(o, np.float32), np.asarray(d, np.float32), output=True, **({} if far is None else {'dists': np.asarray(far, np.float32)}))
        f, t, u, v = r['primID'], r['tfar'], r['u'], r['v']; return f, t, np.stack([1 - u - v, u, v], -1)
    def free(self, o, d, far): return self.scene.run(np.asarray(o, np.float32), np.asarray(d, np.float32), dists=np.full(len(o), far, np.float32), query='INTERSECT') < 0


def normals(V, F):
    n = np.zeros_like(V); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3): np.add.at(n, F[:, k], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def picture(V, F, colour, side=0., size=(420, 640), box=None, sun=(.5, .65, .55), smooth=None):
    """A drawing from `side` (0: from ahead, .25 turns: from its right), lit by a sun and the sky. colour(triangles, places in them) gives the colours."""
    W, H = size; a = side * 2 * np.pi; ahead = np.array([-np.cos(a), 0, -np.sin(a)]); right = np.array([-np.sin(a), 0, np.cos(a)]) * -1; lo, hi = V.min(0), V.max(0); mid, h = (box if box else ((lo + hi) / 2, (hi[1] - lo[1]) * 1.04))
    y, x = np.mgrid[0:H, 0:W]; x = (x.ravel() + .5 - W / 2) / H * h; y = (H / 2 - y.ravel() - .5) / H * h; o = np.asarray(mid) + x[:, None] * right + y[:, None] * [0, 1, 0] - ahead * 5; d = np.broadcast_to(ahead, o.shape)
    R = Rays(V, F); f, t, b = R.cast(o, d); on = f >= 0; N = normals(V, F) if smooth is None else smooth; out = np.full((W * H, 3), .80); q = f[on]; n = (N[F[q]] * b[on][..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; n[(n @ ahead) > 0] *= -1
    s = np.array(sun) / np.linalg.norm(sun); s = -ahead * s[0] + np.array([0, 1, 0]) * s[1] + right * s[2]; p = o[on] + d[on] * t[on][:, None]; lit = np.maximum(n @ s, 0) * R.free(p + n * .003, np.broadcast_to(s, p.shape), 5); light = lit[:, None] * [1.0, .95, .85] * .95 + (.5 + .5 * n[:, 1:2]) * [.42, .47, .55] + .10
    out[on] = np.clip(colour(q, b[on]) ** 2.2 * light, 0, 1) ** (1 / 2.2); return (out.reshape(H, W, 3) * 255).astype(np.uint8)
