"""
The ground of a map: a height field worn by paths, water and shells, made into as few triangles as it needs, with
holes where one goes under it; its painted picture (paths, ruts, fields, banks, dust and straw along the walls,
soot); the far hills; the shade in corners for everything that stands on it.
"""
import os
import cv2
import numpy as np
from scipy.ndimage import map_coordinates, distance_transform_edt, gaussian_filter
from scipy.spatial import Delaunay
from kit import noise, smooth, turn

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../Models/Maps/textures')


def n2(x, z, size, kind='broad', seed=0.0):
    """Flat noise over the land (m)."""
    x, z = np.broadcast_arrays(np.asarray(x, np.float32), np.asarray(z, np.float32))
    return noise(kind, x + 13.7 * seed, np.full(x.shape, 5.0 + 7.9 * seed, np.float32), z - 8.3 * seed, size)


class Land:
    def __init__(self, half, step=0.75):
        self.half, self.step = half, step
        self.n = int(round(2 * half / step)) + 1
        self.ax = np.linspace(-half, half, self.n)
        self.X, self.Z = np.meshgrid(self.ax, self.ax, indexing='ij')
        self.H = np.zeros_like(self.X)
        self.holes = []           # f(x, z) -> metres inside a hole (> 0: no ground)
        self.dense = []           # places that need close points (x, z, r)
        self.sheer = None         # height of a step (m) that is an edge, not a slope: points along both its sides

    def set(self, f):
        self.H = f(self.X, self.Z).astype(float)

    def pad(self, cx, cz, w, d, yaw, y, soft=4.0):
        """Level ground for a building, running out softly."""
        a = np.radians(yaw)
        x, z = self.X - cx, self.Z - cz
        u, v = x * np.cos(a) - z * np.sin(a), x * np.sin(a) + z * np.cos(a)
        q = np.hypot(np.maximum(np.abs(u) - w / 2, 0), np.maximum(np.abs(v) - d / 2, 0))
        k = smooth(soft, 0.0, q)
        self.H = self.H * (1 - k) + y * k

    def crater(self, cx, cz, r, deep):
        q = np.hypot(self.X - cx, self.Z - cz) / r
        self.H += -deep * smooth(1.0, 0.0, q) + deep * 0.35 * np.exp(-((q - 1.15) / 0.28) ** 2)

    def y(self, x, z):
        x, z = np.asarray(x, float), np.asarray(z, float)
        c = np.stack([(x.ravel() + self.half) / self.step, (z.ravel() + self.half) / self.step])
        return map_coordinates(self.H, c, order=1, mode='nearest').reshape(x.shape)

    def mesh(self, error=0.045, coarse=8):
        """Points put in where the plane triangles miss the ground most, until they no longer do."""
        n = self.n
        pick = np.zeros((n, n), bool)
        pick[::coarse, ::coarse] = True
        pick[0, ::4] = pick[-1, ::4] = pick[::4, 0] = pick[::4, -1] = True
        pick[0, -1] = pick[-1, 0] = pick[-1, -1] = True
        if self.sheer:
            for ax in (0, 1):
                H = self.H if ax == 1 else self.H.T
                e = np.abs(np.diff(H, axis=1)) > self.sheer                       # [along, across]
                ends = e & ~(np.roll(e, 1, 0) & np.roll(e, -1, 0))
                e &= (np.arange(n) % 3 == 0)[:, None] | ends
                both = np.zeros((n, n), bool)
                both[:, :-1] |= e
                both[:, 1:] |= e
                pick |= both if ax == 1 else both.T
        inner = np.zeros((n, n))
        for f in self.holes:
            inner = np.maximum(inner, 0) if False else np.maximum(inner, f(self.X, self.Z))
        for it in range(9):
            ii, jj = np.where(pick)
            pts = np.stack([self.ax[ii], self.ax[jj]], 1)
            tri = Delaunay(pts)
            q = np.stack([self.X.ravel(), self.Z.ravel()], 1)
            s = tri.find_simplex(q)
            T = tri.transform[s]
            b = np.einsum('nij,nj->ni', T[:, :2], q - T[:, 2])
            w = np.concatenate([b, 1 - b.sum(1, keepdims=True)], 1)
            est = (self.H[ii, jj][tri.simplices[s]] * w).sum(1).reshape(n, n)
            e = np.abs(est - self.H)
            if (e > error).mean() < 2e-4:
                break
            # the worst place of every small square that is still off
            k = 5 if it < 5 else 3
            m = (n // k) * k
            blk = e[:m, :m].reshape(m // k, k, m // k, k).transpose(0, 2, 1, 3).reshape(m // k, m // k, -1)
            best = blk.argmax(2)
            a, c = np.where(blk.max(2) > error)
            pick[a * k + best[a, c] // k, c * k + best[a, c] % k] = True
        ii, jj = np.where(pick)
        pts = np.stack([self.ax[ii], self.ax[jj]], 1)
        extra = []
        for cx, cz, r in self.dense:
            g = np.arange(-r, r + 0.01, 0.35)
            gx, gz = np.meshgrid(cx + g, cz + g)
            extra.append(np.stack([gx.ravel(), gz.ravel()], 1))
        if extra:
            extra = np.concatenate(extra)
            # not on top of the grid's own points
            from scipy.spatial import cKDTree
            pts = np.concatenate([pts, extra[cKDTree(pts).query(extra)[0] > 0.12]])
        tri = Delaunay(pts)
        f = tri.simplices.astype(np.int64)
        mid = pts[f].mean(1)
        for h in self.holes:
            f = f[h(mid[:, 0], mid[:, 1]) <= 0] if len(f) == len(mid) else f[h(*pts[f].mean(1).T) <= 0]
        y = self.y(pts[:, 0], pts[:, 1])
        p = np.stack([pts[:, 0], y, pts[:, 1]], 1)
        t = p[f]
        up = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 1] < 0
        f[up] = f[up][:, ::-1]
        e = 0.6
        nx = -(self.y(p[:, 0] + e, p[:, 2]) - self.y(p[:, 0] - e, p[:, 2])) / (2 * e)
        nz = -(self.y(p[:, 0], p[:, 2] + e) - self.y(p[:, 0], p[:, 2] - e)) / (2 * e)
        nn = np.stack([nx, np.ones_like(nx), nz], 1)
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        uv = np.stack([(p[:, 0] + self.half) / (2 * self.half), (p[:, 2] + self.half) / (2 * self.half)], 1)
        return dict(p=p.astype(np.float32), n=nn.astype(np.float32), uv=uv.astype(np.float32), c=np.tile(np.array([[0, 0, 1, 0]], np.float32), (len(p), 1)), f=f)


def far_land(height, inner, outer, fine=(), tile=60.0, sink=0.12, grow=1.16, bare=None):
    """The country round the map: a wide net, closer near the map and along 'fine' stretches (axis, from, to, step)."""
    def axis(k):
        a = [inner - 2.0]
        s = 5.0
        while a[-1] < outer:
            a.append(a[-1] + s)
            s *= grow
        side = np.array(a)
        mid = np.arange(-inner + 2.0, inner - 1.99, 12.0)
        v = np.concatenate([-side[::-1], mid, side])
        for ax, f, t, st in fine:
            if ax == k:
                v = np.concatenate([v[(v < f) | (v > t)], np.arange(f, t + 0.01, st)])
        return np.unique(np.round(v, 3))
    xs, zs = axis('x'), axis('z')
    X, Z = np.meshgrid(xs, zs, indexing='ij')
    Y = height(X, Z)
    near = (np.abs(X) < inner) & (np.abs(Z) < inner)
    Y = np.where(near, Y - sink, Y)
    i, j = np.meshgrid(np.arange(len(xs) - 1), np.arange(len(zs) - 1), indexing='ij')
    i, j = i.ravel(), j.ravel()
    cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
    keep = (np.maximum(np.abs(cx), np.abs(cz)) > inner - 2.0)
    i, j = i[keep], j[keep]
    N = len(zs)
    a, b, c, d = i * N + j, (i + 1) * N + j, (i + 1) * N + j + 1, i * N + j + 1
    f = np.concatenate([np.stack([a, d, c], 1), np.stack([a, c, b], 1)])
    e = 2.0
    nn = np.stack([-(height(X + e, Z) - height(X - e, Z)) / (2 * e), np.ones_like(X), -(height(X, Z + e) - height(X, Z - e)) / (2 * e)], -1).reshape(-1, 3)
    nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    p = np.stack([X, Y, Z], -1).reshape(-1, 3)
    return dict(p=p.astype(np.float32), n=nn.astype(np.float32), uv=np.stack([p[:, 0] / tile, p[:, 2] / tile], 1).astype(np.float32), c=np.stack([np.zeros(len(p)) if bare is None else np.clip(bare(p[:, 0], p[:, 2]), 0, 1), np.zeros(len(p)), np.ones(len(p)), np.zeros(len(p))], 1).astype(np.float32), f=f.astype(np.int64))


def ranges(seed, height=215.0, r0=560.0, r1=1060.0, snow=(120, 190), north=0.5, base=-10.0):
    """The great mountains at the edge of sight: a ring of massifs with crests that run on, spurs and gullies coming down from them, snow on the heads."""
    rng = np.random.default_rng(seed)
    ang = np.linspace(0, 2 * np.pi, 361)
    q = np.array([0, .14, .28, .42, .55, .67, .78, .88, 1.0])
    A, Q = np.meshgrid(ang, q, indexing='ij')

    def rough(a, lo, hi, fall):
        out, norm = 0.0, 0.0
        for k in range(lo, hi):
            w = k ** -fall
            out = out + w * np.sin(k * a + rng.uniform(0, 2 * np.pi))
            norm += w * w / 2
        return out / np.sqrt(norm)
    crest = 1 - 0.42 * np.abs(rough(ang, 3, 30, 1.0))[:, None] + 0.16 * rough(ang, 2, 9, 0.7)[:, None]
    # spurs: folds of the slope that wander as they come down and die out at the crest and at the foot
    bend = 0.05 * np.sin(5 * A + Q * 4) + 0.03 * np.sin(13 * A - Q * 7)
    spur = 0.6 * (1 - 2 * np.abs(rough(A + bend, 14, 44, 0.8)).clip(0, 1.4)) + 0.4 * (1 - 2 * np.abs(rough(A - bend * 1.6, 40, 90, 0.6)).clip(0, 1.4))
    Y = height * crest.clip(0.25) * (Q ** 1.35) * (0.74 + 0.26 * np.cos(A - north)) + height * 0.13 * spur * np.sin(np.pi * Q.clip(0, 1) ** 0.8)
    R = r0 + (r1 - r0) * Q * (1 + 0.06 * np.sin(7 * A + 1))
    Y += base
    p = np.stack([R * np.sin(A), Y, R * np.cos(A)], -1)
    nn = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
    nn /= np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-9)
    nn = np.where(nn[..., 1:2] < 0, -nn, nn)
    s = smooth(snow[0], snow[1], Y + 0.10 * height * spur - 26 * (1 - nn[..., 1]) / 0.3 * 0.5)
    n = len(q)
    i, j = [v.ravel() for v in np.meshgrid(np.arange(len(ang) - 1), np.arange(n - 1), indexing='ij')]
    f = np.concatenate([np.stack([i * n + j, (i + 1) * n + j + 1, (i + 1) * n + j], 1), np.stack([i * n + j, i * n + j + 1, (i + 1) * n + j + 1], 1)])
    p, nn, s = p.reshape(-1, 3), nn.reshape(-1, 3), s.ravel()
    t = p[f]
    bad = (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * nn[f].mean(1)).sum(1) < 0
    f[bad] = f[bad][:, ::-1]
    c = np.stack([s, 0.1 + 0 * s, 1 + 0 * s, 0 * s], 1)
    return dict(p=p.astype(np.float32), n=nn.astype(np.float32), uv=np.stack([A.ravel() * 760 / 90, (p[:, 1] + R.ravel() * 0.5) / 90], 1).astype(np.float32), c=c.astype(np.float32), f=f)


class Paint:
    """The big picture of the ground, from above; row 0 is the south edge (v = 0) and is turned over when written."""
    def __init__(self, land, size=2048):
        self.land, self.size = land, size
        c = (np.arange(size) + 0.5) / size * 2 * land.half - land.half
        self.x, self.z = np.meshgrid(c.astype(np.float32), c.astype(np.float32))          # [row z, column x]
        self.rgb = np.zeros((size, size, 3), np.float32)
        self.grass = np.zeros((size, size), np.float32)
        self.px = 2 * land.half / size
        self.r = {k: n2(self.x, self.z, s, kind, i) for i, (k, s, kind) in enumerate((('wide', 3.2, 'broad'), ('mid', 0.9, 'broad'), ('small', 1.4, 'lumps'), ('spots', 2.4, 'patches'), ('wide2', 2.1, 'broad')))}

    def tex(self, name, metres):
        img = cv2.imread(os.path.join(TEX, name + '.jpg'))[..., ::-1].astype(np.float32) / 255
        n = max(4, int(round(metres / self.px)))
        img = cv2.resize(img, (n, n), interpolation=cv2.INTER_AREA)
        u = ((self.x / metres) % 1.0) * n
        v = (1 - (self.z / metres) % 1.0) * n
        return cv2.remap(np.pad(img, ((1, 1), (1, 1), (0, 0)), mode='wrap'), u + 0.5, v + 0.5, cv2.INTER_LINEAR)

    def fill(self, colour):
        self.rgb[:] = colour

    def mix(self, colour, k, grass=None):
        k = np.clip(k, 0, 1)
        self.rgb = self.rgb * (1 - k[..., None]) + np.asarray(colour, np.float32) * k[..., None]
        if grass is not None:
            self.grass = self.grass * (1 - k) + grass * k

    def shade(self, f, k=1.0):
        self.rgb *= (1 + (np.asarray(f, np.float32) - 1) * k)[..., None] if np.ndim(k) else (1 + (np.asarray(f, np.float32) - 1) * k)[..., None] if np.ndim(f) else f

    def way(self, pts, width):
        """Distance beside a path (m) and along it: beside < 0 inside its half width."""
        best = np.full(self.x.shape, 1e9, np.float32)
        off = np.zeros_like(best)
        for a, b in zip(pts[:-1], pts[1:]):
            a, b = np.array(a, float), np.array(b, float)
            d = b - a
            L = np.hypot(*d)
            t = np.clip(((self.x - a[0]) * d[0] + (self.z - a[1]) * d[1]) / L ** 2, 0, 1)
            qx, qz = self.x - a[0] - t * d[0], self.z - a[1] - t * d[1]
            q = np.hypot(qx, qz)
            near = q < best
            best = np.where(near, q, best)
            off = np.where(near, (qx * d[1] - qz * d[0]) / L, off)
        return best - width / 2, off

    def save(self, path, quality=91):
        a = np.clip(self.rgb, 0, 1)[::-1]
        cv2.imwrite(path + '.jpg', (a[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, quality])
        cv2.imwrite(path + '_a.jpg', cv2.resize((np.clip(self.grass, 0, 1)[::-1] * 255).astype(np.uint8), (1024, 1024), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])


def shade_corners(targets, blockers, reach=2.6, rays=40, strength=1.0):
    """How open each point of the target meshes is (vertex colour b): rays against everything that is there."""
    from embreex import rtcore_scene
    from embreex.mesh_construction import TriangleMesh
    v, f, at = [], [], 0
    for m in blockers:
        v.append(m['p'])
        f.append(m['f'] + at)
        at += len(m['p'])
    scene = rtcore_scene.EmbreeScene()
    TriangleMesh(scene=scene, vertices=np.concatenate(v).astype(np.float32), indices=np.concatenate(f).astype(np.int32))
    i = np.arange(rays) + 0.5
    r, a = np.sqrt(i / rays), i * 2.39996323
    local = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - i / rays)], 1)
    for m in targets:
        n = m['n'].astype(float)
        ref = np.where(np.abs(n[:, :1]) < 0.8, np.array([[1.0, 0, 0]]), np.array([[0, 0, 1.0]]))
        t = np.cross(n, ref)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        b = np.cross(n, t)
        o = m['p'] + n * 0.05
        open_ = np.zeros(len(o))
        for s in range(0, len(o), 60000):
            e = slice(s, s + 60000)
            d = (t[e][:, None] * local[None, :, :1] + b[e][:, None] * local[None, :, 1:2] + n[e][:, None] * local[None, :, 2:]).reshape(-1, 3)
            oo = np.repeat(o[e], rays, 0)
            dist = scene.run(oo.astype(np.float32), d.astype(np.float32), dists=np.full(len(oo), reach, np.float32), query='DISTANCE')
            open_[e] = np.clip(dist / reach, 0, 1).reshape(-1, rays).mean(1)
        m['c'][:, 2] = np.clip(1 - strength * (1 - open_ ** 0.8), 0.12, 1)
