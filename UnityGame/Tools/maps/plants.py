"""
What grows round an Afghan village: mulberry, plane (chinar), poplar, apricot, a dead tree, shrubs. A trunk of bent
tapering tubes that forks, and branches of leaves (pictures with holes) set at the ends of the twigs, turned
outwards, lit as one round crown. Two levels of detail each. Vertex colour: r light in the crown (dark inside),
b 1, a how far the wind moves it.
"""
import numpy as np

S = 2048
CELL = dict(mulberry=(0, 0, 1024, 1024), poplar=(1024, 0, 1024, 1024), almond=(0, 1024, 1024, 1024),
            # the second sheet, 'Blooms' (2048 x 1024): the garden of the palace
            cypress=(0, 0, 520, 1024), palm=(520, 0, 376, 1024), orange=(896, 0, 700, 680), rose=(1596, 0, 452, 340), iris=(1596, 340, 452, 340), lavender=(896, 680, 420, 344), daisy=(1316, 680, 420, 344),
            dry=(1024, 1024, 512, 340), green=(1536, 1024, 512, 340), sage=(1024, 1364, 512, 340), shrub=(1536, 1364, 512, 340), wheat=(1024, 1704, 1024, 344))


BLOOMS = ('cypress', 'palm', 'orange', 'rose', 'iris', 'lavender', 'daisy')


def sheet_of(cell):
    return 'Blooms' if cell in BLOOMS else 'Leaves'


def cell_uv(name, u, v, u0=0.0, u1=1.0):
    x, y, w, h = CELL[name]
    m = 6
    return (x + m + (u0 + u * (u1 - u0)) * (w - 2 * m)) / S, 1 - (y + m + (1 - v) * (h - 2 * m)) / (S / 2 if name in BLOOMS else S)


class Mesh:
    def __init__(self):
        self.p, self.n, self.uv, self.c, self.f = [], [], [], [], []

    def out(self):
        return dict(p=np.array(self.p, np.float32).reshape(-1, 3), n=np.array(self.n, np.float32).reshape(-1, 3), uv=np.array(self.uv, np.float32).reshape(-1, 2),
                    c=np.array(self.c, np.float32).reshape(-1, 4), f=np.array(self.f, np.int64).reshape(-1, 3))


