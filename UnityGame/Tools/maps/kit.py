"""
Buildings of mud (and of plastered masonry) for the new maps, made as a mason thinks of them: every wall, tower,
roof, stair and fallen heap is a solid shape in a field of distances; they flow into one another where they meet,
so there is no joint, no gap and no doubled face anywhere; doors, windows and shell holes are cut out of the
whole; the weather is laid over it (uneven faces, rounded and washed heads, a hollowed foot). Then the field is
made into a mesh, thinned where it is flat, coloured (which earth it is, where the plaster has gone, soot, dust)
and given its texture coordinates in metres.

A Site is one building or compound in its own frame (x right, y up, z forward, its origin on the ground), put down
in the map at 'at' and turned by 'yaw' (degrees, Unity's way: clockwise seen from above).
"""
import numpy as np
from numba import njit, prange
from scipy.ndimage import map_coordinates
from skimage.measure import marching_cubes
import fast_simplification

# ---------------------------------------------------------------- noise in space, repeating every 32 m
_N = 128
_CELL = 0.25


def _volume(seed, beta, low, high):
    rng = np.random.default_rng(seed)
    f = np.fft.rfftn(rng.standard_normal((_N, _N, _N)).astype(np.float32))
    k = np.fft.fftfreq(_N) * _N
    kz = np.fft.rfftfreq(_N) * _N
    r = np.sqrt(k[:, None, None] ** 2 + k[None, :, None] ** 2 + kz[None, None, :] ** 2)
    r[0, 0, 0] = 1
    f *= np.where((r >= low) & (r <= high), r ** (-beta), 0)
    v = np.fft.irfftn(f, s=(_N, _N, _N)).astype(np.float32)
    return v / v.std()


NOISE = dict(broad=_volume(1, 1.8, 2, 12), lumps=_volume(2, 1.6, 10, 62), patches=_volume(3, 1.7, 5, 30))


@njit(parallel=True, cache=True, fastmath=True)
def _tri(vol, px, py, pz, scale):
    n = vol.shape[0]
    out = np.empty(px.shape[0], np.float32)
    for i in prange(px.shape[0]):
        x, y, z = px[i] * scale, py[i] * scale, pz[i] * scale
        x0, y0, z0 = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
        fx, fy, fz = x - x0, y - y0, z - z0
        fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
        x0 %= n
        y0 %= n
        z0 %= n
        x1, y1, z1 = (x0 + 1) % n, (y0 + 1) % n, (z0 + 1) % n
        c00 = vol[x0, y0, z0] * (1 - fx) + vol[x1, y0, z0] * fx
        c10 = vol[x0, y1, z0] * (1 - fx) + vol[x1, y1, z0] * fx
        c01 = vol[x0, y0, z1] * (1 - fx) + vol[x1, y0, z1] * fx
        c11 = vol[x0, y1, z1] * (1 - fx) + vol[x1, y1, z1] * fx
        out[i] = (c00 * (1 - fy) + c10 * fy) * (1 - fz) + (c01 * (1 - fy) + c11 * fy) * fz
    return out


def noise(kind, x, y, z, size=1.0):
    """Noise at points (m); size stretches it."""
    x, y, z = np.broadcast_arrays(x, y, z)
    s = 1.0 / (_CELL * size)
    return _tri(NOISE[kind], x.ravel().astype(np.float32), y.ravel().astype(np.float32), z.ravel().astype(np.float32), np.float32(s)).reshape(x.shape)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def turn(yaw):
    """Unity's turn about y as a matrix on column vectors (x, y, z)."""
    a = np.radians(yaw)
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


# materials of a mesh, by number (the names go out with the map)
MATERIALS = ['Kahgel', 'Pakhsa', 'MudBrick', 'RiverStone', 'MudRoof', 'Rubble', 'WarPlaster', 'WarConcrete', 'Paving', 'Wood', 'Door', 'Carpet', 'Floor', 'Cloth', 'Reed', 'Iron', 'DoorBlue', 'DoorGreen', 'Awning', 'PlasterBlue', 'PlasterOchre', 'PlasterRose', 'CityBrick', 'Plaster',
             'Ashlar', 'RoofTiles', 'Stucco', 'Zellige', 'Marble', 'Hedge', 'Almagra', 'MarblePink', 'MarbleBlue', 'Lime', 'Tapia', 'Pebbles', 'Coffer', 'Sebka', 'Terracotta', 'DoorPalace', 'Silk', 'AzulBlue', 'Ochre', 'Gold', 'MeadowGreen', 'Country']
# Steel City's own (atlases, their coordinates 0..1): CL_ and the material's name there
MATERIALS += ['CL_' + n + '_v1' for n in ('Hangar', 'Industrial_pipe', 'UNIConcrete_wall', 'Concrete_fence', 'Pipes_set', 'Seamless_asphalt', 'Road_with_pavements', 'Palet', 'Wooden_box', 'Oil_tank', 'Cargo_container')] + ['CL_Hangar_v2', 'CL_Hangar_v3', 'CL_Hangar_v4', 'CL_Concrete_fence_v2', 'CL_Oil_tank_v2']
M = {n: i for i, n in enumerate(MATERIALS)}


