"""
What Al-Zahra is built of (zahra.py puts it together): horseshoe arches of red and cream stones on marble columns, tiled
roofs with every row of tiles made, halls of naves, the palace round its long pool, the great portico, pavilions,
fountains and channels, clipped hedges, the walls of the city with their towers and gates.
Solid shapes go into the field of the Site (kit.py); what the field is too coarse for (stones of an arch, shafts, capitals,
rows of tiles) is made as a mesh of its own that sits in it.
"""
import numpy as np
from kit import M, smooth, noise, box_mesh, turn
import town as T
from houses import door, window, furnish

SHAFTS = ('MarblePink', 'MarbleBlue')
HORSE = 0.58                    # radius of a horseshoe over the width of its opening
CROWN = 0.874                   # its crown stands this times the width over its springing


class Skin:
    """Faces put together one by one."""
    def __init__(self):
        self.p, self.n, self.uv, self.c, self.f, self.m = [], [], [], [], [], []

    def face(self, q, n, uv, mat, c=(0, 0.05, 1, 0)):
        q = [np.asarray(v, float) for v in q]
        k = len(self.p)
        n = np.asarray(n, float)
        many = n.ndim == 2
        self.p += q
        self.n += list(n) if many else [n] * len(q)
        self.uv += [tuple(v) for v in uv]
        self.c += [tuple(v) for v in c] if np.ndim(c) == 2 else [c] * len(q)
        out = n.mean(0) if many else n
        for i in range(1, len(q) - 1):
            t = (k, k + i, k + i + 1)
            if np.cross(q[i] - q[0], q[i + 1] - q[0]) @ out < 0:
                t = (k, k + i + 1, k + i)
            self.f.append(t)
            self.m.append(M[mat])

    def box(self, c, size, mat, yaw=0.0, col=(0, 0.05, 1, 0)):
        b = box_mesh(size)
        R = turn(yaw)
        k = len(self.p)
        self.p += list((R @ b['p'].T).T + np.asarray(c, float))
        self.n += list((R @ b['n'].T).T)
        self.uv += [tuple(v) for v in b['uv']]
        self.c += [col] * len(b['p'])
        self.f += [tuple(t + k) for t in b['f']]
        self.m += [M[mat]] * len(b['f'])

    def lathe(self, x, z, prof, sides, mat, col=(0, 0.05, 1, 0)):
        """Turned about an upright axis: (radius, height) from below to above."""
        prof = np.array(prof, float)
        a = np.arange(sides + 1) * 2 * np.pi / sides
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
        for i in range(len(prof) - 1):
            (r0, y0), (r1, y1) = prof[i], prof[i + 1]
            up = np.array((y1 - y0, r0 - r1)) / max(1e-6, np.hypot(y1 - y0, r0 - r1))
            for k in range(sides):
                q = [(x + r * np.sin(t), y, z + r * np.cos(t)) for r, y, t in ((r0, y0, a[k]), (r0, y0, a[k + 1]), (r1, y1, a[k + 1]), (r1, y1, a[k]))]
                n = np.array([(up[0] * np.sin(t), up[1], up[0] * np.cos(t)) for t in (a[k], a[k + 1], a[k + 1], a[k])])
                w = max(prof[:, 0].max(), 0.05)
                self.face(q, n, [(w * a[k], run[i]), (w * a[k + 1], run[i]), (w * a[k + 1], run[i + 1]), (w * a[k], run[i + 1])], mat, col)

    def out(self):
        if not self.f:
            return None
        return dict(p=np.array(self.p, np.float32), n=np.array(self.n, np.float32), uv=np.array(self.uv, np.float32), c=np.array(self.c, np.float32), f=np.array(self.f, np.int64), m=np.array(self.m, np.int64))


def give(s, near, far=None, collide=True):
    a, b = near.out(), far.out() if far is not None and far is not False else far
    if a is not None:
        s.piece(a, b, collide)


# ---------------------------------------------------------------- arches and columns
def column(sk, x, y, z, h, r=0.17, mat='MarblePink', far=False):
    """A shaft of marble on its base, with a carved capital and the block on it that carries the arches."""
    if far:
        sk.lathe(x, z, [(r * 1.1, y), (r * 0.92, y + h - 0.5), (r * 1.6, y + h - 0.2)], 5, mat)
        sk.box((x, y + h - 0.1, z), (r * 3.0, 0.2, r * 3.0), 'Stucco')
        return
    sk.box((x, y + 0.05, z), (r * 3.1, 0.12, r * 3.1), 'Marble')
    sk.lathe(x, z, [(r * 1.5, y + 0.10), (r * 1.55, y + 0.15), (r * 1.45, y + 0.20), (r * 1.18, y + 0.23), (r * 1.3, y + 0.27), (r * 1.02, y + 0.31)], 10, 'Marble')
    sk.lathe(x, z, [(r * 1.02, y + 0.30), (r * 1.0, y + h * 0.4), (r * 0.88, y + h - 0.62)], 10, mat)
    sk.lathe(x, z, [(r * 0.98, y + h - 0.64), (r * 1.02, y + h - 0.60), (r * 0.94, y + h - 0.57), (r * 1.12, y + h - 0.44), (r * 1.08, y + h - 0.42), (r * 1.42, y + h - 0.27), (r * 1.62, y + h - 0.20)], 10, 'Stucco')
    sk.box((x, y + h - 0.165, z), (r * 3.0, 0.07, r * 3.0), 'Marble')
    sk.box((x, y + h - 0.065, z), (r * 3.4, 0.13, r * 3.4), 'Ashlar')


