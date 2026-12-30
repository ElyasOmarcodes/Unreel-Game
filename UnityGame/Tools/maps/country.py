"""
The country round a map, to the edge of sight: mountains cut by water as real ones are (a rising land worn down by its
streams), and one great picture of them from above: forests, groves in rows, fields, meadows, bare rock on the steep places,
snow on the heads, each where the ground, the height and the climate would have it. The pictures of these from above were made
with Higgsfield for this game (countryside.py makes them tile).
  country.get('Zahra', near, half) -> a Country: .y(x, z), .parts() for the map's file, .save(path) its picture. near(x, z): the ground
  of the map and close round it, kept as it is; keep(x, z) = 1 also farther out (a valley); lush(x, z): green
  there too (the banks of a stream).
"""
import hashlib, heapq, os, tempfile
import cv2
import numpy as np
from numba import njit
from scipy.ndimage import map_coordinates, gaussian_filter, zoom
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import Delaunay
from kit import noise, smooth

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, '../../Models/Maps/textures')
SRC = os.path.join(HERE, 'country')                   # the pictures from above, tiling
R, WARP = 1150.0, 0.62                                 # how far it goes; the great picture is finer near the map

LOOKS = dict(
    # al-Andalus in spring: olive groves and little fields on the low hills, holm oaks and maquis above, pine woods in the
    # valleys, pale limestone, and over it all the snows of the Sierra Nevada
    Zahra=dict(seed=37, plain=150.0, high=250.0, face=25, low=.36, hills=.17, steep=.80, bare=1.02, snow=(176, 226), tree=185, round=1.0,
               open='maquis', wood='pines', rock='limestone', grove='olives', field='vega', woods=.62, groves=.92, fields=.5, tint=dict(maquis=(.95, 1.0, .92, .84), limestone=(.70, .65, .56, 1), olives=(1.0, 1.0, 1.0, .9))),
    # an old industrial town between wooded mountains: fields and orchards round it, beech and spruce, green alps, grey crags
    City=dict(seed=23, plain=230.0, high=240.0, face=-20, low=.55, hills=.12, steep=.95, bare=.86, snow=(150, 205), tree=140, round=.6,
              open='alp', wood='forest', rock='crag', grove='forest', field='farmland', woods=.92, groves=.42, fields=.8, tint={}),
    # Steel City's harbour: a plain of fields and thickets, green hills and grey crags behind the works
    Works=dict(seed=41, plain=330.0, high=230.0, face=0, low=.62, hills=.12, steep=.90, bare=.84, snow=(400, 500), tree=170, round=.7,
               open='alp', wood='forest', rock='crag', grove='maquis', field='farmland', woods=.90, groves=.5, fields=.75, tint=dict(alp=(.94, .92, .84, .85))),
    # the Aegean in summer: maquis and thyme, pine woods, olive groves at the foot, limestone crags; low islands across the water
    Hill=dict(seed=59, plain=215.0, high=240.0, face=-8, low=.24, hills=.16, steep=.85, bare=.94, snow=(400, 500), tree=165, round=.9,
              open='maquis', wood='pines', rock='limestone', grove='olives', field='vega', woods=.52, groves=.95, fields=.35, tint=dict(maquis=(1.02, .98, .84, .80), limestone=(.82, .77, .68, 1), olives=(1.0, 1.0, .95, .85), pines=(1.0, 1.0, .95, .9))),
    # the Hindu Kush: bare dry slopes, dark ribs of rock, snow far up
    Village=dict(seed=11, plain=170.0, high=300.0, face=15, low=.55, hills=.14, steep=.95, bare=.62, snow=(150, 215), tree=0, round=.35,
                 open='desert', wood='desert', rock='ridge', grove='desert', field='desert', woods=0, groves=0, fields=0, tint={}),
)