class Site:
    def __init__(self, name, at, yaw, size, low=-0.7, high=9.0, res=0.17, seed=1, wear=1.0, k=0.10, solid=False):
        self.name, self.at, self.yaw, self.res, self.k, self.wear = name, np.array(at, float), yaw, res, k, wear
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        nx, ny, nz = (int(np.ceil(v / res)) + 3 for v in (size[0], high - low, size[1]))
        self.o = np.array([-(nx - 1) * res / 2, low, -(nz - 1) * res / 2])
        self.n = (nx, ny, nz)
        self.ax = [self.o[i] + np.arange(self.n[i]) * res for i in range(3)]
        self.d = np.full(self.n, -9.0 if solid else 9.0, np.float32)      # solid: a block of earth to dig in
        self.m = np.zeros(self.n, np.uint8)
        self.gone = np.zeros(self.n, np.float32)      # how much of the plaster is lost
        self.soot = np.zeros(self.n, np.float32)
        self.round = []                               # round towers: their texture goes round
        self.trim = []                                # beams, doors, carpets: plain boxes of their own
        self.props = []                               # (what, position, yaw, scale) in the site's frame
        self.marks = {}                               # places of use to the game (local points)
        self.breaks = []                              # walled-up and boarded-up openings a blast breaks open: (kind, foot, (width, height, thickness), yaw)
        self.clods = []                               # broken bricks and lumps lying on the heaps
        self.skins = []                               # finely made pieces (arches, columns, tiled roofs, floors): (near, far, solid)
        self.posts, self.lost = [], []               # where columns carry it; what had no hold and fell away
        self.pools = []                               # faces of still or falling water
        self.teeth = []                               # merlons: stood up at the end, where there is still a wall under them
        self.fences = []                              # where nobody may go over: (foot, (width, height, thickness), yaw)

    # ------------------------------------------------ the field
    def _part(self, lo, hi, pad):
        idx = []
        for i in range(3):
            a = int(np.clip(np.floor((lo[i] - pad - self.o[i]) / self.res), 0, self.n[i]))
            b = int(np.clip(np.ceil((hi[i] + pad - self.o[i]) / self.res) + 1, 0, self.n[i]))
            idx.append(slice(a, b))
        X = self.ax[0][idx[0]][:, None, None].astype(np.float32)
        Y = self.ax[1][idx[1]][None, :, None].astype(np.float32)
        Z = self.ax[2][idx[2]][None, None, :].astype(np.float32)
        return tuple(idx), X, Y, Z

    def add(self, f, lo, hi, mat, k=None, gone=0.0):
        k = self.k if k is None else k
        s, X, Y, Z = self._part(lo, hi, 0.6)
        if any(v.stop <= v.start for v in s):
            return
        d = f(X, Y, Z).astype(np.float32)
        d = np.broadcast_to(d, self.d[s].shape)
        old = self.d[s]
        near = d < old
        self.m[s] = np.where(near, M[mat], self.m[s])
        if gone:
            self.gone[s] = np.where(near, np.maximum(self.gone[s], gone), self.gone[s])
        if k > 0:
            h = np.clip(0.5 + 0.5 * (old - d) / k, 0, 1)
            self.d[s] = old * (1 - h) + d * h - k * h * (1 - h)
        else:
            self.d[s] = np.minimum(old, d)

    def cut(self, f, lo, hi, k=0.05, gone=0.0, spread=0.35):
        s, X, Y, Z = self._part(lo, hi, 0.6)
        if any(v.stop <= v.start for v in s):
            return
        d = np.broadcast_to(f(X, Y, Z).astype(np.float32), self.d[s].shape)
        old = self.d[s]
        if gone:      # a wound: broken earth round it
            self.gone[s] = np.maximum(self.gone[s], gone * smooth(spread, 0.0, np.abs(d)))
        neg = -d
        if k > 0:
            h = np.clip(0.5 + 0.5 * (neg - old) / k, 0, 1)
            self.d[s] = old * (1 - h) + neg * h + k * h * (1 - h)
        else:
            self.d[s] = np.maximum(old, neg)

    # ------------------------------------------------ shapes
    def gable(self, x0, x1, z0, z1, y, rise, axis='x', hip=False, mat='Plaster', base=0.3, k=0.03):
        """The solid body under a pitched roof: its ridge along axis; hip: sloping on all four sides."""
        cx, cz, w, d = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
        span, long_ = (d, w) if axis == 'x' else (w, d)
        g = rise / (span / 2)
        n = np.hypot(1, g)

        def f(X, Y, Z):
            a, b = (np.abs(Z - cz), np.abs(X - cx)) if axis == 'x' else (np.abs(X - cx), np.abs(Z - cz))
            q = np.maximum((Y - y + g * (a - span / 2)) / n, a - span / 2)
            q = np.maximum(q, np.maximum((Y - y + g * (b - long_ / 2)) / n, b - long_ / 2) if hip else b - long_ / 2)
            return np.maximum(q, y - base - Y)
        self.add(f, (x0, y - base, z0), (x1, y + rise + 0.1, z1), mat, k=k)

    def piece(self, near, far=None, collide=True):
        """A mesh of its own in the site's frame (p, n, uv, c, f, m); far: what stands for it at a distance (None: the same, False: nothing)."""
        self.skins.append((near, near if far is None else far, collide))

    def hold(self, x, y, z):
        """Something that is no part of the field (a column, a post) carries what is at this place."""
        self.posts.append((x, y, z))

    def held(self, x, y, z):
        """Whether there is something solid at a place (after everything was built and shot at)."""
        i = [int(np.clip(round((v - o) / self.res), 0, n - 1)) for v, o, n in zip((x, y, z), self.o, self.n)]
        return self.d[tuple(i)] < 0.05

    def pieces_out(self):
        W = turn(self.yaw)
        if self.teeth:
            for lod in (0, 1):
                P = dict(p=[], n=[], uv=[], c=[], f=[], m=[])
                at = 0
                for x, y, z, yaw, t, mat, seed in self.teeth:
                    if not self.held(x, y - 0.25, z):
                        continue
                    r = np.random.default_rng(seed)
                    if r.random() < 0.05:
                        continue                                  # one is missing here and there
                    R = turn(yaw + r.normal(0, 1.0)) @ _rx(r.normal(0, 0.8))
                    shade = (r.uniform(0, 0.35), r.uniform(0.05, 0.25), 1, r.uniform(0, 0.25))
                    for w, h0, h1, tt in ((0.98, -0.15, 0.36, t), (0.60, 0.36, 0.64, t * 0.98), (0.28, 0.64, 0.86, t * 0.96)):
                        b = box_mesh((w, h1 - h0, tt))
                        k = b['n'][:, 1] > -0.5
                        f = b['f'][k[b['f']].all(1)]
                        P['p'].append((R @ (b['p'] + (0, (h0 + h1) / 2, 0)).T).T + (x, y, z))
                        P['n'].append((R @ b['n'].T).T)
                        P['uv'].append(b['uv'] + (x * 0.7 + z * 0.7, y + 0.31 * (seed % 7)))
                        P['c'].append(np.tile(np.array([shade]), (len(b['p']), 1)))
                        P['f'].append(f + at)
                        P['m'].append(np.full(len(f), M[mat]))
                        at += len(b['p'])
                if P['p']:
                    m = {k: np.concatenate(v) for k, v in P.items()}
                    m['uv'], m['c'] = m['uv'].astype(np.float32), m['c'].astype(np.float32)
                    if lod == 0:
                        first = m
                    else:
                        self.skins.append((first, m, True))
            self.teeth = []
        go = lambda m: {**m, 'p': ((W @ m['p'].T).T + self.at).astype(np.float32), 'n': (W @ m['n'].T).T.astype(np.float32)}
        near = [dict(go(a), collide=c) for a, _, c in self.skins]
        far = [go(b) for _, b, _ in self.skins if b is not False]
        return near, far, [go(m) for m in self.pools]

    def wall(self, a, b, h, t=0.60, top=0.42, y0=-0.6, mat='Kahgel', ruin=0.0, wave=0.07, end=0.0, profile=None, gone=0.0, r=0.13, k=None):
        """A wall from a to b (x, z), thinner towards its head; ruin 0..1 lets its head sink and break."""
        a, b = np.array(a, float), np.array(b, float)
        L = np.hypot(*(b - a))
        if L < 0.05:
            return
        ex, ez = (b - a) / L
        seed = self.rng.uniform(0, 30)

        def f(X, Y, Z):
            s = (X - a[0]) * ex + (Z - a[1]) * ez
            u = -(X - a[0]) * ez + (Z - a[1]) * ex
            wx, wz = self.world(X, Z)
            head = h + wave * noise('broad', wx + seed, 0 * wx, wz, 0.55)
            if profile is not None:
                head = head * np.interp(s / L, profile[0], profile[1]).astype(np.float32)
            if ruin > 0:
                q = noise('broad', wx + 7.3 + seed, 0 * wx + 3, wz, 0.95) * 0.75 + noise('broad', wx + 3 * seed, 0 * wx + 8, wz, 0.5) * 0.35
                q = q + 0.35 * np.tanh(q * 4)                      # sudden breaks where a piece fell out
                head = head * (1 - ruin * np.clip(0.55 + 0.42 * q + 0.05 * noise('lumps', wx, 0 * wx, wz, 0.9), 0, 0.93))
            half = (t + (top - t) * np.clip(Y / max(h, 0.5), 0, 1)) / 2
            qx = np.abs(s - L / 2) - (L / 2 + end) + r
            qy = np.maximum(Y - head, y0 - Y) + r
            qz = np.abs(u) - half + r
            out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
            return out + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r
        m = t / 2 + end + 0.2
        self.add(f, (min(a[0], b[0]) - m, y0 - 0.1, min(a[1], b[1]) - m), (max(a[0], b[0]) + m, h * 1.05 + 0.4, max(a[1], b[1]) + m), mat, k=k, gone=max(gone, ruin * 0.25))

    def box(self, c, size, yaw=0.0, mat='Kahgel', r=0.10, k=None, gone=0.0, tilt=0.0):
        """A block with rounded edges: its middle, its size, turned by yaw, tipped by tilt (degrees, about its own x)."""
        c, s = np.array(c, float), np.array(size, float) / 2
        ca, sa = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        ct, st = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))

        def f(X, Y, Z):
            x, y, z = X - c[0], Y - c[1], Z - c[2]
            x, z = x * ca - z * sa, x * sa + z * ca
            if tilt:
                y, z = y * ct + z * st, -y * st + z * ct
            qx, qy, qz = np.abs(x) - s[0] + r, np.abs(y) - s[1] + r, np.abs(z) - s[2] + r
            return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2) + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r
        R = np.hypot(s[0], s[2]) if yaw % 90 or tilt else max(s[0], s[2]) if yaw % 180 else None
        ex, ez = (s[0], s[2]) if R is None else (R, R)
        ey = s[1] if not tilt else np.hypot(s[1], s[2])
        self.add(f, (c[0] - ex, c[1] - ey, c[2] - ez), (c[0] + ex, c[1] + ey, c[2] + ez), mat, k=k, gone=gone)

    def hole(self, c, size, yaw=0.0, arch=0.0, k=0.05, gone=0.0, r=0.05):
        """An opening cut through: middle, size; arch 0..1 rounds its head."""
        c, s = np.array(c, float), np.array(size, float) / 2
        ca, sa = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))

        def f(X, Y, Z):
            x, y, z = X - c[0], Y - c[1], Z - c[2]
            x, z = x * ca - z * sa, x * sa + z * ca
            head = s[1]
            if arch > 0:
                head = s[1] - arch * s[0] * (1 - np.sqrt(np.clip(1 - (x / s[0]) ** 2, 0, 1)))
            qx, qy, qz = np.abs(x) - s[0] + r, np.maximum(y - head, -s[1] - y) + r, np.abs(z) - s[2] + r
            return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2) + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r
        R = np.hypot(s[0], s[2]) if yaw % 90 else max(s[0], s[2]) if yaw % 180 else None
        ex, ez = (s[0], s[2]) if R is None else (R, R)
        self.cut(f, (c[0] - ex, c[1] - s[1], c[2] - ez), (c[0] + ex, c[1] + s[1], c[2] + ez), k=k, gone=gone)

    def weak(self, c, w=1.35, h=2.1, axis='x', kind='break', t=0.34, deep=1.7, only_hole=False):
        """An opening through a wall along 'axis', walled up again thinly with bricks (or nailed up with boards): the game breaks it open."""
        x, y, z = c
        yaw = 0 if axis == 'x' else 90
        self.hole((x, y + h / 2 - 0.05, z), (w, h + 0.1, deep), yaw, k=0.03)
        if not only_hole:
            self.breaks.append((kind, (x, y - 0.05, z), (w + (0.16 if kind == 'break' else 0.02), h + (0.14 if kind == 'break' else 0.0), t if kind == 'break' else 0.05), yaw))

    def fence_places(self):
        return [('fence', self.to_world(p)[0], [float(v) for v in size], (yaw + self.yaw) % 360) for p, size, yaw in self.fences]

    def broken_places(self):
        return [(k, self.to_world(p)[0], [float(v) for v in size], (yaw + self.yaw) % 360) for k, p, size, yaw in self.breaks]

    def tower(self, c, r0, r1, h, y0=-0.6, mat='Pakhsa', ruin=0.0, lean=0.0, gone=0.0):
        """A round tower, narrower towards its head (open or closed by what is added inside)."""
        c = np.array(c, float)
        seed = self.rng.uniform(0, 30)

        def f(X, Y, Z):
            x, z = X - c[0], Z - c[1]
            rad = np.sqrt(x * x + z * z)
            head = h + 0.0 * rad
            wx, wz = self.world(X, Z)
            head = head + 0.08 * noise('broad', wx + seed, 0 * wx, wz, 0.5)
            if ruin > 0:
                q = noise('broad', wx + seed + 5, 0 * wx + 9, wz, 0.95)
                head = head * (1 - ruin * np.clip(0.5 + 0.38 * q + 0.2 * np.tanh(q * 4), 0, 0.92))
            R = r0 + (r1 - r0) * np.clip(Y / h, 0, 1)
            qx, qy = rad - R + 0.12, np.maximum(Y - head, y0 - Y) + 0.12
            return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - 0.12
        m = max(r0, r1)
        self.add(f, (c[0] - m, y0, c[1] - m), (c[0] + m, h + 0.5, c[1] + m), mat, gone=max(gone, ruin * 0.25))
        self.round.append((c[0], c[1], m + 0.35))

    def drum(self, c, r, y0, y1, k=0.05):
        """The hollow of a tower: a round room cut out between two heights."""
        def f(X, Y, Z):
            rad = np.sqrt((X - c[0]) ** 2 + (Z - c[1]) ** 2)
            qx, qy = rad - r, np.maximum(Y - y1, y0 - Y)
            return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0)
        self.cut(f, (c[0] - r, y0, c[1] - r), (c[0] + r, y1, c[1] + r), k=k)

    def dome(self, c, r, h, base=0.0, mat='MudRoof', thick=0.28, hollow=True):
        """A mud dome over a square room: middle of its foot, radius, height."""
        def ell(X, Y, Z, rr, hh):
            x, y, z = (X - c[0]) / rr, (Y - c[1]) / hh, (Z - c[2]) / rr
            q = np.sqrt(x * x + y * y + z * z)
            return (q - 1) * min(rr, hh)

        def f(X, Y, Z):
            return np.maximum(ell(X, Y, Z, r, h), c[1] - base - Y)
        self.add(f, (c[0] - r, c[1] - base, c[2] - r), (c[0] + r, c[1] + h, c[2] + r), mat)
        if hollow:
            self.cut(lambda X, Y, Z: ell(X, Y, Z, r - thick, h - thick), (c[0] - r, c[1] - r, c[2] - r), (c[0] + r, c[1] + h, c[2] + r), k=0.03)

    def stairs(self, a, b, y0, y1, w=1.2, mat='Kahgel', solid=True, rise=0.24, low=-0.5):
        """Mud steps from a (x, z) at y0 up to b at y1; solid down to the ground."""
        a, b = np.array(a, float), np.array(b, float)
        L = np.hypot(*(b - a))
        n = max(2, int(round((y1 - y0) / rise)))
        ex, ez = (b - a) / L
        yaw = np.degrees(np.arctan2(ex, ez))
        run = L / n
        for i in range(n):
            top = y0 + (y1 - y0) * (i + 1) / n
            m = a + (b - a) * ((i + 0.5) / n)
            under = low if solid else top - 0.45
            # each step goes on under the next, so there is no crack between them
            self.box((m[0], (top + under) / 2, m[1]), (w, top - under, run + 0.10), yaw, mat, r=0.04, k=0.03)

    def heap(self, c, rx, rz, h, mat='Rubble', yaw=0.0, rough=1.0, y=0.0, clods=1.0):
        """What fell down: a heap one can walk over."""
        ca, sa = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))

        def f(X, Y, Z):
            x, z = X - c[0], Z - c[1]
            x, z = x * ca - z * sa, x * sa + z * ca
            wx, wz = self.world(X, Z)
            q = np.sqrt((x / rx) ** 2 + (z / rz) ** 2)
            q = q * (1 + 0.16 * noise('broad', wx + 3, 0 * wx, wz, 0.45))
            top = y + h * np.exp(-(q * 1.45) ** 2) - 0.10
            top = top + rough * (0.09 * noise('lumps', wx, 0 * wx + y, wz, 1.6) + 0.10 * noise('broad', wx, 0 * wx, wz, 0.35)) * smooth(1.2, 0.5, q)
            return (Y - top) * 0.75
        m = 1.3 * max(rx, rz)
        self.add(f, (c[0] - m, y - 0.6, c[1] - m), (c[0] + m, y + h + 0.5, c[1] + m), mat, k=0.16, gone=0.6)
        for _ in range(int(clods * 7 * np.sqrt(rx * rz))):
            a, q = self.rng.uniform(0, 2 * np.pi), np.sqrt(self.rng.uniform(0.05, 1.7))
            px, pz = q * rx * np.cos(a), q * rz * np.sin(a)
            wx, wz = c[0] + px * ca + pz * sa, c[1] - px * sa + pz * ca
            b = self.rng.random() < 0.55
            size = (0.27, 0.10, 0.27) if b else tuple(self.rng.uniform(0.12, 0.42) * v for v in (1.0, 0.7, 0.85))
            self.clods.append((np.array((wx, y + h * np.exp(-(q * 1.45) ** 2) - 0.10 + size[1] * 0.25, wz)), np.array(size), self.rng.uniform(0, 360), self.rng.uniform(-28, 28), b))

    def blast(self, c, r, squash=1.0, soot=0.6, rough=1.0):
        """A shell hole: a ragged bite out of whatever is there, blackened round it."""
        c = np.array(c, float)

        def f(X, Y, Z):
            x, y, z = X - c[0], (Y - c[1]) / squash, Z - c[2]
            wx, wz = self.world(X, Z)
            n = noise('lumps', wx, Y, wz, 2.0) * 0.20 + noise('broad', wx, Y, wz, 0.30) * 0.22
            return (np.sqrt(x * x + y * y + z * z) - r * (1 + n * rough)) * min(1, squash)
        R = r * 1.8
        self.cut(f, c - R, c + R, k=0.02, gone=1.0, spread=0.55)
        if soot:
            s, X, Y, Z = self._part(c - R * 1.6, c + R * 1.6, 0)
            q = np.sqrt((X - c[0]) ** 2 + (Y - c[1] - 0.3 * r) ** 2 + (Z - c[2]) ** 2) / r
            self.soot[s] = np.maximum(self.soot[s], soot * smooth(2.5, 1.0, q))

    def fallen(self, x0, x1, z0, z1, y0, y1, to):
        """A part of the building that has come down: everything in the block above 'to' (a height field of noise) is gone."""
        def f(X, Y, Z):
            wx, wz = self.world(X, Z)
            edge = noise('broad', wx, Y, wz, 0.40) * 0.45 + noise('lumps', wx, Y, wz, 1.5) * 0.14
            bx = np.maximum(np.maximum(x0 - X, X - x1), np.maximum(z0 - Z, Z - z1)) + edge
            low = to + 0.55 * noise('broad', wx + 11, 0 * wx, wz, 0.38)
            return np.maximum(np.maximum(bx, low - Y), Y - y1 - 1)
        self.cut(f, (x0 - 1, y0, z0 - 1), (x1 + 1, y1 + 0.5, z1 + 1), k=0.02, gone=1.0, spread=0.6)

    # ------------------------------------------------ things of wood, cloth and iron
    def beam(self, c, size, yaw=0.0, mat='Wood', tilt=0.0, roll=0.0, uv=None, collide=False):
        self.trim.append((np.array(c, float), np.array(size, float), yaw, tilt, roll, mat, uv, collide))

    def prop(self, what, at, yaw=0.0, scale=1.0):
        self.props.append((what, np.array(at, float), yaw, scale))

    def mark(self, kind, at):
        self.marks.setdefault(kind, []).append(np.array(at, float))

    # ------------------------------------------------ into the world
    def world(self, X, Z):
        R = turn(self.yaw)
        return R[0, 0] * X + R[0, 2] * Z + self.at[0], R[2, 0] * X + R[2, 2] * Z + self.at[2]

    def to_world(self, p):
        return (turn(self.yaw) @ np.atleast_2d(p).T).T + self.at

    def mesh(self, error=0.014, ground=None):
        """The field as a mesh: points, normals, uv, colours (r plaster gone, g soot, b 1, a dust) and the material of each triangle; world space."""
        X, Y, Z = np.meshgrid(*self.ax, indexing='ij', sparse=True)
        wx, wz = self.world(X, Z)
        d = self.d
        if d.min() > 0:                    # nothing solid here: only things and cloths
            return dict(p=np.zeros((0, 3), np.float32), n=np.zeros((0, 3), np.float32), uv=np.zeros((0, 2), np.float32), c=np.zeros((0, 4), np.float32), f=np.zeros((0, 3), np.int64), m=np.zeros(0, np.int64))
        near = np.abs(d) < 0.7
        if self.wear > 0:
            P = np.broadcast_arrays(wx, Y, wz)
            px, py, pz = (p[near].astype(np.float32) for p in P)
            big = noise('broad', px, py, pz, 0.55)
            small = noise('lumps', px, py, pz, 1.35)
            foot = np.exp(-((py - self.at[1] * 0 - 0.12) / 0.26) ** 2)          # washed out over the ground
            soft = self.m[near] != M['MudRoof']
            w = self.wear * np.where(soft, 1.0, 0.35)
            d = d.copy()
            d[near] += w * (0.035 * big + 0.010 * small + 0.05 * foot * np.clip(0.5 + big, 0, 1.5))
        d = self._grounded(d)
        self._d = d
        v, f, _, _ = marching_cubes(d, 0.0, spacing=(self.res,) * 3)
        v = (v + self.o).astype(np.float32)
        f = f.astype(np.int32)              # (turned so that a face looks out of the mud, Unity's way)
        if ground is not None:             # what lies under the ground is never seen
            w = self.to_world(v)
            under = w[:, 1] < ground(w[:, 0], w[:, 2]) - 0.22
            f = f[~under[f].all(1)]
            v, f = _used(v, f)
        # the simplifier takes a share, not an error: thinned less and less until the thinned mesh lies on the field
        for share in (0.982, 0.972, 0.958, 0.94, 0.91, 0.87, 0.82):
            v2, f2 = fast_simplification.simplify(v, f, target_reduction=share, agg=6)
            tri = v2[f2]
            e = np.abs(np.concatenate([self._field(tri.mean(1)), self._field((tri[:, 0] + tri[:, 1]) / 2)]))
            if np.percentile(e, 95) < error:
                break
        return self._dress(v2.astype(np.float32), f2.astype(np.int64))

    def _grounded(self, d):
        """Nothing hangs in the air: pieces that lost all hold on what stands on the ground are gone."""
        from scipy.ndimage import label, binary_dilation, find_objects
        lab, n = label(d < 0)
        if n < 2:
            return d
        size = np.bincount(lab.ravel())
        foot = int(np.clip(np.ceil((0.35 - self.o[1]) / self.res), 1, self.n[1]))
        held = set(np.unique(lab[:, :foot, :])) | {int(size[1:].argmax()) + 1}
        for p in self.posts:                                       # and what stands on columns and posts that are things of their own
            q = [int(round((v - o) / self.res)) for v, o in zip(p, self.o)]
            held |= set(np.unique(lab[tuple(slice(max(0, i - 2), i + 3) for i in q)]))
        self.lost = [(float(size[i]) * self.res ** 3, [round(float(self.o[a] + (b[a].start + b[a].stop) / 2 * self.res), 1) for a in range(3)]) for i, b in enumerate(find_objects(lab), 1) if b is not None and i not in held]
        if d is self.d:
            d = d.copy()
        for i, box in enumerate(find_objects(lab), 1):
            if box is None or i in held:
                continue
            b = tuple(slice(max(0, q.start - 2), q.stop + 2) for q in box)
            here = binary_dilation(lab[b] == i, iterations=2) & ((lab[b] == 0) | (lab[b] == i))
            d[b][here] = np.maximum(np.abs(d[b][here]), 0.05)
        return d

    def _field(self, p):
        return map_coordinates(self._d, ((p - self.o) / self.res).T, order=1, mode='nearest')

    def at_points(self, p):
        """Metres to the nearest surface at points of the site (below 0: inside), while it is being built."""
        return map_coordinates(self.d, ((np.asarray(p, float) - self.o) / self.res).T, order=1, mode='nearest')

    def _pick(self, a, p):
        return map_coordinates(a, ((p - self.o) / self.res).T, order=0, mode='nearest')

    def _soft(self, a, p):
        return map_coordinates(a, ((p - self.o) / self.res).T, order=1, mode='nearest')

    def _dress(self, v, f):
        tri = v[f]
        flat = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        area = np.linalg.norm(flat, axis=1)
        ok = area > 1e-7
        f, tri, flat = f[ok], tri[ok], flat[ok] / area[ok][:, None]
        # normals from the field itself
        e = 0.75 * self.res
        n = np.stack([self._field(v + np.eye(3)[i] * e) - self._field(v - np.eye(3)[i] * e) for i in range(3)], 1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
        mid = tri.mean(1)
        mat = self._pick(self.m, mid - flat * 0.07).astype(int)
        # level tops of mud walls and roofs are smoothed mud
        top = (flat[:, 1] > 0.72) & np.isin(mat, [M['Kahgel'], M['Pakhsa'], M['MudBrick']])
        mat[top] = M['MudRoof']
        # which way the picture lies on each triangle: from the side it faces, round the towers along the curve
        a = np.abs(flat)
        axis = np.where(a[:, 1] > 0.72, 1, np.where(a[:, 0] >= a[:, 2], 0, 2))
        code = axis * 2 + (flat[np.arange(len(flat)), axis] < 0)
        for j, (cx, cz, R) in enumerate(self.round):
            r = np.hypot(mid[:, 0] - cx, mid[:, 2] - cz)
            code = np.where((r < R) & (axis != 1), 10 + j, code)
        key = f.astype(np.int64) * 8192 + code[:, None] * 64 + mat[:, None]
        uniq, back = np.unique(key.ravel(), return_inverse=True)
        idx = (uniq // 8192).astype(int)
        cod = (uniq % 8192) // 64
        mt = (uniq % 64).astype(int)
        p, nn = v[idx], n[idx]
        uv = np.zeros((len(idx), 2), np.float32)
        for ax in range(3):
            for neg in (0, 1):
                q = cod == ax * 2 + neg
                sg = -1.0 if neg else 1.0
                if ax == 0:
                    uv[q] = np.stack([p[q, 2] * -sg, p[q, 1]], 1)
                elif ax == 2:
                    uv[q] = np.stack([p[q, 0] * sg, p[q, 1]], 1)
                else:
                    uv[q] = np.stack([p[q, 0], p[q, 2]], 1)
        f3 = back.reshape(-1, 3)
        for j, (cx, cz, R) in enumerate(self.round):
            q = cod == 10 + j
            if not q.any():
                continue
            ang = np.arctan2(p[q, 0] - cx, p[q, 2] - cz)
            uv[q] = np.stack([ang * (R - 0.35), p[q, 1]], 1)
        # triangles across the seam of a tower: their far points one turn on
        extra_i, extra_u = [], []
        for j, (cx, cz, R) in enumerate(self.round):
            q = np.where(code == 10 + j)[0]
            if not len(q):
                continue
            full = 2 * np.pi * (R - 0.35)
            u = uv[f3[q], 0]
            bad = u.max(1) - u.min(1) > full / 2
            for t in q[bad]:
                for c in range(3):
                    if uv[f3[t, c], 0] < 0:
                        extra_i.append(f3[t, c])
                        extra_u.append(uv[f3[t, c], 0] + full)
                        f3[t, c] = len(idx) + len(extra_i) - 1
        if extra_i:
            ei = np.array(extra_i)
            uv = np.concatenate([uv, np.stack([np.array(extra_u, np.float32), uv[ei, 1]], 1)])
            p, nn, mt = np.concatenate([p, p[ei]]), np.concatenate([nn, nn[ei]]), np.concatenate([mt, mt[ei]])
        # colours
        w = self.to_world(p)
        wx, wy, wz = w.T
        lost = self._soft(self.gone, p)
        pat = noise('patches', wx, wy, wz, 1.9)
        foot = smooth(1.3, 0.1, p[:, 1])
        lost = np.maximum(lost, self.wear * (smooth(1.05, 1.75, pat + foot * 0.45) * 0.85))
        # lime does not hold on earth for long: off in sheets, most of all at the foot where the damp climbs
        lime = np.isin(mt, [M[k] for k in ('Plaster', 'PlasterBlue', 'PlasterOchre', 'PlasterRose', 'Almagra')])
        sheets = noise('patches', wx + 31, wy * 0.8, wz + 7, 0.75) * 0.6 + pat * 0.55
        lost = np.where(lime, np.maximum(lost, min(1.0, self.wear * 1.25) * smooth(0.72, 1.28, sheets + 0.62 * smooth(1.0, 0.0, p[:, 1])) * 0.95), lost)
        soot = self._soft(self.soot, p)
        streak = noise('broad', wx, wy * 0.12, wz, 0.20)
        side = 1 - np.abs(nn[:, 1])
        soot = np.maximum(soot, side * (0.42 * foot ** 2 * np.clip(0.7 + 0.5 * pat, 0, 1) + 0.26 * smooth(0.5, 1.6, streak)))
        soot = np.where(lime, np.maximum(soot, side * 0.34 * smooth(0.1, 1.2, streak)), soot)          # rain run down over it
        dust = 0.55 * smooth(0.45, 0.95, nn[:, 1]) + 0.18 * side * smooth(0.2, 1.4, -pat)
        dust = np.where(lime, np.maximum(dust, side * 0.42 * smooth(1.9, 0.2, p[:, 1])), dust)         # and the street's dust up from below
        col = np.stack([lost, soot, np.ones(len(p)), dust], 1)
        W = turn(self.yaw)
        return dict(p=w.astype(np.float32), n=(W @ nn.T).T.astype(np.float32), uv=uv.astype(np.float32), c=np.clip(col, 0, 1).astype(np.float32), f=f3.astype(np.int64), m=mat)

    def rubble(self):
        """The lumps and broken bricks as one mesh (a lump: a box with its corners knocked about)."""
        out = []
        W = turn(self.yaw)
        for c, size, yaw, tilt, brick in self.clods:
            y = np.linspace(c[1] - 0.8, c[1] + 0.8, 33)
            f = self._field(np.stack([np.full(33, c[0]), y, np.full(33, c[2])], 1))
            solid = np.where(f < 0)[0]
            if len(solid):
                c = np.array((c[0], y[solid[-1]] + size[1] * 0.2, c[2]))
            b = box_mesh(size)
            q = b['p'].copy()
            corner = (np.sign(q) @ np.array([1, 2, 4]) + 7).astype(int) // 2
            jig = np.random.default_rng(int(abs(c[0] * 911 + c[2] * 353) * 100) % 2 ** 31).uniform(0.62 if not brick else 0.9, 1.05, (9, 3))
            q *= jig[corner]
            R = W @ turn(yaw) @ _rx(tilt)
            p = (R @ q.T).T + (W @ c) + self.at
            f3 = b['f']
            col = np.tile(np.array([[0.0 if brick else 0.7, 0.15, 1, 0.35]], np.float32), (len(p), 1))
            out.append(dict(p=p.astype(np.float32), n=(R @ b['n'].T).T.astype(np.float32), uv=b['uv'] + c[[0, 2]].astype(np.float32), c=col, f=f3, m=np.full(len(f3), M['MudBrick' if brick else 'Pakhsa'])))
        return out

    def trims(self):
        """Beams, doors, carpets: boxes with the picture lying along them; world space, one mesh for each material."""
        out = []
        W = turn(self.yaw)
        for c, s, yaw, tilt, roll, mat, uv, collide in self.trim:
            b = box_mesh(s, uv)
            R = W @ turn(yaw) @ _rx(tilt) @ _rz(roll)
            p = (R @ b['p'].T).T + (W @ c) + self.at
            out.append(dict(p=p.astype(np.float32), n=(R @ b['n'].T).T.astype(np.float32), uv=b['uv'], c=np.tile(np.array([[0, 0, 1, 0.0]], np.float32), (len(p), 1)), f=b['f'], m=np.full(len(b['f']), M[mat]), collide=collide))
        return out


def _rx(d):
    a = np.radians(d)
    return np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])