def _voussoirs(sk, at, w, yc, half, band, lim, n, mats=('Almagra', 'Plaster'), soffit=True):
    """The ring of an arch: wedge stones by turns red and cream, standing a little out of both faces. at(u, y, v) -> point."""
    R = HORSE * w
    end = np.pi - np.arcsin(min(1.0, (w / 2) / R))
    a = np.linspace(-end, end, n + 1)
    r0 = R - 0.012
    r1 = lambda t: min(R + band, (lim - 0.004) / max(abs(np.sin(t)), 1e-6))
    pt = lambda r, t, v: at(r * np.sin(t), yc + r * np.cos(t), v)
    ax = at(0, 0, 1) - at(0, 0, 0)
    for i in range(n):
        t0, t1 = a[i], a[i + 1]
        mat = mats[(i + (n // 2)) % 2]
        m = (t0 + t1) / 2
        rad = at(np.sin(m), np.cos(m), 0) - at(0, 0, 0)
        shade = (0.0, 0.10 + 0.10 * ((i * 7) % 3) / 2, 1, 0.05)
        for q in (-1, 1):
            v = q * half
            sk.face([pt(r0, t0, v), pt(r1(t0), t0, v), pt(r1(t1), t1, v), pt(r0, t1, v)], ax * q, [(r0 * t0, r0), (r0 * t0, r1(t0)), (r0 * t1, r1(t1)), (r0 * t1, r0)], mat, shade)
            if r1(m) >= R + band - 1e-3:
                sk.face([pt(r1(t0), t0, v), pt(r1(t1), t1, v), pt(r1(t1), t1, v - q * 0.07), pt(r1(t0), t0, v - q * 0.07)], rad, [(r0 * t0, 0), (r0 * t1, 0), (r0 * t1, 0.07), (r0 * t0, 0.07)], mat, shade)
        if soffit:
            sk.face([pt(r0, t0, -half), pt(r0, t1, -half), pt(r0, t1, half), pt(r0, t0, half)], -rad, [(r0 * t0, 0), (r0 * t1, 0), (r0 * t1, 2 * half), (r0 * t0, 2 * half)], mat, shade)


def _frame(s, x, z, axis):
    dx, dz = (1.0, 0.0) if axis == 'x' else (0.0, 1.0)
    return lambda u, y, v: np.array((x + dx * u + dz * v, y, z + dz * u + dx * v))


def _open(s, x, z, axis, w, spring, y, deep, rect):
    """The opening of a horseshoe cut through a wall."""
    R = HORSE * w
    yc = y + spring + np.sqrt(R * R - w * w / 4)

    def f(X, Y, Z):
        u, v = (X - x, Z - z) if axis == 'x' else (Z - z, X - x)
        d = np.sqrt(u * u + (Y - yc) ** 2) - R - 0.03
        d = np.maximum(d, y + spring - 0.06 - Y)
        if rect:
            d = np.minimum(d, np.maximum(np.abs(u) - w / 2, np.maximum(y - 0.05 - Y, Y - (y + spring + 0.02))))
        return np.maximum(d, np.abs(v) - deep / 2)
    a, b = (R + 0.1, deep / 2) if axis == 'x' else (deep / 2, R + 0.1)
    s.cut(f, (x - a, y - 0.05, z - b), (x + a, yc + R + 0.1, z + b), k=0.02)
    return yc


def horseshoe(s, x, z, axis, w=1.6, spring=1.7, y=0.0, t=0.5, band=0.30, n=13, deep=None, alfiz=True, jamb=True):
    """A doorway under a horseshoe arch in a wall t thick, with a square frame of carved stone round its head."""
    yc = _open(s, x, z, axis, w, spring, y, deep or t + 1.0, True)
    at = _frame(s, x, z, axis)
    near, far = Skin(), Skin()
    half = t / 2 + 0.045
    _voussoirs(near, at, w, yc, half, band, 9.0, n)
    _voussoirs(far, at, w, yc, half, band, 9.0, max(7, n // 2 | 1), soffit=False)
    yaw = 0 if axis == 'x' else 90
    R = HORSE * w + band
    if jamb:
        for q in (-1, 1):
            for sk in (near, far):
                sk.box(at(q * (w / 2 + 0.10), y + spring - 0.07, 0), (0.34, 0.16, t + 0.16), 'Marble', yaw)
    if alfiz:
        top = yc + R + 0.10
        low = y + spring - 0.05
        for q in (-1, 1):
            v = q * (t / 2 + 0.02)
            for sk in (near, far):
                sk.box(at(0, top + 0.09, v), (2 * R + 0.56, 0.18, 0.09), 'Stucco', yaw)
                for e in (-1, 1):
                    sk.box(at(e * (R + 0.19), (top + low) / 2, v), (0.18, top - low, 0.08), 'Stucco', yaw)
    give(s, near, far)
    return yc + HORSE * w


def arcade(s, a, b, n, spring, top, t=0.5, y=0.0, mat='Plaster', cw=0.50, band=0.36, r=0.17, rings=13, shafts=SHAFTS, skip=(), ends=True, cap=True, twin=False):
    """Arches in a row from a to b (x, z; along x or z) on columns, the wall over them up to 'top'. skip: bays whose stones have fallen."""
    a, b = np.array(a, float), np.array(b, float)
    axis = 'x' if abs(b[0] - a[0]) > abs(b[1] - a[1]) else 'z'
    L = np.hypot(*(b - a))
    e = (b - a) / L
    bay = L / n
    w = bay - cw
    s.wall(a, b, y + top, t=t, top=t, y0=y + spring - 0.02, mat=mat, wave=0.0, r=0.03, end=0.0 if not ends else 0.25)
    near, far = Skin(), Skin()
    yaw = 0 if axis == 'x' else 90
    for i in range(n):
        c = a + e * bay * (i + 0.5)
        yc = _open(s, c[0], c[1], axis, w, spring, y, t + 1.0, False)
        if i in skip:
            continue
        at = _frame(s, c[0], c[1], axis)
        _voussoirs(near, at, w, yc, t / 2 + 0.045, band, bay / 2, rings)
        _voussoirs(far, at, w, yc, t / 2 + 0.045, band, bay / 2, max(7, rings // 2 | 1), soffit=False)
        crown = yc + HORSE * w + band
        if cap and crown + 0.30 < y + top:
            for sk in (near, far):
                for q in (-1, 1):
                    sk.box(at(0, crown + 0.14, q * (t / 2 + 0.02)), (bay, 0.16, 0.09), 'Stucco', yaw)
    for i in range(n + 1):
        c = a + e * bay * i
        if i in (0, n) and ends:
            s.box((c[0], y + spring / 2 - 0.2, c[1]), (0.62, spring + 0.4, 0.62), mat=mat, r=0.04)
            continue
        if i in skip and i - 1 in skip or i in skip and i == 0:
            continue
        m = shafts[i % len(shafts)]
        for d in ((-0.2, 0.2) if twin else (0,)):
            p = c + e[::-1] * d
            column(near, p[0], y, p[1], spring, r, m)
            column(far, p[0], y, p[1], spring, r, m, far=True)
            for h in (spring + 0.1, top - 0.15):
                s.hold(p[0], y + h, p[1])
    give(s, near, far)
    return w


# ---------------------------------------------------------------- roofs
PER = 0.26                     # one row of tiles and its channel; the picture has ten of them


def tiles(s, x0, x1, z0, z1, y, pitch=0.42, axis='x', hip=False, over=0.45, wall='Plaster', rafters=True, body=True):
    """A roof of barrel tiles over a block whose walls end at y; its ridge along axis."""
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    long_, span = (x1 - x0, z1 - z0) if axis == 'x' else (z1 - z0, x1 - x0)
    rise = pitch * span / 2
    if body:
        s.gable(x0, x1, z0, z1, y, rise, axis, hip, mat=wall)
    half = span / 2 + over
    La = long_ / 2 + (over if hip else 0.28)
    Lr = La - half if hip else La
    yr = y + rise + 0.05
    at = (lambda u, h, d: np.array((cx + u, h, cz + d))) if axis == 'x' else (lambda u, h, d: np.array((cx + d, h, cz + u)))
    k = np.hypot(1, pitch)
    near, far = Skin(), Skin()
    rng = np.random.default_rng(s.seed + int(abs(cx * 13 + cz * 7)))

    def slope(place, vec, length, flat, side):
        """place(u, h, d): u along the eave, d from the ridge outwards (vec: the same for a direction); flat: half the ridge over it."""
        top = (lambda u: max(0.0, abs(u) - flat)) if hip else (lambda u: 0.0)
        nn = vec(0, 1, side * pitch)
        nn = nn / np.linalg.norm(nn)
        lo = int(np.floor(-length / PER)) - 1
        us, hs = [], []
        for i in range(lo, -lo + 2):
            for ph, h in ((-0.5, 0.0), (-0.24, 0.055), (0.0, 0.085), (0.24, 0.055)):
                us.append((i + 0.47 + ph) * PER)
                hs.append(h)
        us, hs = np.array(us), np.array(hs)
        ok = np.abs(us) <= length
        us, hs = us[ok], hs[ok]
        tone = None
        for j in range(len(us) - 1):
            d0, d1 = top(us[j]), top(us[j + 1])
            if min(d0, d1) >= half - 0.02:
                continue
            if tone is None or j % 4 == 0:
                tone = (0.0, float(np.clip(rng.normal(0.14, 0.12), 0, 0.5)), 1, float(np.clip(rng.normal(0.10, 0.08), 0, 0.3)))
            q = [place(u, yr - pitch * d, side * d) + nn * h for u, h, d in ((us[j], hs[j], d0), (us[j], hs[j], half), (us[j + 1], hs[j + 1], half), (us[j + 1], hs[j + 1], d1))]
            near.face(q, nn, [(us[j], -d0 * k), (us[j], -half * k), (us[j + 1], -half * k), (us[j + 1], -d1 * k)], 'RoofTiles', tone)
        for a, b in (((-length, -flat), (-flat, flat), (flat, length)) if hip else ((-length, length),)):
            if b - a < 0.05:
                continue
            q = [(a, top(a)), (a, half), (b, half), (b, top(b))]
            far.face([place(u, yr - pitch * d + 0.05, side * d) for u, d in q], nn, [(u, -d * k) for u, d in q], 'RoofTiles', (0, 0.15, 1, 0.1))
        # the boards under the eave
        a, b = half - over - 0.05, half
        q = [(-length, a), (-length, b), (length, b), (length, a)]
        near.face([place(u, yr - pitch * d - 0.05, side * d) for u, d in q], -nn, [(u, d) for u, d in q], 'Wood')
        near.face([place(-length, yr - pitch * half - 0.05, side * half), place(length, yr - pitch * half - 0.05, side * half), place(length, yr - pitch * half + 0.02, side * half), place(-length, yr - pitch * half + 0.02, side * half)],
                  vec(0, 0, side), [(-length, 0), (length, 0), (length, 0.07), (-length, 0.07)], 'RoofTiles')
        if rafters:
            m = int(2 * length / 0.62)
            for i in range(m):
                u = -length + 0.3 + (2 * length - 0.6) * i / max(1, m - 1)
                c = place(u, yr - pitch * (half - over / 2) - 0.13, side * (half - over / 2 - 0.05))
                o = vec(0, 0, side)
                near.box(c, (0.10, 0.12, over + 0.15), 'Wood', np.degrees(np.arctan2(o[0], o[2])))
    if hip:
        Lr = max(Lr, 0.0)
    way = lambda u, h, d: at(u, h, d) - at(0, 0, 0)
    for side in (-1, 1):
        slope(at, way, La, Lr, side)
    ends = []
    if hip:
        for side in (-1, 1):
            slope(lambda u, h, d, side=side: at(d + side * Lr, h, u), lambda u, h, d: way(d, h, u), half, 0.0, side)
        for a in (-1, 1):
            for b in (-1, 1):
                ends.append((at(a * Lr, yr, 0), at(a * La, yr - pitch * half, b * half)))
    if Lr > 0.05:
        ends.append((at(-Lr, yr, 0), at(Lr, yr, 0)))
    for p, q in ends:
        _ridge(near, p, q)
        _ridge(far, p, q)
    give(s, near, far, collide=False)                                    # (one walks on the body under them)
    return y + rise


def _ridge(sk, p, q, r=0.15):
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = q - p
    L = np.linalg.norm(d)
    d /= L
    side = np.cross(d, (0, 1, 0))
    side /= np.linalg.norm(side)
    up = np.cross(side, d)
    a = np.radians((-100, -50, 0, 50, 100))
    for i in range(4):
        o = [side * np.sin(t) + up * np.cos(t) for t in (a[i], a[i + 1])]
        sk.face([p + o[0] * r, q + o[0] * r, q + o[1] * r, p + o[1] * r], np.array([o[0], o[0], o[1], o[1]]), [(i * 0.065, 0), (i * 0.065, L), ((i + 1) * 0.065, L), ((i + 1) * 0.065, 0)], 'RoofTiles', (0, 0.12, 1, 0.12))


def merlons(s, a, b, y, mat='Ashlar', every=1.55, t=0.55):
    """The stepped teeth of a wall's head: cut stones, stood up at the end wherever the wall under them still stands."""
    a, b = np.array(a, float), np.array(b, float)
    L = np.hypot(*(b - a))
    n = max(1, int(round(L / every)))
    yaw = np.degrees(np.arctan2(-(b - a)[1], (b - a)[0]))
    for i in range(n):
        c = a + (b - a) * (i + 0.5) / n
        s.teeth.append((c[0], y, c[1], yaw, t, mat, s.seed * 997 + len(s.teeth)))


def brackets(s, x0, x1, z, y, out, axis='x', every=0.55, mat='Stucco'):
    """Small carved stones under a cornice, and the cornice."""
    n = max(1, int((x1 - x0) / every))
    sk, fr = Skin(), Skin()
    at = (lambda u, h, v: (u, h, z + out * v)) if axis == 'x' else (lambda u, h, v: (z + out * v, h, u))
    yaw = 0 if axis == 'x' else 90
    for i in range(n):
        sk.box(at(x0 + (x1 - x0) * (i + 0.5) / n, y - 0.14, 0.14), (0.15, 0.22, 0.28), mat, yaw)
    for k in (sk, fr):
        k.box(at((x0 + x1) / 2, y + 0.04, 0.17), (x1 - x0 + 0.3, 0.12, 0.40), mat, yaw)
    give(s, sk, fr)


# ---------------------------------------------------------------- water
def water(s, x0, x1, z0, z1, y, y1=None):
    """A face of water; y1: its height at z1 when it runs down a slope."""
    y1 = y if y1 is None else y1
    sk = Skin()
    n = np.array((0, z1 - z0, -(y1 - y)), float)
    n /= np.linalg.norm(n)
    sk.face([(x0, y, z0), (x1, y, z0), (x1, y1, z1), (x0, y1, z1)], n, [(x0 / 4, z0 / 4), (x1 / 4, z0 / 4), (x1 / 4, z1 / 4), (x0 / 4, z1 / 4)], 'Marble', (0, 0, 1, 0))
    s.pools.append(sk.out())


def disc(s, x, z, r, y, sides=20):
    sk = Skin()
    a = np.arange(sides) * 2 * np.pi / sides
    sk.face([(x + r * np.sin(t), y, z + r * np.cos(t)) for t in a], (0, 1, 0), [((x + r * np.sin(t)) / 4, (z + r * np.cos(t)) / 4) for t in a], 'Marble', (0, 0, 1, 0))
    s.pools.append(sk.out())


def pool(s, x0, x1, z0, z1, y=0.0, rim=0.42, high=0.42, edge='Marble', deep=0.55):
    """A pool with a rim one can sit on (or lie behind), lined with glazed tiles."""
    cx, cz, w, d = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
    s.box((cx, y + high / 2 - 0.35, cz), (w + 2 * rim, high + 0.7, d + 2 * rim), mat=edge, r=0.05)
    s.hole((cx, y + high - deep / 2 + 0.05, cz), (w, deep + 0.1, d), k=0.02)
    water(s, x0 - 0.05, x1 + 0.05, z0 - 0.05, z1 + 0.05, y + high - 0.15)
    sk = Skin()
    for q in (-1, 1):
        sk.box((cx + q * (w / 2 + rim + 0.01), y + high / 2 - 0.05, cz), (0.05, high - 0.14, d + 2 * rim - 0.1), 'Zellige')
        sk.box((cx, y + high / 2 - 0.05, cz + q * (d / 2 + rim + 0.01)), (w + 2 * rim - 0.1, high - 0.14, 0.05), 'Zellige')
    give(s, sk)


def channel(s, a, b, y=0.0, w=0.62, rim=0.28, high=0.16):
    """A runnel of water in a walk of stone."""
    a, b = np.array(a, float), np.array(b, float)
    L = np.abs(b - a).max()
    c = (a + b) / 2
    along = abs(b[1] - a[1]) > abs(b[0] - a[0])
    size = (w + 2 * rim, L) if along else (L, w + 2 * rim)
    s.box((c[0], y + high / 2 - 0.3, c[1]), (size[0], high + 0.6, size[1]), mat='Marble', r=0.04)
    s.hole((c[0], y + high, c[1]), (w, 0.5, L - 0.3) if along else (L - 0.3, 0.5, w), k=0.02)
    if along:
        water(s, c[0] - w / 2 - 0.03, c[0] + w / 2 + 0.03, c[1] - L / 2 + 0.12, c[1] + L / 2 - 0.12, y + high - 0.09)
    else:
        water(s, c[0] - L / 2 + 0.12, c[0] + L / 2 - 0.12, c[1] - w / 2 - 0.03, c[1] + w / 2 + 0.03, y + high - 0.09)


def basin(s, x, z, r, y, high=0.60, mat='Marble'):
    """A round basin of marble with a moulded rim, full of water."""
    prof = [(r + 0.40, y - 0.3), (r + 0.40, y + 0.10), (r + 0.30, y + 0.16), (r + 0.27, y + high - 0.14), (r + 0.38, y + high - 0.08), (r + 0.38, y + high), (r + 0.03, y + high), (r, y + high - 0.06), (r, y + 0.05)]
    near, far = Skin(), Skin()
    near.lathe(x, z, prof, 22, mat)
    far.lathe(x, z, [prof[i] for i in (0, 3, 5, 6, 8)], 11, mat)
    give(s, near, far)
    disc(s, x, z, r + 0.02, y + high - 0.16, 22)


def fountain(s, x, z, y=0.0, r=1.7, bowl=True):
    """A round basin with a marble bowl on a stem in the middle, water in both."""
    basin(s, x, z, r, y)
    if bowl:
        sk, fr = Skin(), Skin()
        prof = [(0.34, y + 0.1), (0.30, y + 0.35), (0.14, y + 0.55), (0.11, y + 0.95), (0.17, y + 1.08), (0.62, y + 1.24), (0.86, y + 1.40), (0.88, y + 1.46), (0.80, y + 1.46), (0.60, y + 1.36)]
        sk.lathe(x, z, prof, 14, 'Marble')
        fr.lathe(x, z, prof[2::2], 7, 'Marble')
        sk.lathe(x, z, [(0.09, y + 1.30), (0.07, y + 1.60), (0.16, y + 1.72), (0.05, y + 1.80), (0.0, y + 1.86)], 8, 'Stucco')
        give(s, sk, fr)
        disc(s, x, z, 0.80, y + 1.42, 14)


def hedge(s, x0, x1, z0, z1, h=0.95, y=0.0):
    s.box(((x0 + x1) / 2, y + h / 2 - 0.15, (z0 + z1) / 2), (x1 - x0, h + 0.3, z1 - z0), mat='Hedge', r=0.12)
    s.mark('hedge', (x0, y + h, z0))
    s.mark('hedge', (x1, y + h, z1))


def dado(s, x0, x1, z, out, axis='x', h=1.1, y=0.0, mat='Zellige', gaps=()):
    """A band of glazed tiles along the foot of a wall inside a hall."""
    at = (lambda u, hh, v: (u, hh, z + out * v)) if axis == 'x' else (lambda u, hh, v: (z + out * v, hh, u))
    yaw = 0 if axis == 'x' else 90
    sk = Skin()
    a = x0
    for g, w in sorted(gaps) + [(x1 + 0.01, 0.0)]:
        b = min(g - w / 2, x1)
        if b - a > 0.2:
            sk.box(at((a + b) / 2, y + h / 2, 0.02), (b - a, h, 0.05), mat, yaw)
            sk.box(at((a + b) / 2, y + h + 0.04, 0.03), (b - a, 0.09, 0.07), 'Stucco', yaw)
        a = g + w / 2
    give(s, sk)


def lattice(s, x, z, axis, y, w=1.1, h=1.3, n=4):
    """A window closed with a pierced stone (celosia)."""
    s.hole((x, y + h / 2, z), (w, h, 1.6), 0 if axis == 'x' else 90, k=0.02)
    yaw = 0 if axis == 'x' else 90
    sk = Skin()
    at = _frame(s, x, z, axis)
    for i in range(1, n):
        sk.box(at(-w / 2 + w * i / n, y + h / 2, 0), (0.05, h, 0.08), 'Stucco', yaw)
    for i in range(1, n + 1):
        sk.box(at(0, y + h * i / (n + 1), 0), (w, 0.05, 0.08), 'Stucco', yaw)
    for q in (-1, 1):
        sk.box(at(q * (w / 2 + 0.07), y + h / 2, 0), (0.14, h + 0.28, 0.62), 'Stucco', yaw)
        sk.box(at(0, y + h / 2 + q * (h / 2 + 0.07), 0), (w, 0.14, 0.62), 'Stucco', yaw)
    give(s, sk, False)


def wreck(s, x, z, h=2.6, mat='MarblePink', yaw=0.0):
    """A column that has fallen: its shaft lying, its capital beside it."""
    s.beam((x, 0.19, z), (0.30, 0.30, h), yaw, mat, collide=True, roll=20, tilt=2)
    s.beam((x + 0.5, 0.16, z + h * 0.5), (0.44, 0.34, 0.44), yaw + 25, 'Stucco', collide=True, tilt=14)


# ---------------------------------------------------------------- buildings
def salon(s, w=30.0, d=15.0):
    """The Salon Rico: a porch of five arches to the garden, three naves on columns of pink and blue marble, side rooms under roofs one walks over from the terrace behind."""
    X, Z = w / 2, d / 2
    H, side = 6.5, 4.55
    cx = 7.6
    zi = -Z + 3.7
    s.box((0, -0.05, 0), (w + 0.8, 0.5, d + 0.8), mat='Marble', r=0.04)           # its floor, a step over the garden
    f = 0.20
    # side rooms
    for q in (-1, 1):
        a, b = sorted((q * cx, q * X))
        s.wall((q * X, -Z), (q * X, Z), side + 0.55, t=0.7, top=0.7, mat='Ashlar', wave=0.0, r=0.04)
        s.wall((a, -Z), (b, -Z), side + 0.55, t=0.7, top=0.7, mat='Ashlar', wave=0.0, r=0.04, end=0.2)
        s.wall((a, Z), (b, Z), side + 0.04, t=0.7, top=0.7, mat='Ashlar', wave=0.0, r=0.04, end=0.2)
        T.slab(s, a, b, -Z, Z, side, 0.32, 'MudRoof')
        s.wall((a, 0.6), (b, 0.6), side - 0.1, t=0.4, top=0.4, mat='Plaster', wave=0.0, r=0.03)
        horseshoe(s, (a + b) / 2, 0.6, 'x', 1.35, 1.65, f, 0.4, 0.24, 11, alfiz=False)
        horseshoe(s, (a + b) / 2, -Z, 'x', 1.6, 1.75, f, 0.7, 0.30, 13)
        for z in (-Z / 2, Z / 2 + 0.3):
            lattice(s, q * X, z, 'z', 1.5)
        s.hole((q * X, side + 0.4, Z - 1.4), (1.6, 0.9, 1.6), 90, k=0.03)
        furnish(s, a + 0.6, b - 0.6, 1.2, Z - 0.7, y=f + 0.03)
        merlons(s, (a, -Z), (b, -Z), side + 0.6)
    # the hall
    for q in (-1, 1):
        s.wall((q * cx, -Z), (q * cx, Z), H, t=0.6, top=0.6, mat='Plaster', wave=0.0, r=0.03)
        horseshoe(s, q * cx, zi + 2.6, 'z', 1.5, 1.7, f, 0.6, 0.28, 13)
        horseshoe(s, q * cx, Z - 2.3, 'z', 1.5, 1.7, f, 0.6, 0.28, 13)
        horseshoe(s, q * cx, -Z + 1.9, 'z', 1.5, 1.7, f, 0.6, 0.28, 13)
        dado(s, zi + 0.3, Z - 0.3, q * (cx - 0.3), -q, 'z', y=f, gaps=((zi + 2.6, 1.9), (Z - 2.3, 1.9)))
    s.wall((-cx, Z), (cx, Z), H, t=0.8, top=0.8, mat='Ashlar', wave=0.0, r=0.04)
    arcade(s, (-cx, -Z), (cx, -Z), 5, 2.75, H - f, t=0.7, y=f, mat='Stucco', cw=0.55, band=0.40, r=0.19, rings=17)
    arcade(s, (-cx, zi), (cx, zi), 5, 2.75, H - f, t=0.55, y=f, mat='Plaster', cw=0.55, band=0.36, r=0.17, rings=15)
    for q in (-1, 1):
        arcade(s, (q * 2.9, zi + 0.3), (q * 2.9, Z - 0.3), 3, 2.75, H - f, t=0.55, y=f, mat='Plaster', cw=0.55, band=0.36, r=0.17, rings=15)
    # a blind arch over the seat of the caliph, the dais, the carpet
    dado(s, -cx + 0.3, cx - 0.3, Z - 0.4, -1, y=f, gaps=((0, 3.6),))
    s.hole((0, f + 1.7, Z - 0.35), (2.2, 3.4, 0.55), arch=1.0, k=0.02)
    near = Skin()
    yc = f + 2.3 + np.sqrt((HORSE * 2.3) ** 2 - 1.15 ** 2)
    _voussoirs(near, lambda u, y, v: np.array((u, y, Z - 0.42 + v)), 2.3, yc, 0.05, 0.38, 9.0, 17, soffit=False)
    give(s, near, False)
    s.box((0, f + 0.12, Z - 1.6), (4.0, 0.34, 2.2), mat='Marble', r=0.03)
    s.beam((0, f + 0.55, Z - 1.1), (1.7, 0.42, 0.8), 0, 'Carpet', uv='flat')
    s.beam((0, f + 1.05, Z - 0.78), (1.7, 0.75, 0.18), 0, 'Carpet', uv='full')
    s.beam((0, f + 0.035, 0.6), (1.9, 0.03, 7.6), 0, 'Carpet', uv='flat')
    T.slab(s, -cx, cx, -Z, Z, H, 0.30, 'Wood')
    for i in range(9):
        s.beam((0, H - 0.42, -Z + 0.9 + i * (d - 1.8) / 8), (2 * cx - 0.6, 0.24, 0.2), 0, 'Wood')
    tiles(s, -cx - 0.1, cx + 0.1, -Z - 0.1, Z + 0.1, H, 0.40, 'z', over=0.5, wall='Plaster')
    brackets(s, -cx, cx, -Z - 0.35, H - 0.35, -1)
    for q in (-1, 1):
        s.prop('pot_d', (q * 6.4, f, -Z + 1.0), 0, 1.0)
        s.prop('brass', (q * 2.0, f + 0.3, Z - 1.4), 40, 1.0)
    s.mark('roof', (X - 3, side, 0))


def portico(s, L=41.0, n=12, dep=5.6, broken=(0, 1)):
    """The great portico: a front of arches to the parade ground, its roof a walk behind stepped teeth; one end shot down."""
    X = L / 2
    top, walk = 5.95, 5.45
    s.box((0, -0.08, dep / 2 - 0.4), (L + 0.8, 0.44, dep + 1.4), mat='Marble', r=0.04)
    f = 0.14
    arcade(s, (-X, 0), (X, 0), n, 2.65, top - f, t=0.7, y=f, mat='Ashlar', cw=0.62, band=0.40, r=0.20, rings=15, skip=broken)
    s.wall((-X, dep), (X, dep), top, t=0.75, top=0.7, mat='Ashlar', wave=0.0, r=0.04)
    for q in (-1, 1):
        s.wall((q * X, 0), (q * X, dep), top, t=0.7, top=0.7, mat='Ashlar', wave=0.0, r=0.04)
        horseshoe(s, q * X, dep / 2, 'z', 1.7, 1.9, f, 0.7, 0.3, 13)
    T.slab(s, -X, X, 0, dep, walk, 0.34, 'MudRoof')
    for x in (-12.0, 0.0, 12.0):
        horseshoe(s, x, dep, 'x', 2.1, 2.1, f, 0.75, 0.34, 15)
    for x in (-6.0, 6.0, 16.6):
        lattice(s, x, dep, 'x', 1.7, 1.3, 1.5, 5)
    merlons(s, (-X, 0), (X, 0), top + 0.05)
    brackets(s, -X + 7.0, X, -0.35, top - 0.12, -1)
    # up to the walk: a stair at the whole end, behind; the heap at the broken end
    s.stairs((X - 11.4, dep + 1.25), (X - 2.6, dep + 1.25), 0, walk, w=1.5, mat='Ashlar', rise=0.25)
    s.box((X - 1.7, walk / 2 - 0.3, dep + 1.0), (1.9, walk + 0.6, 2.0), mat='Ashlar', r=0.04)
    s.hole((X - 1.6, walk + 0.57, dep), (1.6, 1.1, 1.8), k=0.03)
    s.fallen(-X - 1.5, -X + 5.6, -1.6, 4.2, 0.4, 8, 1.3)
    s.blast((-X + 5.4, 4.2, 0.4), 1.7, soot=0.6)
    s.heap((-X + 1.8, 0.9), 4.4, 3.4, 2.5)
    s.heap((-X + 4.2, -2.4), 3.0, 2.2, 0.9)
    wreck(s, -X + 7.6, -2.6, 2.4, 'MarbleBlue', 40)
    wreck(s, -X + 1.0, -4.6, 2.4, 'MarblePink', 110)
    s.mark('roof', (0, walk, dep / 2))


def basilica(s, w=36.0, d=19.0):
    """The house of the army: a porch with nine arches, behind it three wide naves under three tiled roofs."""
    X, Z = w / 2, d / 2
    H, walk = 6.0, 5.05
    zi = -Z + 4.4
    f = 0.16
    s.box((0, -0.07, 0), (w + 0.8, 0.46, d + 0.8), mat='Paving', r=0.04)
    arcade(s, (-X, -Z), (X, -Z), 11, 2.55, 5.5 - f, t=0.6, y=f, mat='Ashlar', cw=0.55, band=0.36, r=0.18, rings=15)
    T.slab(s, -X, X, -Z, zi, walk, 0.32, 'MudRoof')
    merlons(s, (-X, -Z), (X, -Z), 5.55)
    s.wall((-X, zi), (X, zi), H, t=0.7, top=0.7, mat='Plaster', wave=0.0, r=0.04)
    s.wall((-X, Z), (X, Z), H, t=0.8, top=0.8, mat='Ashlar', wave=0.0, r=0.04)
    for q in (-1, 1):
        s.wall((q * X, -Z), (q * X, Z), H, t=0.8, top=0.8, mat='Ashlar', wave=0.0, r=0.04)
        horseshoe(s, q * X, -Z + 2.2, 'z', 1.6, 1.8, f, 0.8, 0.3, 13)
        for z in (-1.5, 3.0, 7.0):
            lattice(s, q * X, z, 'z', 1.8, 1.2, 1.5)
        arcade(s, (q * X / 3, zi + 0.35), (q * X / 3, Z - 0.4), 4, 2.6, H - f, t=0.6, y=f, mat='Plaster', cw=0.55, band=0.36, r=0.19, rings=15)
        dado(s, zi + 0.4, Z - 0.4, q * (X - 0.4), -q, 'z', y=f, mat='Almagra', h=1.25)
    for x in (-X * 2 / 3, 0.0, X * 2 / 3):
        horseshoe(s, x, zi, 'x', 2.2, 2.2, f, 0.7, 0.36, 15)
        lattice(s, x, Z, 'x', 2.6, 1.6, 1.7, 5)
        if abs(x) > 1:
            horseshoe(s, x * 1.02 - np.sign(x) * 4.0, Z, 'x', 1.6, 1.8, f, 0.8, 0.3, 13)
        tiles(s, x - X / 3, x + X / 3, zi - 0.1, Z + 0.1, H, 0.34, 'z', over=0.12, wall='Plaster', rafters=False)
        T.slab(s, x - X / 3, x + X / 3, zi, Z, H, 0.28, 'Wood')
    s.stairs((X + 1.25, zi + 7.8), (X + 1.25, zi + 0.4), 0, walk, w=1.5, mat='Ashlar', rise=0.25)
    s.box((X + 1.0, walk / 2 - 0.3, zi - 0.5), (2.0, walk + 0.6, 2.0), mat='Ashlar', r=0.04)
    s.hole((X, walk + 0.6, zi - 0.9), (1.4, 1.15, 1.8), 90, k=0.03)
    for i in range(5):
        x = -X + 3.2 + i * 3.1
        s.beam((x, f + 0.45, Z - 2.2), (2.0, 0.09, 0.8), 0, 'Wood', collide=True)
        for e in (-1, 1):
            s.beam((x + e * 0.85, f + 0.22, Z - 2.2), (0.09, 0.44, 0.7), 0, 'Wood')
    for x, z in ((-3, 6), (-2.2, 6.6), (3.4, 7.2), (9.5, 1.2), (10.4, 0.7), (-10.0, 0.8)):
        s.prop(s.rng.choice(['crate', 'crate_b', 'military', 'wood_barrel']), (x, f, z), s.rng.uniform(0, 360))
    s.blast((X * 0.30, 4.7, -Z), 1.1, soot=0.6)
    s.mark('roof', (0, walk, -Z + 2))


def palace(s, w=46.0, d=40.0):
    """
    The house of the caliph: a gate hall, a court with a long pool between hedges, porches of eight arches at both its
    ends, the throne hall under a tall tiled roof, wings of rooms, and a tower from which one sees the whole city.
    """
    X, Z = w / 2, d / 2
    P = 4.9
    f = 0.14
    cx, z0, z1 = 12.0, -Z + 8.5, Z - 12.0                       # the court
    T.ring(s, -X, X, -Z, Z, P + 0.95, 0.85, 'Ashlar', top=0.8, wave=0.0)
    for a in (((-X, X, -Z, z0)), ((-X, X, z1, Z)), ((-X, -cx, z0, z1)), ((cx, X, z0, z1))):
        T.slab(s, *a, P, 0.34, 'MudRoof')
    s.box((0, -0.08, 0), (w - 0.4, 0.44, d - 0.4), mat='Marble', r=0.03)
    # the fronts of the court
    arcade(s, (-cx, z0), (cx, z0), 8, 2.35, P + 0.6 - f, t=0.5, y=f, mat='Stucco', band=0.34, r=0.16, rings=15)
    arcade(s, (-cx, z1), (cx, z1), 8, 2.35, P + 0.6 - f, t=0.5, y=f, mat='Stucco', band=0.34, r=0.16, rings=15)
    for q in (-1, 1):
        s.wall((q * cx, z0), (q * cx, z1), P + 0.6, t=0.55, top=0.5, mat='Plaster', wave=0.0, r=0.03)
        for z in (z0 + 3.4, z1 - 3.4):
            horseshoe(s, q * cx, z, 'z', 1.5, 1.7, f, 0.55, 0.28, 13)
        lattice(s, q * cx, (z0 + z1) / 2 + 1.0, 'z', 1.3, 1.5, 1.5, 5)
        # rooms of the wings
        for i, z in enumerate((z0, (z0 + z1) / 2 - 0.6, z1)):
            s.wall((q * cx, z), (q * X, z), P - 0.1, t=0.45, top=0.45, mat='Plaster', wave=0.0, r=0.03)
            door(s, q * (cx + 7.2), z, 'x', y=f, w=1.35, frame=False, arch=0.8)
        furnish(s, *sorted((q * (cx + 0.8), q * (X - 0.8))), z0 + 0.6, z0 + 6.6, y=f + 0.02)
        furnish(s, *sorted((q * (cx + 0.8), q * (X - 0.8))), z1 - 6.4, z1 - 0.6, y=f + 0.02, rich=False)
        for z in (z0 + 4.4, z1 - 4.6):
            lattice(s, q * X, z, 'z', 1.6, 1.1, 1.4)
        # stairs in the court, along its sides, to the roofs
        if q < 0:
            s.stairs((-cx + 0.95, z0 + 5.8), (-cx + 0.95, z1 - 5.8), f, P, w=1.35, mat='Ashlar', rise=0.24)
    s.hole((-cx, P + 0.57, z1 - 5.1), (1.5, 1.1, 1.6), 90, k=0.03)
    s.box((-cx + 0.8, P / 2, z1 - 5.1), (1.65, P, 1.6), mat='Ashlar', r=0.04)
    # the gate hall
    for q in (-1, 1):
        s.wall((q * 3.6, -Z), (q * 3.6, z0 - 2.6), P - 0.1, t=0.5, top=0.5, mat='Plaster', wave=0.0, r=0.03)
        horseshoe(s, q * 3.6, -Z + 3.0, 'z', 1.4, 1.65, f, 0.5, 0.26, 11, alfiz=False)
        s.wall((q * 3.6, z0 - 2.6), (q * X, z0 - 2.6), P - 0.1, t=0.45, top=0.45, mat='Plaster', wave=0.0, r=0.03)
        horseshoe(s, q * 8.4, z0 - 2.6, 'x', 1.4, 1.65, f, 0.45, 0.26, 11, alfiz=False)
        furnish(s, *sorted((q * 4.2, q * 11.2)), -Z + 1.2, z0 - 3.2, y=f + 0.02)
        s.wall((q * 13.0, -Z), (q * 13.0, z0 - 2.6), P - 0.1, t=0.45, top=0.45, mat='Plaster', wave=0.0, r=0.03)
        door(s, q * 13.0, -Z + 3.4, 'z', y=f, w=1.3, frame=False, arch=0.8)
        for x in (8.0, 17.6):
            lattice(s, q * x, -Z, 'x', 1.7, 1.1, 1.4)
    s.box((0, 3.4, -Z + 0.1), (8.2, 7.6, 2.0), mat='Ashlar', r=0.05)
    s.hole((0, 1.5, -Z + 0.9), (6.4, 3.3, 1.0), k=0.03)
    horseshoe(s, 0, -Z - 0.1, 'x', 2.5, 2.4, f, 1.6, 0.44, 17)
    merlons(s, (-4.1, -Z - 0.6), (4.1, -Z - 0.6), 7.2)
    s.hole((0, P + 1.4, -Z + 0.3), (1.4, 2.4, 3.4), arch=0.8, k=0.03)
    for q in (-1, 1):
        s.beam((q * 1.35, f + 1.25, -Z + 1.35), (1.25, 2.5, 0.10), 90 + q * 8, 'Door', uv='full')
        merlons(s, (q * 4.8, -Z), (q * X, -Z), P + 0.98)
        merlons(s, (q * X, -Z + 0.6), (q * X, 9.5), P + 0.98)
    # the throne hall
    zh = z1 + 3.4
    hh = 8.2
    s.wall((-X, zh), (X, zh), P - 0.1, t=0.6, top=0.6, mat='Plaster', wave=0.0, r=0.03)
    hx = 8.5
    T.ring(s, -hx, hx, zh, Z, hh, 0.7, 'Ashlar', top=0.65, wave=0.0)
    s.hole((0, P + 1.0, (zh + Z) / 2), (2 * hx - 0.8, 4.4, Z - zh - 0.8), k=0.03)
    for x in (-4.6, 4.6):
        horseshoe(s, x, zh, 'x', 1.5, 1.75, f, 0.7, 0.28, 13)
    horseshoe(s, 0, zh, 'x', 2.6, 2.3, f, 0.7, 0.44, 17)
    for q in (-1, 1):
        horseshoe(s, q * hx, zh + 2.4, 'z', 1.4, 1.7, f, 0.7, 0.26, 11)
        lattice(s, q * 4.6, Z, 'x', 1.8, 1.3, 1.6, 5)
        for x in (-5.4, 0, 5.4):
            lattice(s, x, zh if q < 0 else Z, 'x', 6.0, 1.2, 1.1, 4)
        dado(s, zh + 0.4, Z - 0.5, q * (hx - 0.35), -q, 'z', y=f, gaps=((zh + 2.4, 1.8),))
    dado(s, -hx + 0.35, hx - 0.35, Z - 0.42, -1, y=f)
    s.box((0, f + 0.14, Z - 1.9), (5.0, 0.38, 2.6), mat='Marble', r=0.03)
    s.beam((0, f + 0.62, Z - 1.3), (2.0, 0.5, 0.9), 0, 'Carpet', uv='flat')
    s.beam((0, f + 1.2, Z - 0.9), (2.0, 0.85, 0.2), 0, 'Carpet', uv='full')
    s.beam((0, f + 0.03, zh + 2.6), (1.9, 0.03, 4.4), 0, 'Carpet', uv='flat')
    T.slab(s, -hx, hx, zh, Z, hh, 0.3, 'Wood')
    tiles(s, -hx - 0.3, hx + 0.3, zh - 0.3, Z + 0.3, hh, 0.52, 'x', hip=True, over=0.55, wall='Plaster')
    for q in (-1, 1):
        if q < 0:
            s.wall((-15.4, zh), (-15.4, Z), P - 0.1, t=0.45, top=0.45, mat='Plaster', wave=0.0, r=0.03)
            door(s, -15.4, zh + 3.0, 'z', y=f, w=1.35, frame=False, arch=0.8)
        s.hole((q * (hx + 1.2), 1.2 + f, zh), (1.3, 2.4, 1.4), arch=0.8, k=0.03)
    furnish(s, -14.6, -hx - 0.8, zh + 0.8, Z - 0.8, y=f + 0.02)
    # the tower
    tx, tz, a = X - 4.6, Z - 4.6, 4.5
    F2, F3 = 8.75, 12.2
    s.box((tx, F3 / 2, tz), (2 * a, F3 + 0.6, 2 * a), mat='Ashlar', r=0.06)
    for y, h in ((f, P - 0.36 - f), (P, F2 - P - 0.34), (F2, F3 - F2 - 0.10)):
        s.hole((tx, y + h / 2, tz), (2 * a - 1.5, h, 2 * a - 1.5), k=0.02)
    for q in (-1, 1):
        merlons(s, (tx - a, tz + q * (a - 0.25)), (tx + a, tz + q * (a - 0.25)), F3 + 0.35)
        merlons(s, (tx + q * (a - 0.25), tz - a + 0.8), (tx + q * (a - 0.25), tz + a - 0.8), F3 + 0.35)
        for u in (-1.6, 1.6):
            horseshoe(s, tx + u, tz + q * a, 'x', 1.1, 0.9, F2 + 0.95, 0.75, 0.20, 11, alfiz=False, deep=1.7)
            horseshoe(s, tx + q * a, tz + u, 'z', 1.1, 0.9, F2 + 0.95, 0.75, 0.20, 11, alfiz=False, deep=1.7)
    brackets(s, tx - a, tx + a, tz - a, F3 - 0.05, -1)
    brackets(s, tz - a, tz + a, tx - a, F3 - 0.05, -1, 'z')
    s.hole((tx - 1.2, 1.2 + f, tz - a), (1.3, 2.4, 1.8), arch=0.8, k=0.03)
    s.hole((tx - a, P + 1.1, tz - 2.4), (1.3, 2.2, 1.8), 90, arch=0.8, k=0.03)            # from the roofs into its second room
    for i, (y0, y1) in enumerate(((f, P), (P, F2), (F2, F3 + 0.3))):                        # three flights inside
        x = tx + a - 1.45 if i % 2 == 0 else tx - a + 1.45
        z_a, z_b = (tz - a + 1.2, tz + a - 1.6) if i % 2 == 0 else (tz + a - 1.2, tz - a + 1.6)
        s.hole((x, y1 - 0.2, (z_a + z_b) / 2 + 0.40 * np.sign(z_b - z_a)), (1.35, 1.3, abs(z_b - z_a) - 0.9), k=0.02)
        s.stairs((x, z_a), (x, z_b), y0, y1, w=1.25, mat='Paving', solid=False, rise=0.28)
    s.mark('tower', (tx, F3 + 0.3, tz))
    # the court
    pool(s, -2.1, 2.1, z0 + 4.2, z1 - 4.2, f, high=0.36)
    fountain(s, 0, z0 + 2.2, f, 0.95, bowl=False)
    for q in (-1, 1):
        for a_, b_ in ((z0 + 2.6, z0 + 8.4), (z1 - 8.0, z1 - 2.6)):
            if q < 0:
                hedge(s, -5.4, -4.4, a_, b_, 0.85, f)
            else:
                hedge(s, 4.4, 5.4, a_, b_, 0.85, f)
                hedge(s, 8.6, 9.6, a_, b_, 0.85, f)
    s.blast((-X, 3.4, 4.0), 1.5, soot=0.6)
    s.heap((-X - 0.8, 4.0), 2.2, 1.9, 0.6)
    s.mark('court', (7, f, 0))
    s.mark('roof', (0, P, -Z + 4))


def pavilion(s, x, z, a=4.5, y=0.0, n=3, spring=2.45, roof=0.5):
    """An open house of arches on columns under a tiled roof, a fountain in it."""
    w = 2 * a / n - 0.5
    top = spring + CROWN * w + 0.36 + 0.42
    for q in (-1, 1):
        arcade(s, (x - a, z + q * a), (x + a, z + q * a), n, spring, top, t=0.45, y=y, mat='Stucco', band=0.32, r=0.15, rings=13, ends=False)
        arcade(s, (x + q * a, z - a), (x + q * a, z + a), n, spring, top, t=0.45, y=y, mat='Stucco', band=0.32, r=0.15, rings=13, ends=False)
    T.slab(s, x - a, x + a, z - a, z + a, y + top, 0.26, 'Wood')
    tiles(s, x - a - 0.2, x + a + 0.2, z - a - 0.2, z + a + 0.2, y + top, roof, 'x', hip=True, over=0.5, wall='Plaster')
    return y + top


def garden_low(s, w=50.0, d=45.0):
    """The lower garden: walks of stone with water running down their middle, a pavilion where they meet, beds behind clipped hedges."""
    X, Z = w / 2, d / 2
    y = 0.16
    s.box((0, y / 2 - 0.3, 0), (13.0, y + 0.6, 13.0), mat='Marble', r=0.04)
    for a in ('x', 'z'):
        L = X if a == 'x' else Z
        for q in (-1, 1):
            c, l = q * (6.0 + (L - 6.0) / 2), L - 6.0
            s.box((c, y / 2 - 0.3, 0) if a == 'x' else (0, y / 2 - 0.3, c), (l, y + 0.6, 4.6) if a == 'x' else (4.6, y + 0.6, l), mat='Paving', r=0.04)
            p, e = q * 5.6, q * (L - 1.4)
            channel(s, (p, 0) if a == 'x' else (0, p), (e, 0) if a == 'x' else (0, e), y, high=0.12)
    pavilion(s, 0, 0, 4.4, y)
    fountain(s, 0, 0, y, 1.5)
    # beds
    for qx in (-1, 1):
        for qz in (-1, 1):
            x0, x1 = 4.2, X - 1.8
            z0, z1 = 4.2, Z - 1.8
            for a, b, c, e in ((x0 + 3.6, x1, z0, z0 + 0.9), (x0, x0 + 0.9, z0 + 3.6, z1), (x0, x1 - 3.0, z1 - 0.9, z1), (x1 - 0.9, x1, z0, z1 - 3.0)):
                hedge(s, *sorted((qx * a, qx * b)), *sorted((qz * c, qz * e)), 1.0)
            mx, mz = qx * (x0 + x1) / 2, qz * (z0 + z1) / 2
            if (qx, qz) in ((-1, 1), (1, -1)):
                pool(s, mx - 2.6, mx + 2.6, mz - 2.6, mz + 2.6, 0.0, high=0.55)
            else:
                hedge(s, mx - 3.2, mx + 3.2, mz - 0.45, mz + 0.45, 1.15)
                hedge(s, mx - 0.45, mx + 0.45, mz - 3.2, mz + 3.2, 1.15)
    # arbours over the two side walks
    for q in (-1, 1):
        for i in range(6):
            x = q * (9.0 + i * 2.6)
            for e in (-1, 1):
                s.beam((x, y + 1.3, e * 2.05), (0.14, 2.6, 0.14), 0, 'Wood', collide=True)
            s.beam((x, y + 2.66, 0), (0.12, 0.14, 5.0), 0, 'Wood')
        for e in (-1, 1):
            s.beam((q * 15.5, y + 2.56, e * 2.05), (13.8, 0.13, 0.13), 0, 'Wood')
        s.mark('arbour', (q * 9.0, y + 2.7, -2.2))
        s.mark('arbour', (q * 22.0, y + 2.7, 2.2))
    # low walls with seats
    for (a, b) in (((-X, -Z), (-3.2, -Z)), ((3.2, -Z), (X, -Z)), ((-X, -Z), (-X, -3.2)), ((-X, 3.2), (-X, Z)), ((X, -Z), (X, -3.2)), ((X, 3.2), (X, Z)), ((-X, Z), (-7.4, Z)), ((7.4, Z), (X, Z))):
        s.wall(a, b, 1.15, t=0.55, top=0.5, mat='Ashlar', wave=0.0, r=0.05)
    for x, z in ((-3.2, -Z), (3.2, -Z), (-X, -3.2), (-X, 3.2), (X, -3.2), (X, 3.2)):
        s.box((x, 0.8, z), (0.8, 2.2, 0.8), mat='Ashlar', r=0.05)
    s.mark('court', (0, y, 0))


def garden_high(s, w=50.0, d=33.0):
    """The upper garden before the great hall: a pavilion on a floor of white marble between four pools."""
    X, Z = w / 2, d / 2
    y = 0.36
    s.box((0, y / 2 - 0.3, 0), (27.0, y + 0.6, 21.0), mat='Marble', r=0.05)
    for q in (-1, 1):
        s.box((q * (13.5 + (X - 13.5) / 2), 0.0, 0), (X - 13.5 + 0.3, 0.32, 4.4), mat='Paving', r=0.04)
        s.box((0, 0.0, q * (10.5 + (Z - 10.5) / 2)), (4.8, 0.32, Z - 10.5 + 0.3), mat='Paving', r=0.04)
        s.box((q * 13.9, 0.07, 0), (0.9, 0.34, 4.4), mat='Paving', r=0.03)
        s.box((0, 0.07, q * 10.9), (4.8, 0.34, 0.9), mat='Paving', r=0.03)
        channel(s, (q * 14.6, 0), (q * (X - 0.8), 0), 0.14, high=0.12)
        pool(s, *sorted((q * 6.9, q * 11.9)), -4.2, 4.2, y, high=0.34)
        pool(s, -4.2, 4.2, *sorted((q * 6.3, q * 9.3)), y, high=0.34)
    pavilion(s, 0, 0, 4.4, y, spring=2.6)
    fountain(s, 0, 0, y, 1.3)
    for qx in (-1, 1):
        for qz in (-1, 1):
            hedge(s, *sorted((qx * 3.2, qx * 13.4)), *sorted((qz * 11.4, qz * 12.3)), 0.95)
            hedge(s, *sorted((qx * 14.6, qx * 15.5)), *sorted((qz * 3.0, qz * 10.6)), 0.95)
            hedge(s, *sorted((qx * 17.6, qx * (X - 1.4))), *sorted((qz * 3.0, qz * 3.9)), 0.95)
            hedge(s, *sorted((qx * (X - 2.3), qx * (X - 1.4))), *sorted((qz * 3.0, qz * (Z - 1.4))), 0.95)
            hedge(s, *sorted((qx * 15.0, qx * (X - 4.8))), *sorted((qz * (Z - 2.3), qz * (Z - 1.4))), 0.95)
            basin(s, qx * 19.4, qz * 9.2, 1.0, 0.0)
    s.mark('court', (12.6, y, 6))


def souk(s, w=44.0, d=9.0):
    """An open market: rows of stalls under cloths."""
    n = int(w / 5.2)
    for i in range(n):
        for q in (-1, 1):
            if s.rng.random() < 0.16:
                continue
            x, z = -w / 2 + 2.6 + i * 5.2 + s.rng.uniform(-0.5, 0.5), q * 2.7
            yaw = s.rng.normal(0, 4)
            for u in (-1.6, 1.6):
                for v in (-1.1, 1.1):
                    s.beam((x + u, 1.25 + (0.18 if v * q < 0 else 0), z + v), (0.09, 2.5 + (0.36 if v * q < 0 else 0), 0.09), yaw, 'Wood', collide=True)
            s.beam((x, 2.62, z), (3.9, 0.04, 2.9), yaw, 'Awning', tilt=q * 9, uv='flat')
            s.beam((x, 0.82, z - q * 0.4), (3.0, 0.08, 1.0), yaw, 'Wood', collide=True)
            for u in (-1.3, 1.3):
                s.beam((x + u, 0.4, z - q * 0.4), (0.09, 0.8, 0.8), yaw, 'Wood')
            kinds = [['fruit', 'fruit_b', 'melons'], ['pot_a', 'pot_b', 'pot_c', 'jug'], ['basket', 'fruit', 'sack_b'], ['brass', 'jug', 'pot_a']][int(s.rng.integers(4))]
            for j in range(3):
                s.prop(s.rng.choice(kinds), (x - 1.0 + j, 0.87, z - q * 0.4), s.rng.uniform(0, 360), 0.8)
            for j in range(2):
                s.prop(s.rng.choice(['sack', 'crate', 'basket', 'wood_barrel', 'pot_d']), (x + s.rng.uniform(-1.4, 1.4), 0, z + q * 0.8), s.rng.uniform(0, 360))


def casa_portal(s, x, z):
    """The door of an Andalusian house: a small horseshoe in the lime of its front."""
    horseshoe(s, x, z, 'x', 1.5, 1.62, 0.0, 0.5, 0.26, 11)


def casa(s, w, d, roof=True, **kw):
    """A house of the town round its court; its upper room, if it has one, under a tiled roof."""
    up = kw.get('upper', False)
    stair = kw.get('stair', 1)
    kw.setdefault('lime', 'Plaster')
    kw.setdefault('mat', ('Plaster', 'Plaster', 'PlasterOchre', 'Plaster', 'PlasterRose')[s.seed % 5])
    kw.setdefault('front', 'plain')
    top2 = T.house(s, w, d, portal=casa_portal, attic=False, **kw)
    X, Z = w / 2, d / 2
    dep = kw.get('dep', 4.3)
    if up and top2:
        x0, x1 = (-X, X - 3.6) if stair > 0 else (-X + 3.6, X)
        tiles(s, x0 - 0.2, x1 + 0.2, Z - dep - 0.2, Z + 0.2, top2 + 0.36, 0.42, 'x', hip=True, over=0.42, wall='Plaster')
    if d - 2 * dep > 3.2 and not up:
        x = 0.3 * stair
        basin(s, x, 0, 0.72, 0.0, 0.46)


# ---------------------------------------------------------------- the walls of the city
WALK, HEAD = 5.0, 6.05


def rampart(s, L, broken=None, stair=None):
    """A length of the city wall along x, the country to the north (+z): a walk behind a parapet with stepped teeth."""
    X = L / 2
    s.box((0, WALK / 2 - 0.9, 0), (L + 0.3, WALK + 1.8, 2.5), mat='Ashlar', r=0.05)
    s.box((0, 0.1, 0.1), (L + 0.3, 2.4, 3.1), mat='Ashlar', r=0.12)                   # its foot
    s.box((0, WALK - 0.05, 0), (L + 0.3, 0.22, 2.7), mat='Paving', r=0.03, k=0.02)
    s.wall((-X - 0.1, 1.0), (X + 0.1, 1.0), HEAD, t=0.6, top=0.6, y0=WALK - 0.2, mat='Ashlar', wave=0.0, r=0.04)
    merlons(s, (-X, 1.0), (X, 1.0), HEAD + 0.05, t=0.6)
    s.wall((-X - 0.1, -1.15), (X + 0.1, -1.15), WALK + 0.42, t=0.32, top=0.32, y0=WALK - 0.2, mat='Ashlar', wave=0.0, r=0.04)
    s.fences.append(((0, 1.0, 1.25), (L + 0.6, 24.0, 0.5), 0))
    if stair is not None:                                                             # a stair of stone along its inner face, up to the east
        s.stairs((stair - 5.2, -2.05), (stair + 4.4, -2.05), 0, WALK, w=1.6, mat='Ashlar', rise=0.25)
        s.box((stair + 5.2, WALK / 2 - 0.3, -2.05), (1.7, WALK + 0.6, 1.6), mat='Ashlar', r=0.04)
        s.hole((stair + 5.2, WALK + 0.55, -1.15), (1.5, 1.0, 1.0), k=0.03)
    if broken is not None:
        s.fallen(broken - 2.6, broken + 2.6, -2, 2, 1.4, 9, 2.7)
        s.blast((broken, 4.2, 0), 2.4, soot=0.5)
        s.heap((broken, -2.2), 4.2, 3.4, 2.9)
        s.heap((broken - 0.6, -4.6), 3.4, 2.6, 1.1)
        s.heap((broken, 0.6), 3.4, 2.6, 3.2)


def wall_tower(s, a=7.0, h=7.75, rise=0.0, doors='we', long=10.4):
    """
    A square tower on the wall: the walk goes through its room, from which a stair leads to the platform. Where the
    ground climbs (rise, towards +x; below 0: towards -x) it is longer, and the stair in it leads on to the higher walk.
    """
    b = a / 2
    c = 0.6
    u = long / 2 if rise else b
    e = np.sign(rise)
    rise = abs(rise)
    if rise:
        h = WALK + rise + 3.1
    s.box((0, h / 2 - 1.0, c), (2 * u, h + 2.0, a), mat='Ashlar', r=0.06)
    s.box((0, 0.1, c), (2 * u + 0.7, 2.6, a + 0.7), mat='Ashlar', r=0.12)
    s.box((0, h - 0.45, c), (2 * u + 0.24, 0.2, a + 0.24), mat='Stucco', r=0.03, k=0.01)
    inner = a - 1.7
    if rise:
        s.hole((0, WALK + (rise + 2.7) / 2, c), (2 * u - 1.6, rise + 2.7, inner), k=0.02)
        s.stairs((e * (-u + 1.5), 0.0), (e * (u - 1.6), 0.0), WALK, WALK + rise, w=1.9, mat='Paving', rise=0.25, low=WALK - 0.4)
        s.box((e * (u - 1.0), WALK + rise / 2 - 0.2, 0.0), (1.5, rise + 0.4, 1.9), mat='Paving', r=0.03)
        for x, y in ((-u, WALK), (u, WALK + rise)):
            s.hole((e * x, y + 1.14, 0.0), (1.4, 2.3, 2.2), 90, arch=0.8, k=0.03)
        for x in (-u * 0.45, u * 0.45):
            s.hole((x, WALK + rise + 0.6, c + b), (0.32, 1.1, 2.4), k=0.02)
    else:
        s.hole((0, WALK + 1.20, c), (inner, 2.40, inner), k=0.02)
        for q, x in (('w', -b), ('e', b)):
            if q in doors:
                s.hole((x, WALK + 1.14, 0.0), (1.4, 2.3, 2.2), 90, arch=0.8, k=0.03)
        if 's' in doors:
            s.hole((0.0, WALK + 1.14, c - b), (1.4, 2.3, 2.2), arch=0.8, k=0.03)
        z = c + inner / 2 - 0.62
        s.hole((-0.22, h - 0.5, z), (inner - 1.5, 1.7, 1.2), k=0.02)
        s.stairs((-inner / 2 + 0.1, z), (inner / 2 - 0.85, z), WALK, h, w=1.2, mat='Paving', solid=False, rise=0.25)
        for x in (-1.6, 1.6):
            s.hole((x, WALK + 1.25, c + b), (0.32, 1.1, 2.4), k=0.02)
    f = 0.28
    for q in (-1, 1):
        s.wall((-u + f, c + q * (b - f)), (u - f, c + q * (b - f)), h + 0.45, t=0.5, top=0.5, y0=h - 0.2, mat='Ashlar', wave=0.0, r=0.03, end=0.2)
        s.wall((q * (u - f), c - b + f), (q * (u - f), c + b - f), h + 0.45, t=0.5, top=0.5, y0=h - 0.2, mat='Ashlar', wave=0.0, r=0.03, end=0.2)
        merlons(s, (-u, c + q * (b - f)), (u, c + q * (b - f)), h + 0.5, t=0.5)
        merlons(s, (q * (u - f), c - b + f + 0.5), (q * (u - f), c + b - f - 0.5), h + 0.5, t=0.5)
    s.fences.append(((0, 1.0, c + b - 0.05), (2 * u, 24.0, 0.5), 0))
    s.fences.append(((-u + 0.05, 1.0, (c + b + 1.4) / 2), (0.5, 24.0, c + b - 1.4), 0))
    if 's' in doors:                                                                  # a corner: the country lies on its other side too
        s.fences += [((u - 0.05, 1.0, c), (0.5, 24.0, a), 0), (((u + 1.4) / 2, 1.0, c - b + 0.05), (u - 1.4, 24.0, 0.5), 0)]
    else:
        s.fences.append(((u - 0.05, 1.0, (c + b + 1.4) / 2), (0.5, 24.0, c + b - 1.4), 0))
    s.mark('tower', (0, h, c))


def city_gate(s, w=15.0):
    """A gate of the city: two towers, between them a tall horseshoe arch in a frame of carved stone, its doors barred; a room over it."""
    H = 9.6
    for q in (-1, 1):
        s.box((q * 5.2, H / 2 - 1.0, 0.9), (4.6, H + 2.0, 6.0), mat='Ashlar', r=0.06)
        s.box((q * 5.2, 0.1, 0.9), (5.2, 2.6, 6.6), mat='Ashlar', r=0.12)
        s.hole((q * 5.2, WALK + 1.35, 0.3), (3.2, 2.7, 3.8), k=0.02)
        s.hole((q * 7.6, WALK + 1.12, 0.0), (1.4, 2.3, 1.8), 90, arch=0.8, k=0.03)
        s.hole((q * 5.2, WALK + 1.5, 3.6), (0.35, 1.2, 2.4), k=0.02)
        merlons(s, (q * 5.2 - 2.3, 3.65), (q * 5.2 + 2.3, 3.65), H + 0.1)
        merlons(s, (q * 5.2 - 2.3, -1.85), (q * 5.2 + 2.3, -1.85), H + 0.1)
        for z in (0.0, 1.8):
            s.box((q * 7.2, H + 0.12, z), (0.55, 0.56, 0.95), mat='Ashlar', r=0.04)
    s.box((0, 3.9, 0.4), (6.4, 9.8, 4.2), mat='Ashlar', r=0.05)
    horseshoe(s, 0, 0.4, 'x', 3.4, 2.35, 0.0, 4.2, 0.62, 19, deep=5.0)
    s.hole((0, WALK + 2.45, 0.3), (6.6, 2.4, 2.6), k=0.02)                             # the room over the arch, two steps up
    for q in (-1, 1):
        s.box((q * 3.1, WALK + 0.55, 0.3), (0.9, 0.7, 2.4), mat='Paving', r=0.03)
        s.hole((q * 1.2, WALK + 2.4, -1.6), (0.9, 1.2, 1.4), arch=0.8, k=0.02)
        s.hole((q * 1.2, WALK + 2.4, 2.4), (0.9, 1.2, 1.4), arch=0.8, k=0.02)
    merlons(s, (-2.8, 2.2), (2.8, 2.2), 8.9)
    for q in (-1, 1):                                                                 # the leaves of the gate, shut
        s.beam((q * 0.92, 2.55, 1.7), (1.86, 5.1, 0.16), 0, 'Door', uv='full', collide=True)
    s.beam((0, 1.5, 1.52), (3.5, 0.28, 0.2), 0, 'Wood', collide=True)
    brackets(s, -7.5, 7.5, -2.05, H - 0.3, -1)
    s.fences.append(((0, 0.0, 2.9), (15.6, 26.0, 0.5), 0))


def cascade(s, x, z0, run, h, w=1.0, n=6):
    """Water coming down beside a stair over a chute of marble, into a small basin."""
    for i in range(n):
        a, b = z0 + run * i / n, z0 + run * (i + 1) / n
        ya, yb = h * i / n, h * (i + 1) / n
        s.box((x, (yb + 0.1) / 2 - 0.3, (a + b) / 2), (w + 0.8, yb + 0.7, run / n + 0.1), mat='Marble', r=0.05)
        s.hole((x, yb + 0.25, (a + b) / 2 - 0.1), (w, 0.62, run / n + 0.1), k=0.02)
        water(s, x - w / 2 - 0.03, x + w / 2 + 0.03, a - 0.12, b - 0.10, yb + 0.03)
        sk = Skin()
        low = 0.25 if i == 0 else ya + 0.02
        sk.face([(x - w / 2, low, a - 0.16), (x + w / 2, low, a - 0.16), (x + w / 2, yb + 0.03, a - 0.12), (x - w / 2, yb + 0.03, a - 0.12)], (0, 0.1, -1), [(0, 0), (w / 2, 0), (w / 2, 0.4), (0, 0.4)], 'Marble', (0, 0, 1, 0))
        s.pools.append(sk.out())
    pool(s, x - w / 2 - 0.1, x + w / 2 + 0.1, z0 - 1.9, z0 - 0.1, 0.0, rim=0.35, high=0.42)


def great_stair(s, w, run, h, falls=False, mat='Ashlar'):
    """A broad stair coming down from a terrace, a rest half way; low stepped cheeks, or water falling at both its sides."""
    n = int(round(h / 0.175))
    half, rest = n // 2, 1.7
    step = (run - rest) / n
    z = -run / 2
    for i in range(n):
        d = step + (rest if i == half - 1 else 0.0)
        top = h * (i + 1) / n
        s.box((0, top / 2 - 0.3, z + d / 2), (w, top + 0.6, d + 0.10), mat='Marble' if falls else 'Paving', r=0.03, k=0.02)
        z += d
    for q in (-1, 1):
        x = q * (w / 2 + 0.22)
        m = 6
        for i in range(m):
            a, b = -run / 2 + run * i / m, -run / 2 + run * (i + 1) / m
            top = h * (i + 1) / m + 0.42
            s.box((x, top / 2 - 0.3, (a + b) / 2), (0.46, top + 0.6, run / m + 0.02), mat=mat, r=0.04, k=0.02)
            s.box((x, top + 0.03, (a + b) / 2), (0.60, 0.12, run / m + 0.06), mat='Marble', r=0.03, k=0.01)
        s.prop('pot_d', (x, h / m + 0.50, -run / 2 + run / m / 2), 0, 0.62)
        if falls:
            cascade(s, q * (w / 2 + 1.40), -run / 2, run, h)


def terrace(s, L, h, face='stone', gaps=(), rail=True, doors=()):
    """The wall under a terrace, and along its edge a parapet of stone; gaps: (x, width) where one comes up or goes over."""
    T.retain(s, L, h, face=face, doors=doors, mat='Ashlar')
    if not rail:
        return
    X = L / 2
    s.wall((-X, 0.36), (X, 0.36), h + 0.78, t=0.42, top=0.42, y0=h - 0.3, mat='Ashlar', wave=0.0, r=0.03)
    s.box((0, h + 0.80, 0.36), (L, 0.13, 0.56), mat='Marble', r=0.03, k=0.01)
    n = max(1, int(L / 4.2))
    for i in range(n + 1):
        x = -X + 0.4 + (L - 0.8) * i / n
        s.box((x, h + 0.42, 0.36), (0.62, 1.15, 0.62), mat='Ashlar', r=0.04, k=0.02)
        s.box((x, h + 1.02, 0.36), (0.74, 0.12, 0.74), mat='Marble', r=0.03, k=0.01)
    for x, w in gaps:
        s.hole((x, h + 0.85, 0.36), (w, 1.65, 1.4), k=0.02)


def plazuela(s):
    """A small square among the houses: a fountain, benches of stone, beds for orange trees."""
    s.box((0, -0.1, 0), (9.6, 0.42, 11.4), mat='Paving', r=0.04)
    fountain(s, 0, 0, 0.10, 1.6)
    for qx in (-1, 1):
        for qz in (-1, 1):
            s.box((qx * 3.4, 0.2, qz * 4.0), (1.7, 0.7, 1.7), mat='Ashlar', r=0.05)
            s.hole((qx * 3.4, 0.62, qz * 4.0), (1.2, 0.4, 1.2), k=0.02)
        s.box((qx * 4.2, 0.28, 0), (0.55, 0.5, 2.6), mat='Marble', r=0.04)
        s.box((0, 0.28, qx * 5.0), (2.6, 0.5, 0.55), mat='Marble', r=0.04)


def cobertizo(s, span=5.5, w=4.4, top=T.TOP):
    """A room's worth of roof across a lane, on two arches: from the houses' roofs one walks over it to the other side."""
    Z = span / 2
    for q in (-1, 1):
        s.wall((q * (w / 2 - 0.25), -Z - 0.2), (q * (w / 2 - 0.25), Z + 0.2), top + 0.75, t=0.5, top=0.5, mat='Plaster', wave=0.0, r=0.03)
        horseshoe(s, q * (w / 2 - 0.25), 0, 'z', 2.0, 1.25, 0.0, 0.5, 0.26, 13, alfiz=False)
    T.slab(s, -w / 2, w / 2, -Z - 0.2, Z + 0.2, top, 0.24, 'MudRoof')