@njit(cache=True)
def _wear(h, U, K, m, dt, steps, dx, fixed, D, most, seed):
    """A land that rises (U) and is cut by its streams (stream power, solved from the mouths upwards), its slopes creeping (D),
    none steeper than (most) its stone allows."""
    np.random.seed(seed)
    n = h.shape[0]
    N = n * n
    di = np.array([1, -1, 0, 0, 1, 1, -1, -1])
    dj = np.array([0, 0, 1, -1, 1, -1, 1, -1])
    dl = np.array([1, 1, 1, 1, 1.41421356, 1.41421356, 1.41421356, 1.41421356]) * dx
    f = h.copy().ravel()
    u = U.ravel()
    fx = fixed.ravel()
    most = most.ravel()
    area = np.empty(N)
    for step in range(steps):
        done = np.zeros(N, np.uint8)
        order = np.empty(N, np.int64)
        fill = f.copy()
        heap = [(0.0, 0)]
        heap.pop()
        for k in range(N):
            if fx[k]:
                done[k] = 1
                heapq.heappush(heap, (f[k], k))
        c = 0
        while len(heap):
            v, k = heapq.heappop(heap)
            order[c] = k
            c += 1
            i, j = k // n, k % n
            for q in range(8):
                a, b = i + di[q], j + dj[q]
                if 0 <= a < n and 0 <= b < n:
                    l = a * n + b
                    if not done[l]:
                        done[l] = 1
                        fill[l] = max(f[l], v + 1e-3)
                        heapq.heappush(heap, (fill[l], l))
        rec = np.empty(N, np.int64)
        dist = np.ones(N)
        for k in range(N):
            rec[k] = k
            if fx[k]:
                continue
            i, j = k // n, k % n
            best = 0.0
            for q in range(8):
                a, b = i + di[q], j + dj[q]
                if 0 <= a < n and 0 <= b < n:
                    l = a * n + b
                    s = (fill[k] - fill[l]) / dl[q] * (.55 + .9 * np.random.random())     # (so that no valley follows the net)
                    if s > best:
                        best, rec[k], dist[k] = s, l, dl[q]
        area[:] = dx * dx
        for c in range(N - 1, -1, -1):
            k = order[c]
            if rec[k] != k:
                area[rec[k]] += area[k]
        for c in range(N):
            k = order[c]
            if rec[k] == k:
                continue
            F = K * dt * area[k] ** m / dist[k]
            top = max(f[k], fill[k] - 2e-3) + dt * u[k]
            f[k] = min((top + F * f[rec[k]]) / (1 + F), f[rec[k]] + most[k] * dist[k])
        g = f.copy()
        for i in range(1, n - 1):
            for j in range(1, n - 1):
                k = i * n + j
                if not fx[k]:
                    f[k] = g[k] + D * (g[k + 1] + g[k - 1] + g[k + n] + g[k - n] - 4 * g[k])
    return f.reshape(n, n), area.reshape(n, n)


def _n(x, z, size, seed, kind='broad'):
    return noise(kind, x.astype(np.float32) + 31.7 * seed, np.full(x.shape, 3.0 + 5.3 * seed, np.float32), z.astype(np.float32) - 17.1 * seed, size)


def get(name, near, half, keep=None, lush=None):
    """The country of a map, worked out once (kept with the temporary files until this file or the ground near the map changes)."""
    g = np.linspace(-R, R, 47)
    X, Z = np.meshgrid(g, g)
    h = hashlib.sha1(open(__file__, 'rb').read())
    for a in (near(X, Z), near(X / 8, Z / 8)) + ((keep(X, Z), keep(X / 8, Z / 8)) if keep else ()):
        h.update(np.round(a, 3).astype(np.float32).tobytes())
    path = os.path.join(tempfile.gettempdir(), f'country_{name}_{h.hexdigest()[:16]}.npz')
    c = Country.__new__(Country)
    c.name, c.look, c.half, c.near, c.lush = name, dict(LOOKS[name], white='snow', lush='maquis'), half, near, lush
    if os.path.exists(path):
        d = np.load(path)
        c.H, c.plain = d['H'].astype(np.float64), float(d['plain'])
        c.net()
    else:
        c.raise_(keep)
        np.savez(path + '.%d.npz' % os.getpid(), H=c.H.astype(np.float32), plain=c.plain)
        os.replace(path + '.%d.npz' % os.getpid(), path)
    return c