def _rz(d):
    a = np.radians(d)
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])


def _used(v, f):
    u, b = np.unique(f, return_inverse=True)
    return v[u], b.reshape(-1, 3).astype(np.int32)


def box_mesh(size, uv=None):
    """A box of its own size: uv None: metres, the long side along u; 'full': the whole picture on the front and the back."""
    s = np.array(size, float) / 2
    p, n, t, f = [], [], [], []
    long = int(np.argmax(size))
    for ax in range(3):
        for sg in (1, -1):
            u, w = [i for i in range(3) if i != ax]
            if ax == 1:
                u, w = 0, 2
            elif ax == 0:
                u, w = 2, 1
            nn = np.zeros(3)
            nn[ax] = sg
            k = len(p)
            for du, dw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                q = np.zeros(3)
                q[ax] = sg * s[ax]
                q[u] = du * s[u]
                q[w] = dw * s[w]
                p.append(q)
                n.append(nn)
                if uv == 'full' and ax == 2:
                    t.append(((du * sg + 1) / 2, (dw + 1) / 2))
                elif uv == 'flat' and ax == 1:
                    t.append(((du + 1) / 2, (dw + 1) / 2))
                elif uv in ('full', 'flat'):
                    t.append((0.03, 0.03 + 0.02 * dw))
                else:
                    a, b = q[u], q[w]
                    if u != long and ax != long:
                        a, b = b, a
                    t.append((a, b + 0.37 * ax))
            c = np.cross(p[k + 1] - p[k], p[k + 2] - p[k])
            f += [(k, k + 1, k + 2), (k, k + 2, k + 3)] if c @ nn > 0 else [(k, k + 2, k + 1), (k, k + 3, k + 2)]
    return dict(p=np.array(p), n=np.array(n), uv=np.array(t, np.float32), f=np.array(f, np.int64))