def tube(m, pts, radii, sides, sway):
    """A bent tube along points; the bark's picture (1.6 m) goes round and along it."""
    pts = np.array(pts, float)
    base = len(m.p)
    d = np.gradient(pts, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    ref = np.array([1.0, 0, 0]) if abs(d[0][0]) < 0.8 else np.array([0, 0, 1.0])
    run = 0.0
    turns = max(1, round(2 * np.pi * radii[0] / 0.8))
    for i, (q, r) in enumerate(zip(pts, radii)):
        if i:
            run += np.linalg.norm(q - pts[i - 1])
        a = np.cross(d[i], ref)
        a /= np.linalg.norm(a)
        b = np.cross(d[i], a)
        for k in range(sides + 1):
            t = 2 * np.pi * k / sides
            o = a * np.cos(t) + b * np.sin(t)
            m.p.append(q + o * r)
            m.n.append(o)
            m.uv.append((turns * k / sides * 0.5, run / 1.6))
            m.c.append((0.85, 0, 1, sway[i]))
    for i in range(len(pts) - 1):
        for k in range(sides):
            a, b = base + i * (sides + 1) + k, base + (i + 1) * (sides + 1) + k
            m.f += [(a, a + 1, b), (a + 1, b + 1, b)]


def fix_faces(q):
    """Turn every triangle the way its normals say (Unity: clockwise seen from outside)."""
    t = q['p'][q['f']]
    c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    bad = (c * q['n'][q['f']].mean(1)).sum(1) < 0
    q['f'][bad] = q['f'][bad][:, ::-1]
    return q


def spray(m, cell, at, along, size, rng, centre, radius, sway, wide=1.0, bend=0.25):
    """One branch of leaves: a slightly bent sheet starting at a twig's end; its light is the crown's."""
    along = along / np.linalg.norm(along)
    side = np.cross(along, rng.normal(size=3))
    side /= np.linalg.norm(side)
    face = np.cross(side, along)
    base = len(m.p)
    flip = rng.random() < 0.5
    for j, v in enumerate((0.0, 0.55, 1.0)):
        for u in (0.0, 1.0):
            q = at + along * size * (v - 0.06) + side * size * wide * (u - 0.5) + face * size * bend * (v * v)
            o = (q - centre) / radius
            l = np.linalg.norm(o)
            n = o / max(l, 1e-3) * 0.8 + np.array([0, 0.35, 0])
            m.p.append(q)
            m.n.append(n / np.linalg.norm(n))
            m.uv.append(cell_uv(cell, 1 - u if flip else u, v))
            m.c.append((np.clip(0.42 + 0.58 * l ** 1.4 + 0.10 * o[1], 0.3, 1), 0, 1, sway * (0.5 + 0.5 * v)))
    for j in range(2):
        a = base + 2 * j
        m.f += [(a, a + 2, a + 1), (a + 1, a + 2, a + 3)]


def frond(m, at, yaw, up, length, wide, sway, rng, segs=4, light=1.0):
    """A leaf of the date palm: it rises, bends over and hangs; folded along its rib."""
    d = np.array([np.sin(yaw), 0, np.cos(yaw)])
    side = np.array([np.cos(yaw), 0, -np.sin(yaw)])
    base = len(m.p)
    q, a = np.array(at, float), up
    for j in range(segs + 1):
        v = j / segs
        t = d * np.cos(a) + np.array([0, np.sin(a), 0])
        n = np.array([0, np.cos(a), 0]) - d * np.sin(a)
        w = wide * (0.55 + 0.45 * np.sin(np.pi * min(1, v + 0.15)))
        for u in (-1, 0, 1):
            m.p.append(q + side * w * u / 2 - n * abs(u) * w * 0.20)
            nn = n * 0.8 + side * u * 0.4 + np.array([0, 0.5, 0])
            m.n.append(nn / np.linalg.norm(nn))
            m.uv.append(cell_uv('palm', (u + 1) / 2, v))
            m.c.append((light * (0.55 + 0.45 * v), 0, 1, sway * (0.3 + 0.7 * v)))
        q = q + t * length / segs
        a -= (up + 0.9) / segs * (0.6 + 0.8 * v)
    for j in range(segs):
        for k in range(2):
            i = base + j * 3 + k
            m.f += [(i, i + 3, i + 1), (i + 1, i + 3, i + 4)]


def palm(seed, lod):
    rng = np.random.default_rng(seed * 57 + 3)
    bark, leaf = Mesh(), Mesh()
    H = 7.6 * rng.uniform(0.85, 1.2)
    b = rng.uniform(-0.5, 0.5, 2)
    ys = np.linspace(-0.3, H, 7)
    pts = [np.array([b[0] * (y / H) ** 2, y, b[1] * (y / H) ** 2]) for y in ys]
    tube(bark, pts, [0.30, 0.22, 0.19, 0.18, 0.18, 0.20, 0.13], 8 if lod == 0 else 5, np.linspace(0, 0.25, 7) ** 1.5)
    n = 34 if lod == 0 else 15
    for i in range(n):
        t = i / n
        up = 1.25 - 1.75 * t + rng.normal(0, 0.08)
        frond(leaf, pts[-1] + np.array([0, 0.05 - 0.25 * t, 0]), i * 2.39996 + rng.normal(0, 0.1), up, rng.uniform(2.5, 3.1) * (1 - 0.15 * t), (0.95 if lod == 0 else 1.5), 0.8, rng, segs=5 if lod == 0 else 3, light=1.0 - 0.35 * t)
    return [('Bark', fix_faces(bark.out())), ('Blooms', leaf.out())], H + 1.2, 2.6


def cypress(seed, lod):
    """The dark flame of the Andalusian garden: upright boughs in rings round one stem, close to one another."""
    rng = np.random.default_rng(seed * 71 + 9)
    bark, leaf = Mesh(), Mesh()
    H, R = 9.6 * rng.uniform(0.9, 1.12), 0.95 * rng.uniform(0.9, 1.1)
    tube(bark, [(0, -0.3, 0), (0, 0.6, 0), (0, H * 0.8, 0)], [0.24, 0.17, 0.03], 7 if lod == 0 else 4, [0, 0, 0.5])
    n = 84 if lod == 0 else 24
    for i in range(n):
        t = (i + 0.5) / n
        y = 0.25 + (H - 2.0) * t
        w = R * min(1.0, 0.45 + 2.6 * t) * (1 - t ** 2.6) ** 0.7
        a = i * 2.39996 + rng.normal(0, 0.15)
        o = np.array([np.sin(a), 0, np.cos(a)])
        size = (2.15 if lod == 0 else 3.1) * (1 - 0.35 * t) * rng.uniform(0.9, 1.1)
        spray(leaf, 'cypress', o * w * 0.42 + (0, y, 0), o * 0.24 * (1 - t * 0.6) + np.array([0, 1.0, 0]), size, rng, np.array([0, y + size * 0.4, 0]), max(0.35, w), 0.25 + 0.5 * t, wide=0.62 if lod == 0 else 0.75, bend=-0.05)
    return [('Bark', fix_faces(bark.out())), ('Blooms', leaf.out())], H, R


def orange(seed, lod):
    """A clipped orange tree: a short clean stem, a round crown."""
    rng = np.random.default_rng(seed * 83 + 21)
    bark, leaf = Mesh(), Mesh()
    H, R, clear = 3.7 * rng.uniform(0.94, 1.08), 1.35 * rng.uniform(0.95, 1.08), 1.35
    tube(bark, [(0, -0.3, 0), (0.02, 0.5, 0), (0, clear + 0.5, 0.02)], [0.13, 0.085, 0.07], 7 if lod == 0 else 4, [0, 0, 0.02])
    c = np.array([0, clear + (H - clear) * 0.5, 0])
    for i in range(5):
        a = i * 1.257 + rng.uniform(-0.3, 0.3)
        tube(bark, [(0, clear + 0.35, 0), c + np.array([np.sin(a), 0.2, np.cos(a)]) * R * 0.6], [0.045, 0.015], 4 if lod == 0 else 3, [0.05, 0.3])
    n = 78 if lod == 0 else 24
    for i in range(n):
        y = 1 - 2 * (i + 0.5) / n
        a = i * 2.39996
        o = np.array([np.sqrt(1 - y * y) * np.sin(a), y, np.sqrt(1 - y * y) * np.cos(a)])
        at = c + o * np.array([R, (H - clear) / 2, R]) * rng.uniform(0.22, 0.58)
        spray(leaf, 'orange', at, o + np.array([0, 0.45, 0]) + rng.normal(0, 0.2, 3), (1.0 if lod == 0 else 1.65) * rng.uniform(0.85, 1.12), rng, c, R, 0.45, wide=1.0, bend=0.2)
    return [('Bark', fix_faces(bark.out())), ('Blooms', leaf.out())], H, R


def tree(kind, seed, lod=0):
    if kind in ('palm', 'cypress', 'orange'):
        return dict(palm=palm, cypress=cypress, orange=orange)[kind](seed, lod)
    rng = np.random.default_rng(seed * 101 + hash_(kind))
    bark, leaf = Mesh(), Mesh()
    K = dict(mulberry=(6.8, 3.1, 0.22, 'mulberry', 130, 1.75, 1.7), chinar=(14.5, 6.4, 0.62, 'mulberry', 290, 2.7, 4.0), avenue=(7.4, 2.2, 0.15, 'mulberry', 104, 1.45, 3.1), apricot=(4.4, 2.3, 0.13, 'almond', 100, 1.25, 1.0),
             poplar=(13.5, 1.35, 0.20, 'poplar', 96, 1.8, 1.6), almond=(5.4, 2.6, 0.15, 'almond', 110, 1.4, 1.2), dead=(6.0, 2.6, 0.20, None, 0, 0, 1.6))[kind]
    H, R, r0, cell, count, size, clear = K
    H *= rng.uniform(0.92, 1.08)
    sides = 8 if lod == 0 else 5
    ends = []
    if kind == 'poplar':
        n = 7
        lean = rng.normal(0, 0.02, 2)
        pts = [np.array([lean[0] * y + rng.normal(0, 0.03), y, lean[1] * y + rng.normal(0, 0.03)]) for y in np.linspace(-0.3, H * 0.93, n)]
        tube(bark, pts, np.linspace(r0, 0.02, n), sides, np.linspace(0, 0.8, n) ** 2)
        for i in range(count):
            y = clear + (H - clear) * ((i + 0.5) / count) ** 0.9
            t = (y - clear) / (H - clear)
            w = R * np.sin(np.pi * min(1, 0.12 + t * 0.9)) ** 0.6 * 0.55
            a = i * 2.4 + rng.uniform(-0.4, 0.4)
            o = np.array([np.sin(a), 0, np.cos(a)])
            at = np.array([lean[0] * y, y, lean[1] * y]) + o * w * rng.uniform(0.1, 0.7)
            ends.append((at, o * 0.55 + np.array([0, 1.0, 0]), 0.3 + 0.7 * t))
        centre, rad = np.array([0, 0, 0.0]), R
    else:
        # trunk, then limbs that fork twice
        lean = rng.normal(0, 0.10, 2)
        fork = clear * rng.uniform(0.9, 1.15)
        p0 = np.array([0, -0.35, 0.0])
        p1 = np.array([lean[0] * fork, fork, lean[1] * fork])
        mid = (p0 + p1) / 2 + np.append(rng.normal(0, 0.05 * H / 6, 1), [0]).tolist()[0] * np.array([1, 0, 0.5])
        tube(bark, [p0, p0 + (mid - p0) * 0.35 + [0, .1, 0], mid, p1], [r0 * 1.55, r0 * 1.08, r0 * 0.95, r0 * 0.85], sides, [0, 0, 0, 0.02])
        limbs = 4 if kind != 'chinar' else 6
        for i in range(limbs):
            a = 2 * np.pi * i / limbs + rng.uniform(-0.4, 0.4)
            up = rng.uniform(0.75, 1.5) if i else 2.6
            d = np.array([np.sin(a), up, np.cos(a)])
            d /= np.linalg.norm(d)
            L = (H - fork) * rng.uniform(0.55, 0.72)
            q1 = p1 + d * L * 0.45 + rng.normal(0, 0.05 * L, 3)
            q2 = p1 + d * L + np.array([0, 0.06 * L, 0]) + rng.normal(0, 0.05 * L, 3)
            tube(bark, [p1 - d * 0.1, q1, q2], [r0 * 0.62, r0 * 0.40, r0 * 0.20], max(4, sides - 2), [0.02, 0.1, 0.3])
            for k in range(3 if lod == 0 or kind == 'dead' else 2):
                b = a + rng.uniform(-1.2, 1.2)
                e = np.array([np.sin(b), rng.uniform(0.1, 1.3), np.cos(b)])
                e /= np.linalg.norm(e)
                s0 = q1 + (q2 - q1) * rng.uniform(0.0, 0.8)
                l2 = R * rng.uniform(0.45, 0.8)
                q3 = s0 + e * l2 * 0.55 + rng.normal(0, 0.04 * l2, 3)
                q4 = s0 + e * l2 + rng.normal(0, 0.06 * l2, 3) + [0, 0.05 * l2, 0]
                tube(bark, [s0, q3, q4], [r0 * 0.28, r0 * 0.16, r0 * 0.05], 4 if lod == 0 else 3, [0.15, 0.3, 0.5])
                ends.append((q3, e, 0.5))
                ends.append((q4, e, 0.7))
                if kind == 'dead' and lod == 0:
                    for _ in range(2):
                        g = e + rng.normal(0, 0.6, 3)
                        tube(bark, [q3, q3 + g * l2 * 0.3, q3 + g * l2 * 0.5 + [0, .1, 0]], [r0 * 0.1, r0 * 0.05, r0 * 0.02], 3, [0.3, 0.4, 0.5])
        centre = np.array([lean[0] * fork, fork + (H - fork) * 0.42, lean[1] * fork])
        rad = np.array([R, (H - fork) * 0.62, R]).mean()
        # the crown is filled out to an uneven round shape
        while len(ends) < count:
            o = rng.normal(size=3)
            o /= np.linalg.norm(o)
            o[1] = o[1] * 0.9 + 0.1
            q = centre + o * np.array([R, (H - fork) * 0.55, R]) * rng.uniform(0.30, 0.88) ** 0.8 * (1 + 0.16 * np.sin(3 * np.arctan2(o[0], o[2]) + seed))
            ends.append((q, o + np.array([0, 0.35, 0]) + rng.normal(0, 0.3, 3), 0.7))
    if cell:
        pick = ends if lod == 0 else [ends[i] for i in rng.permutation(len(ends))[:max(10, int(count * 0.30))]]
        for at, along, sw in pick[:count]:
            c = centre if kind != 'poplar' else np.array([at[0] * 0.0, at[1] - 0.3, 0])
            spray(leaf, cell, at, np.array(along, float), size * rng.uniform(0.8, 1.15) * (1.0 if lod == 0 else 1.62), rng, c, rad, sw)
    res = [('Bark', fix_faces(bark.out()))]
    if cell:
        res.append(('Leaves', leaf.out()))
    return res, H, R


def hash_(s):
    return sum((i + 1) * ord(c) for i, c in enumerate(s))


def tuft(cell, w, h, planes, rng, m, at, yaw, scale, tilt=0.0, sway=0.6, shade=0.55):
    """Grass or a shrub standing at a place: crossed sheets, lit from above like the ground round them."""
    for k in range(planes):
        a = yaw + np.pi * k / planes
        d = np.array([np.cos(a), 0, np.sin(a)]) * w * scale / 2
        lean = np.array([-np.sin(a), 0, np.cos(a)]) * tilt * h * scale
        b = len(m.p)
        for u, v in ((0, 0), (1, 0), (0, 1), (1, 1)):
            m.p.append(np.array(at) + d * (2 * u - 1) + np.array([0, h * scale * v - 0.04 * scale, 0]) + lean * v)
            m.n.append((0.12 * (2 * u - 1), 1, 0.05))
            m.uv.append(cell_uv(cell, u, v))
            m.c.append((shade + (1 - shade) * v, 0, 1, sway * v * scale))
        m.f += [(b, b + 2, b + 1), (b + 1, b + 2, b + 3)]