class Country:
    def net(self):
        m = int(2 * R / 2.4) + 1
        self.fx = np.linspace(-R, R, m)
        self.X, self.Z = np.meshgrid(self.fx, self.fx, indexing='ij')

    def raise_(self, keep=None):
        near, half, L = self.near, self.half, self.look
        plain0 = float(np.mean(near(*np.meshgrid(np.linspace(-half, half, 9), np.linspace(-half, half, 9)))))
        sd = L['seed']

        def net(n):
            ax = np.linspace(-R, R, n)
            X, Z = np.meshgrid(ax, ax, indexing='ij')
            r, a = np.hypot(X, Z), np.arctan2(X, Z)
            q = r + 60 * _n(X, Z, 150.0, sd) + 30 * _n(X, Z, 60.0, sd + 1)
            amp = L['low'] + (1 - L['low']) * (np.cos((a - np.radians(L['face'])) / 2) ** 2) ** 1.6
            U = (L['hills'] * smooth(L['plain'], L['plain'] + 190, q) + (1 - L['hills']) * smooth(L['plain'] + 120, 660, q)) * amp * smooth(1140, 960, r) * (1 + .5 * _n(X, Z, 200.0, sd + 2))
            fixed = (q < L['plain'] if keep is None else (q < L['plain']) | (keep(X, Z) > .5)) | (r > 1120) | (np.abs(X) == R) | (np.abs(Z) == R)
            wob = lambda s: .55 * _n(X, Z, s, sd + 20) + .3 * _n(X, Z, s * .45, sd + 21) + .15 * _n(X, Z, s * .2, sd + 22)
            return ax, X, Z, r, np.clip(U, 0, None), fixed, wob, L['steep'] + .30 * wob(90.0)
        ax, X, Z, r, U, fixed, wob, most = net(144)
        h = np.where(fixed, 0, 60 * U.clip(0, 1) * (1 + 1.6 * wob(110.0)) + 14 * wob(70.0) + 14)
        h, _ = _wear(h.astype(float), U * 4, .20, .45, 1.0, 90, ax[1] - ax[0], fixed, .20, most, sd)
        ax, X, Z, r, U, fixed, wob, most = net(400)
        h = np.where(fixed, 0, zoom(h, 400 / 144, order=3))
        h = np.where(fixed, 0, h * (1 + .10 * wob(40.0)) + 1.5 * wob(16.0))
        h, _ = _wear(h.astype(float), U * 4, .20, .45, 1.0, 30, ax[1] - ax[0], fixed, .10 + .10 * L['round'], most, sd)
        k = L['high'] / np.percentile(h[(r > 420) & (r < 1000)], 99.7)
        h = plain0 + h * min(k, 1.25)
        # the plain round the map goes on as the map's own ground lies, and flows into the hills
        w = smooth(L['plain'] + 90, L['plain'] - 20, r)
        if keep is not None:
            w = np.maximum(w, keep(X, Z))
        h = h + (near(X, Z) - plain0) * w
        self.plain = plain0
        # finer: folds and ledges the wide net does not hold
        self.net()
        fx, m = self.fx, len(self.fx)
        c = np.stack([(self.X.ravel() + R) / (ax[1] - ax[0]), (self.Z.ravel() + R) / (ax[1] - ax[0])])
        H = map_coordinates(h, c, order=3, mode='nearest').reshape(m, m)
        rr = np.hypot(self.X, self.Z)
        gx, gz = np.gradient(gaussian_filter(H, 4), fx[1] - fx[0])
        steep = np.hypot(gx, gz)
        rise = np.clip((H - plain0) / L['high'], 0, 1)
        rough = smooth(.32, .85, steep) * smooth(.12, .45, rise)
        ridg = lambda s, sd: 1 - 2 * np.abs(_n(self.X, self.Z, s, sd)).clip(0, 1)
        H = H + rough * (5.5 * ridg(24.0, L['seed'] + 5) + 3.0 * ridg(11.0, L['seed'] + 6)) + (1 - rough) * smooth(L['plain'], L['plain'] + 90, rr) * (1.4 * _n(self.X, self.Z, 26.0, L['seed'] + 7))
        ledge = 13.0
        t = H / ledge + .35 * _n(self.X, self.Z, 70.0, L['seed'] + 8)
        H = H + rough * .55 * ledge * (smooth(.25, .75, t - np.floor(t)) - (t - np.floor(t))) * (1 - .5 * L['round'])
        w = smooth(half + 4, half + 60, np.maximum(np.abs(self.X), np.abs(self.Z)))
        if keep is not None:
            w = np.minimum(w, 1 - keep(self.X, self.Z))
        self.H = near(self.X, self.Z) * (1 - w) + H * w

    def _grid(self, A, x, z, order=1):
        s = self.fx[1] - self.fx[0]
        x, z = np.asarray(x, float), np.asarray(z, float)
        return map_coordinates(A, np.stack([(x.ravel() + R) / s, (z.ravel() + R) / s]), order=order, mode='nearest').reshape(x.shape)

    def y(self, x, z):
        return self._grid(self.H, x, z)

    def parts(self):
        """(name, mesh, in the way of bullets): what lies near the map in four pieces, the rest in ten, each drawn only when in sight."""
        m = self.mesh()
        c = m['p'][m['f']].mean(1)
        r, a = np.hypot(c[:, 0], c[:, 2]), np.arctan2(c[:, 0], c[:, 2]) / (2 * np.pi) % 1.0
        close = r < 300
        for k in range(4):
            yield f'Country_{k}', dict(m, f=m['f'][close & ((a * 4).astype(int) == k)]), True
        for k in range(10):
            yield f'Country_far_{k}', dict(m, f=m['f'][~close & ((a * 10).astype(int) == k)]), False

    def _weights(self):
        """What grows where: weights of open land, wood, rock, grove, field, snow (they need not add up)."""
        L, H, X, Z = self.look, self.H, self.X, self.Z
        s = self.fx[1] - self.fx[0]
        G = gaussian_filter(H, 1.6)
        gx, gz = np.gradient(G, s)
        steep = np.hypot(gx, gz)
        up = H - self.plain
        curve = gaussian_filter(H, 3) - gaussian_filter(H, 14)            # ridges above their surroundings, gullies below
        n1, n2, n3 = _n(X, Z, 60.0, L['seed'] + 11), _n(X, Z, 21.0, L['seed'] + 12), _n(X, Z, 150.0, L['seed'] + 13)
        rel = up / L['high']
        rock = smooth(L['bare'], L['bare'] + .24, steep + .14 * n2 + .10 * n1 + .03 * curve + .30 * smooth(.50, .95, rel))
        snow = smooth(L['snow'][0], L['snow'][1], up + 16 * n1 + 7 * n2 - 18 * np.clip(steep - .7, 0, 1) - .7 * curve) * smooth(1.55, 1.05, steep)
        gentle = smooth(.30, .14, steep)
        field = gentle * smooth(1.0 - L['fields'] * 2, 1.0 - L['fields'] * 2 + .25, n3 + .5) * smooth(.22, .10, rel) if L['fields'] else 0 * H
        grove = smooth(.62, .44, steep) * smooth(-.1, .15, n1 * .7 + n3 + L['groves'] - .45) * smooth(.46, .30, rel) if L['groves'] else 0 * H
        wood = smooth(-.12, .12, n1 * .62 + n2 * .62 + (L['woods'] - .5) * 2 - .035 * curve) * smooth(L['tree'] + 18, L['tree'] - 22, up + 9 * n2) * smooth(.03, .10, rel + .05 * n3) if L['woods'] else 0 * H
        self.w = dict(rock=rock, snow=snow, field=field, grove=grove * (1 - field), wood=wood)
        self.shade = np.clip(1 + .030 * curve, .62, 1.22)

    def mesh(self, error=.0042):
        """As few triangles as the eye needs: the allowed error grows with the distance."""
        n, H = len(self.fx), self.H
        rr = np.maximum(np.maximum(np.abs(self.X), np.abs(self.Z)), self.half)
        allow = error * np.hypot(self.X, self.Z).clip(self.half * 1.3)
        inside = np.maximum(np.abs(self.X), np.abs(self.Z)) < self.half - 4
        far = np.hypot(self.X, self.Z) > R - 40
        pick = np.zeros((n, n), bool)
        c = 24
        pick[::c, ::c] = True
        k = np.hypot(self.X, self.Z) < 330
        fine = np.zeros((n, n), bool)
        fine[::7, ::7] = True
        pick |= fine & k
        q = np.stack([self.X.ravel(), self.Z.ravel()], 1)
        for it in range(8):
            ii, jj = np.where(pick)
            pts = np.stack([self.fx[ii], self.fx[jj]], 1)
            tri = Delaunay(pts)
            est = LinearNDInterpolator(tri, H[ii, jj])(q).reshape(n, n)
            e = np.where(inside | far | np.isnan(est), 0, np.abs(est - H) / allow)
            if (e > 1).mean() < 1e-3:
                break
            b = 9 if it < 3 else 6 if it < 6 else 4
            m = (n // b) * b
            blk = e[:m, :m].reshape(m // b, b, m // b, b).transpose(0, 2, 1, 3).reshape(m // b, m // b, -1)
            best = blk.argmax(2)
            a, d = np.where(blk.max(2) > 1)
            pick[a * b + best[a, d] // b, d * b + best[a, d] % b] = True
        ii, jj = np.where(pick)
        # a clean seam where the map's own ground ends
        ring = lambda h, st: np.unique(np.round(np.concatenate([np.stack([g, np.full_like(g, v)], 1) for g in (np.linspace(-h, h, int(2 * h / st)),) for v in (-h, h)] + [np.stack([np.full_like(g, v), g], 1) for g in (np.linspace(-h, h, int(2 * h / st)),) for v in (-h, h)]), 3), axis=0)
        inner = self.half - 2.0                                            # (it goes on a little under the map's own ground: no crack between them)
        seam = np.concatenate([ring(self.half, 4.0), ring(inner, 8.0)])
        pts = np.stack([self.fx[ii], self.fx[jj]], 1)
        o = np.maximum(np.abs(pts[:, 0]), np.abs(pts[:, 1]))
        pts = np.concatenate([pts[(o > self.half + 1.5) & (np.hypot(*pts.T) < R - 20)], seam])
        tri = Delaunay(pts)
        f = tri.simplices.astype(np.int64)
        mid = pts[f].mean(1)
        f = f[np.maximum(np.abs(mid[:, 0]), np.abs(mid[:, 1])) > inner]
        e = 3.0
        x, z = pts.T
        y = self.y(x, z)
        on = np.maximum(np.abs(x), np.abs(z)) < self.half + .1
        y = np.where(on, self.near(x, z) - np.where(np.maximum(np.abs(x), np.abs(z)) < inner + .1, .7, .06), y)
        p = np.stack([x, y, z], 1)
        t = p[f]
        up = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 1] < 0
        f[up] = f[up][:, ::-1]
        nn = np.stack([-(self.y(x + e, z) - self.y(x - e, z)) / (2 * e), np.ones_like(x), -(self.y(x, z + e) - self.y(x, z - e)) / (2 * e)], 1)
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        return dict(p=p.astype(np.float32), n=nn.astype(np.float32), uv=self.uv(x, z).astype(np.float32), c=np.tile(np.array([[0, 0, 1, 0]], np.float32), (len(p), 1)), f=f)

    @staticmethod
    def uv(x, z):
        """Where a place lies in the great picture (its middle finer than its edge)."""
        r = np.maximum(np.hypot(x, z), 1.0)
        k = (r / R) ** WARP / r
        return np.stack([.5 + .5 * x * k, .5 + .5 * z * k], -1)

    def paint(self, size=2048):
        self._weights()
        c = (np.arange(size) + .5) / size * 2 - 1
        U, V = np.meshgrid(c, c)                                          # [row v, column u]
        q = np.hypot(U, V)
        r = np.minimum(q, 1.0) ** (1 / WARP) * R
        x, z = U / np.maximum(q, 1e-6) * r, V / np.maximum(q, 1e-6) * r
        L = self.look
        w = {k: self._grid(v, x, z) for k, v in self.w.items()}
        n1 = _n(x, z, 90.0, 3)

        rng = np.random.default_rng(L['seed'])
        jump = rng.random((64, 64, 2)).astype(np.float32)

        def look(kind, metres):
            img = cv2.imread(os.path.join(SRC, L[kind] + '.jpg'))[..., ::-1].astype(np.float32) / 255
            img = img ** 2.2
            # laid as patches torn from the picture anywhere, so that nothing is seen to repeat (three to a place, on a net of triangles)
            g = metres * .42
            u, v = x / g, z / g
            s_ = (u + v) * .36602540378
            iu, iv = np.floor(u + s_), np.floor(v + s_)
            t = (iu + iv) * .2113248654
            fu, fv = u - (iu - t), v - (iv - t)
            q1 = (fu > fv).astype(np.float32)
            spots = []
            for di, dj, k in ((0, 0, 0.0), (q1, 1 - q1, .2113248654), (1, 1, .4226497308)):
                du, dv = fu - di + k, fv - dj + k
                w_ = np.maximum(.5 - du * du - dv * dv, 0) ** 5
                ci, cj = (iu + di).astype(int) % 64, (iv + dj).astype(int) % 64
                spots.append((w_.astype(np.float32), jump[ci, cj]))
            total = sum(w_ for w_, _ in spots) + 1e-9
            out = np.zeros(x.shape + (3,), np.float32)
            # near the map the picture is finer: the same picture at two sizes
            for n, k in ((int(metres / .95), smooth(420, 330, r)), (int(metres / 1.6), smooth(330, 420, r))):
                s = cv2.resize(img, (n, n), interpolation=cv2.INTER_AREA)
                pad = np.pad(s, ((1, 1), (1, 1), (0, 0)), mode='wrap')
                for w_, o in spots:
                    out += cv2.remap(pad, ((x / metres + o[..., 0]) % 1.0 * n + .5).astype(np.float32), ((-z / metres + o[..., 1]) % 1.0 * n + .5).astype(np.float32), cv2.INTER_LINEAR) * (w_ / total * k)[..., None].astype(np.float32)
            lum = out @ np.array([.3, .59, .11], np.float32)
            t = L['tint'].get(L[kind], (1, 1, 1, 1))
            out = lum[..., None] + (out - lum[..., None]) * t[3]                  # (how much of its colour is left)
            return out * np.array(t[:3], np.float32), lum / lum.mean()
        col, hi = look('open', 46.0)
        grain = np.full(x.shape, .32, np.float32)                              # 0: crowns, .5: nothing, 1: cracked rock

        def lay(kind, metres, k, crisp=.35, stone=0.0):
            nonlocal col, hi, grain
            c2, h2 = look(kind, metres)
            k = np.clip((k - .5) * 2.4 + (h2 - hi) * crisp + .5, 0, 1) * (k > .02)
            col = col * (1 - k[..., None]) + c2 * k[..., None]
            hi = hi * (1 - k) + h2 * k
            grain = grain * (1 - k) + stone * k
        if L['fields']:
            lay('field', 330.0, w['field'], .1, .4)
        if L['groves']:
            lay('grove', 78.0, w['grove'], .2, .34)
        if L['woods']:
            lay('wood', 62.0, w['wood'], -.35)
        if self.lush is not None:
            lay('lush', 46.0, self.lush(x, z), .3, .3)
        lay('rock', 120.0, w['rock'], .5, 1.0)
        lay('white', 210.0, w['snow'], .25, .72)
        col = col * self._grid(self.shade, x, z)[..., None]
        col = col * (1 + .10 * _n(x, z, 200.0, 5) + .06 * _n(x, z, 40.0, 6))[..., None]
        return np.clip(col, 0, 1) ** (1 / 2.2), grain

    def join(self, P, band=16.0, by=2.5):
        """The map's own ground picture (land.Paint) goes over into the country's at its border."""
        self.done = rgb, grain = self.paint()
        m = np.maximum(np.abs(P.x), np.abs(P.z))
        k = smooth(self.half - band, self.half - .5, m + by * _n(P.x, P.z, 6.0, 9) * smooth(self.half - .5, self.half - 4, m))[..., None]
        q = (self.uv(P.x, P.z) * rgb.shape[0] - .5).astype(np.float32)
        P.rgb = P.rgb * (1 - k) + cv2.remap(rgb.astype(np.float32), q[..., 0], q[..., 1], cv2.INTER_LINEAR) * k

    def save(self, path, size=2048, quality=90):
        rgb, grain = self.done if hasattr(self, 'done') else self.paint(size)
        cv2.imwrite(path + '.jpg', (rgb[::-1, :, ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, quality])
        cv2.imwrite(path + '_a.jpg', cv2.resize((grain[::-1] * 255).astype(np.uint8), (size // 2, size // 2), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == '__main__':
    import sys, time, importlib
    name = sys.argv[1]
    t = time.time()
    c = importlib.import_module(name.lower()).country_()
    print('land %.1f s' % (time.time() - t), c.H.max(), flush=True)
    m = c.mesh()
    print('mesh %.1f s' % (time.time() - t), len(m['f']), flush=True)
    c.save(sys.argv[2])
    print('painted %.1f s' % (time.time() - t))
    np.savez(sys.argv[2] + '.npz', **m)
