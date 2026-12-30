"""
Buildings with straight edges (kit.py makes the soft ones of mud): walls with their doors and windows cut exactly out of
them, floors, roofs, stairs, made of as few faces as they need. Every opening has its reveals, every wall its own
materials outside and inside and in bands (a dado of tiles, a frieze), and no two faces meet but at common points.

A Block is one building in its own frame (x right, y up, z forward), as kit.Site; it hands on the same things.
A material is a name (its picture in metres), or an Atlas: a piece of a picture that has many things on it.
"""
import numpy as np
from kit import M, box_mesh, turn, _rx, _rz
from andalus import Skin, HORSE

CLEAN = (0.0, 0.03, 1.0, 0.0)


class Atlas:
    """A rectangle of a picture (from its lower left, 0..1) that covers w x h metres and is set beside itself."""
    def __init__(self, mat, u0, v0, u1, v1, w, h, flip=True):
        self.mat, self.r, self.w, self.h, self.flip = mat, (u0, v0, u1, v1), w, h, flip


class Tile:
    """One of Steel City's pictures that goes on without end, so many metres wide (and high)."""
    def __init__(self, mat, w, h=None):
        self.mat, self.w, self.h = mat, w, h or w


def _plain(mat):
    return mat.mat if isinstance(mat, (Atlas, Tile)) else mat


def _solid(mat):
    """What the edges of a thing are made of whose faces are a picture in an atlas (that knows no metres)."""
    return EDGE if isinstance(mat, (Atlas, Tile)) else mat


EDGE = 'WarConcrete'


class Hole:
    """An opening in a wall: strips (u0, u1, floor at both, head at both)."""
    def __init__(self, u, w, y, h, kind='rect', fine=8, reveal=None, foils=9):
        self.u, self.w, self.y, self.h, self.kind, self.reveal = u, w, y, h, kind, reveal
        half = w / 2
        self.top = y + h
        s = self.s = []
        self.a = (u, w, y, h, kind, fine, reveal, foils)
        if kind == 'rect':
            s.append((u - half, u + half, y, y, y + h, y + h))
            return
        if kind == 'shoe':                          # a horseshoe on jambs of height h
            R = HORSE * w
            yc = y + h + np.sqrt(R * R - half * half)
            t = np.linspace(-R, R, fine * 2 + 1)
            x = np.unique(np.concatenate([R * np.sin(np.linspace(-np.pi / 2, np.pi / 2, fine * 2 + 1)), [-half, half]]).round(5))
            up = lambda v: yc + np.sqrt(np.maximum(0, R * R - v * v))
            dn = lambda v: yc - np.sqrt(np.maximum(0, R * R - v * v))
            for a, b in zip(x[:-1], x[1:]):
                if b - a < 1e-4:
                    continue
                m = (a + b) / 2
                lo = (y, y) if abs(m) < half else (max(dn(a), y + h), max(dn(b), y + h))
                s.append((u + a, u + b, lo[0], lo[1], up(a), up(b)))
            self.top = yc + R
            return
        if kind == 'round':
            t = np.linspace(-np.pi / 2, np.pi / 2, fine + 1)
            x, z = half * np.sin(t), half * np.cos(t)
        elif kind == 'flat':                        # a segment of a circle, a fifth of the width high
            t = np.linspace(-1, 1, fine + 1)
            x, z = half * t, 0.2 * w * (1 - t * t)
        elif kind == 'foil':                        # the arches of the Nasrids: raised, scalloped
            t = np.linspace(-np.pi / 2, np.pi / 2, foils * 2 + 1)
            r = 1 - 0.075 * (np.arange(foils * 2 + 1) % 2 == 0)
            r[0] = r[-1] = 1
            x, z = half * np.sin(t) * r, half * 1.12 * np.cos(t) * r
            x[0], x[-1] = -half, half
        for i in range(len(x) - 1):
            if x[i + 1] - x[i] > 1e-4:
                s.append((u + x[i], u + x[i + 1], y, y, y + h + max(0, z[i]), y + h + max(0, z[i + 1])))
        self.top = y + h + z.max()

    def coarse(self):
        u, w, y, h, kind, fine, reveal, foils = self.a
        return Hole(u, w, y, h, 'round' if kind == 'foil' else kind, 3 if kind == 'shoe' else 4, reveal)


def door(u, w=1.3, h=2.2, y=0.0, kind='rect', **kw):
    return Hole(u, w, y, h, kind, **kw)


class Block:
    def __init__(self, name, at, yaw, size, seed=1, wear=0.0):
        self.name, self.at, self.yaw, self.size, self.seed = name, np.array(at, float), yaw, size, seed
        self.rng = np.random.default_rng(seed)
        self.wear = wear                               # 0: as on its first day; 1: a town that has stood in the rain for long
        self.near, self.far, self.seen, self.seen_far = Skin(), Skin(), Skin(), Skin()
        self.skins, self.trim, self.props, self.marks, self.breaks, self.pools, self.fences = [], [], [], {}, [], [], []
        self.prints = []                               # what stands on the ground: (x, z, w, d, yaw)
        self.clods = []

    # ------------------------------------------------ small helps
    def _c(self, y, foot=None, out=True):
        """The wear at a height over the foot of a wall: rain and dust from the street, darker under the head."""
        if self.wear <= 0 or not out:
            return CLEAN
        low = max(0.0, 1 - (y - (foot if foot is not None else 0.0)) / 0.9)
        return (0.0, self.wear * (0.10 + 0.40 * low), 1.0, self.wear * 0.25 * low)

    def _uv(self, mat, L, y0, flip):
        """Where a picture is cut (lines along the wall and up it) and how it lies: (u lines, y lines, uv(u, y, middle))."""
        if isinstance(mat, Tile):
            o = self.rng.uniform(0, 7)
            sg = -1.0 if flip else 1.0
            return [], [], lambda u, y, mu, my: ((o + sg * u) / mat.w, y / mat.h)
        if not isinstance(mat, Atlas):
            o = self.rng.uniform(0, 7)
            sg = -1.0 if flip else 1.0
            return [], [], lambda u, y, mu, my: (o + sg * u, y)
        n = max(1, int(round(L / mat.w)))
        w = L / n if L / n > 0.6 * mat.w else mat.w
        x0, v0, x1, v1 = mat.r

        def uv(u, y, mu, my):
            k, j = np.floor(mu / w), np.floor((my - y0) / mat.h)
            f = min(1.0, max(0.0, u / w - k))
            if (k % 2 == 1) == mat.flip:
                f = 1 - f
            return x0 + (x1 - x0) * f, v0 + (v1 - v0) * min(1.0, max(0.0, (y - y0) / mat.h - j))
        return [w * i for i in range(1, int(L / w) + 1)], [y0 + mat.h * i for i in range(0, 9)], uv

    # ------------------------------------------------ walls
    def wall(self, a, b, y1, y0=-0.5, t=0.4, out='Lime', inn=None, holes=(), cap=None, ends=(True, True), outs=(), inns=(), reveal=None, top=None, under=False, grid=2.6, solid=True, only=None, foot=None, far=True):
        """A wall from a to b (x, z), its outer face to the right of the way; a, b on its middle line. outs/inns: bands (from, to,
        material) over its faces. top: its head as a line ((u, y), ...). under: it is seen from below (over an arcade)."""
        a, b = np.array(a, float), np.array(b, float)
        L = float(np.hypot(*(b - a)))
        if L < 0.02:
            return
        e = (b - a) / L
        n = np.array((e[1], -e[0]))
        inn = inn or out
        reveal = reveal or _solid(inn if not isinstance(inn, (Atlas, Tile)) else out)
        foot = y0 if foot is None else foot
        P = lambda u, y, v: (a[0] + e[0] * u + n[0] * v, y, a[1] + e[1] * u + n[1] * v)
        E, N3 = np.array((e[0], 0, e[1])), np.array((n[0], 0, n[1]))
        tu, ty = zip(*top) if top is not None else ((0, L), (y1, y1))
        head = lambda u: float(np.interp(u, tu, ty))
        level = None if solid else 1
        for lod in (0, 1):
            if lod and not far:
                continue
            sk = (self.near if solid else self.seen) if lod == 0 else self.far
            hs = [h if lod == 0 else h.coarse() for h in holes if lod == 0 or h.w * h.h > 0.9]
            lines = {0.0, L} | {round(float(x), 5) for h in hs for q in h.s for x in q[:2]} | ({round(float(u), 5) for u in tu if 0 < u < L})
            faces = []
            if only in (None, 'out'):
                faces.append((t / 2, 1, out, outs))
            if only in (None, 'in'):
                faces.append((-t / 2, -1, inn, inns))
            for v, side, base, bands in faces:
                ul, yl, uvs = set(lines), set(), {}
                for mat in [base] + [q[2] for q in bands]:
                    f0 = foot
                    for q in bands:
                        if q[2] is mat and isinstance(mat, Atlas):
                            f0 = q[0]
                    us, ys, fn = self._uv(mat, L, f0, side < 0)
                    uvs[id(mat)] = fn
                    ul |= {round(float(u), 5) for u in us if 0.02 < u < L - 0.02}
                    yl |= {y for y in ys}
                yl |= {float(q[i]) for q in bands for i in (0, 1)}
                if lod == 0 and grid:
                    yl |= {foot + 0.45, foot + 1.6} if y1 - y0 > 1.2 else set()
                    s = sorted(ul)
                    for p, q in zip(s[:-1], s[1:]):
                        m = int(np.ceil((q - p) / grid))
                        ul |= {round(p + (q - p) * i / m, 5) for i in range(1, m)}
                ul = sorted(ul)
                clean = [ul[0]]
                for u in ul[1:]:
                    if u - clean[-1] > 1e-3:
                        clean.append(u)
                ul = clean
                cells, Y = [], [set() for _ in ul]
                for k in range(len(ul) - 1):
                    p, q = ul[k], ul[k + 1]
                    mid = (p + q) / 2
                    parts = [(y0, y0, head(p), head(q))]
                    for h in hs:
                        for (s0, s1, l0, l1, h0, h1) in h.s:
                            if s0 <= mid <= s1:
                                fp, fq = (p - s0) / (s1 - s0), (q - s0) / (s1 - s0)
                                lp, lq, hp, hq = l0 + (l1 - l0) * fp, l0 + (l1 - l0) * fq, h0 + (h1 - h0) * fp, h0 + (h1 - h0) * fq
                                new = []
                                for A0, B0, A1, B1 in parts:
                                    if max(lp, lq) > max(A0, B0) + 1e-4:
                                        new.append((A0, B0, min(lp, A1), min(lq, B1)))
                                    if min(hp, hq) < min(A1, B1) - 1e-4 or hp < A1 - 1e-4 or hq < B1 - 1e-4:
                                        new.append((max(hp, A0), max(hq, B0), A1, B1))
                                parts = new
                                break
                    for A0, B0, A1, B1 in parts:
                        for y in sorted(yl):
                            if y > max(A0, B0) + 0.02 and y < min(A1, B1) - 0.02:
                                cells.append((k, A0, B0, y, y))
                                A0 = B0 = y
                        cells.append((k, A0, B0, A1, B1))
                for k, A0, B0, A1, B1 in cells:
                    Y[k] |= {A0, A1}
                    Y[k + 1] |= {B0, B1}
                for k, A0, B0, A1, B1 in cells:
                    if max(A1 - A0, B1 - B0) < 1e-4:
                        continue
                    l = [A0] + sorted(y for y in Y[k] if A0 + 1e-4 < y < A1 - 1e-4) + ([A1] if A1 > A0 + 1e-4 else [])
                    r = [B0] + sorted(y for y in Y[k + 1] if B0 + 1e-4 < y < B1 - 1e-4) + ([B1] if B1 > B0 + 1e-4 else [])
                    my, mu = (A0 + B0 + A1 + B1) / 4, (ul[k] + ul[k + 1]) / 2
                    mat = base
                    for y_, y2, m2 in bands:
                        if y_ <= my <= y2:
                            mat = m2
                    fn = uvs[id(mat)]
                    # a zip of triangles between the two sides
                    i = j = 0
                    base_k = len(sk.p)
                    pts = [(ul[k], y) for y in l] + [(ul[k + 1], y) for y in r]
                    for u, y in pts:
                        sk.p.append(np.array(P(u, y, v)))
                        sk.n.append(N3 * side)
                        sk.uv.append(fn(u, y, mu, my))
                        sk.c.append(self._c(y, foot, side > 0))
                    mt = M[_plain(mat)]
                    while i < len(l) - 1 or j < len(r) - 1:
                        fi = (l[i + 1] - A0) / max(A1 - A0, 1e-9) if i < len(l) - 1 else 9
                        fj = (r[j + 1] - B0) / max(B1 - B0, 1e-9) if j < len(r) - 1 else 9
                        if fi <= fj:
                            t3 = (base_k + i, base_k + i + 1, base_k + len(l) + j)
                            i += 1
                        else:
                            t3 = (base_k + i, base_k + len(l) + j + 1, base_k + len(l) + j)
                            j += 1
                        sk.f.append(t3 if side > 0 else t3[::-1])
                        sk.m.append(mt)
            # the faces inside the openings
            half = t / 2
            for h in hs:
                rv = h.reveal or reveal
                S = h.s
                for (s0, s1, l0, l1, h0, h1) in S:
                    if s1 <= 0 or s0 >= L:
                        continue
                    for y_0, y_1, up in ((h0, h1, -1), (l0, l1, 1)):
                        if up > 0 and y_0 < y0 + 0.02:
                            continue
                        d = np.array((0, 0, 0.0)) + E * (y_0 - y_1) * up + np.array((0, 1, 0)) * (s1 - s0) * up
                        sk.face([P(s0, y_0, -half), P(s1, y_1, -half), P(s1, y_1, half), P(s0, y_0, half)], d / np.linalg.norm(d), [(s0, -half), (s1, -half), (s1, half), (s0, half)], rv, CLEAN)
                edges = sorted({round(float(x), 5) for q in S for x in q[:2]})
                for x in edges:
                    left = next(((q[3], q[5]) for q in S if abs(q[1] - x) < 1e-4), None)
                    right = next(((q[2], q[4]) for q in S if abs(q[0] - x) < 1e-4), None)
                    for A, B, sg in ((left, right, -1), (right, left, 1)):          # open on A's side, solid on the other
                        if A is None:
                            continue
                        spans = [A] if B is None else [(A[0], min(A[1], B[0])), (max(A[0], B[1]), A[1])]
                        for lo, hi in spans:
                            lo = max(lo, y0)
                            if hi - lo > 1e-3:
                                sk.face([P(x, lo, -half), P(x, hi, -half), P(x, hi, half), P(x, lo, half)], E * sg, [(-half, lo), (-half, hi), (half, hi), (half, lo)], rv, CLEAN)
            capm = cap or _solid(out)
            for u0, u1 in zip(tu[:-1], tu[1:]):
                p, q = head(u0), head(u1)
                d = np.array((0, 1.0, 0)) * (u1 - u0) - E * (q - p)
                sk.face([P(u0, p, -half), P(u1, q, -half), P(u1, q, half), P(u0, p, half)], d / np.linalg.norm(d), [(u0, -half), (u1, -half), (u1, half), (u0, half)], capm, CLEAN)
            if under:
                cuts = sorted({0.0, L} | {float(np.clip(q[i], 0, L)) for h in hs for q in h.s for i in (0, 1) if q[2] <= y0 + 0.01})
                for u0, u1 in zip(cuts[:-1], cuts[1:]):
                    if u1 - u0 > 1e-3 and not any(q[0] <= (u0 + u1) / 2 <= q[1] and q[2] <= y0 + 0.01 for h in hs for q in h.s):
                        sk.face([P(u0, y0, -half), P(u1, y0, -half), P(u1, y0, half), P(u0, y0, half)], (0, -1, 0), [(u0, -half), (u1, -half), (u1, half), (u0, half)], reveal, CLEAN)
            for x, sg, yes in ((0.0, -1, ends[0]), (L, 1, ends[1])):
                if yes:
                    m = out
                    fn = self._uv(m, t, foot, False)[2]
                    q = [(-half, y0), (-half, head(x)), (half, head(x)), (half, y0)]
                    sk.face([P(x, y, v) for v, y in q], E * sg, [fn(v + half, y, half, (y0 + head(x)) / 2) for v, y in q], _plain(m), self._c(y0 + 1))
        # its place on the ground
        if y0 < 0.45 < y1:
            u = 0.0
            for h in sorted((h for h in holes if h.y < 0.6), key=lambda h: h.u):
                self._print(P, u, h.u - h.w / 2, t, e)
                u = h.u + h.w / 2
            self._print(P, u, L, t, e)

    def _print(self, P, u0, u1, t, e):
        if u1 - u0 > 0.05:
            c = P((u0 + u1) / 2, 0, 0)
            self.prints.append((c[0], c[2], u1 - u0, t, float(np.degrees(np.arctan2(-e[1], e[0])))))

    def room(self, x0, x1, z0, z1, y1, y0=-0.5, t=0.4, holes=None, sides='senw', **kw):
        """Four walls whose outer faces stand on the rectangle. holes: side -> openings, their place in x or z of the block."""
        holes = holes or {}
        h = t / 2
        own = kw.pop('own', {})
        way = dict(s=((x0, z0 + h), (x1, z0 + h), lambda q: q - x0), n=((x1, z1 - h), (x0, z1 - h), lambda q: x1 - q),
                   e=((x1 - h, z0 + t), (x1 - h, z1 - t), lambda q: q - z0 - t), w=((x0 + h, z1 - t), (x0 + h, z0 + t), lambda q: z1 - t - q))
        for s in sides:
            a, b, f = way[s]
            hs = [Hole(f(q.a[0]), *q.a[1:]) for q in holes.get(s, ())]
            closed = dict(ends=(True, True) if s in 'sn' else (False, False))
            if s in 'ew':          # where a wall is left out, the ones beside it run on to the corner
                a, b = list(a), list(b)
                lo, hi = ('n', 's') if s == 'w' else ('s', 'n')
                closed = dict(ends=(lo not in sides, hi not in sides))
            self.wall(a, b, y1, y0, t, holes=hs, **{**closed, **kw, **own.get(s, {})})

    # ------------------------------------------------ floors, boxes, stairs
    def slab(self, x0, x1, z0, z1, y, thick=0.25, mat='Terracotta', under=None, side=None, holes=(), grid=3.2, solid=True, far=True):
        """A floor whose top is at y. holes: (x0, x1, z0, z1)."""
        side = side or _solid(mat)
        for lod in (0, 1):
            if lod and not far:
                continue
            sk = (self.near if solid else self.seen) if lod == 0 else self.far
            X = {x0, x1} | {float(np.clip(v, x0, x1)) for h in holes for v in h[:2]}
            Z = {z0, z1} | {float(np.clip(v, z0, z1)) for h in holes for v in h[2:]}
            out = []
            for Q in (X, Z):
                Q = sorted(Q)
                full = [Q[0]]
                for p, q in zip(Q[:-1], Q[1:]):
                    m = max(1, int(np.ceil((q - p) / grid))) if lod == 0 and grid else 1
                    full += [p + (q - p) * i / m for i in range(1, m + 1)]
                out.append([v for i, v in enumerate(full) if i == 0 or v - full[i - 1] > 1e-3])
            X, Z = out
            gone = lambda x, z: any(h[0] < x < h[1] and h[2] < z < h[3] for h in holes) or not (x0 < x < x1 and z0 < z < z1)
            for i in range(len(X) - 1):
                for j in range(len(Z) - 1):
                    mx, mz = (X[i] + X[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2
                    if gone(mx, mz):
                        continue
                    q = [(X[i], Z[j]), (X[i + 1], Z[j]), (X[i + 1], Z[j + 1]), (X[i], Z[j + 1])]
                    if mat:
                        sk.face([(a, y, b) for a, b in q], (0, 1, 0), self._flat(mat, q, mx, mz), _plain(mat), CLEAN)
                    if under is not False:
                        u = under or mat
                        sk.face([(a, y - thick, b) for a, b in q], (0, -1, 0), self._flat(u, q, mx, mz), _plain(u), CLEAN)
                    for (p, r), d in zip(((q[0], q[1]), (q[1], q[2]), (q[2], q[3]), (q[3], q[0])), ((0, -1), (1, 0), (0, 1), (-1, 0))):
                        if gone(mx + d[0] * (X[i + 1] - X[i]) * 0.5 + d[0] * 0.01, mz + d[1] * (Z[j + 1] - Z[j]) * 0.5 + d[1] * 0.01):
                            l = np.hypot(r[0] - p[0], r[1] - p[1])
                            sk.face([(p[0], y - thick, p[1]), (r[0], y - thick, r[1]), (r[0], y, r[1]), (p[0], y, p[1])], (d[0], 0, d[1]), [(0, 0), (l, 0), (l, thick), (0, thick)], side, CLEAN)

    def _flat(self, mat, q, mx, mz):
        if isinstance(mat, Tile):
            return [(a / mat.w, b / mat.h) for a, b in q]
        if not isinstance(mat, Atlas):
            return [(a, b) for a, b in q]
        u0, v0, u1, v1 = mat.r
        return [(u0 + (u1 - u0) * (0 if a < mx else 1), v0 + (v1 - v0) * (0 if b < mz else 1)) for a, b in q]

    def box(self, c, size, yaw=0.0, mat='Lime', top=None, solid=True, far=True, r=None, **_):
        """A block; top: another material on its head."""
        for sk in ((self.near if solid else self.seen),) + ((self.far,) if far else ()):
            k = len(sk.f)
            sk.box(c, size, _plain(mat), yaw, CLEAN)
            if top:
                for i in range(k, len(sk.f)):
                    if sk.n[sk.f[i][0]][1] > 0.9:
                        sk.m[i] = M[top]
        if solid and c[1] - size[1] / 2 < 0.45 < c[1] + size[1] / 2:
            self.prints.append((c[0], c[2], size[0], size[2], yaw))

    def stairs(self, a, b, y0, y1, w=1.3, mat='Marble', side=None, low=None, rise=0.20, solid=True, riser=None):
        """Steps from a (x, z) at y0 up to b at y1; solid down to 'low'."""
        a, b = np.array(a, float), np.array(b, float)
        L = np.hypot(*(b - a))
        n = max(2, int(round((y1 - y0) / rise)))
        e = (b - a) / L
        r = np.array((e[1], -e[0])) * w / 2
        low = y0 - 0.4 if low is None else low
        side = side or mat
        riser = riser or mat
        P = lambda u, y, q: (a[0] + e[0] * u + r[0] * q, y, a[1] + e[1] * u + r[1] * q)
        E, R = np.array((e[0], 0, e[1])), np.array((r[0], 0, r[1])) / (w / 2)
        for lod, sk in ((0, self.near), (1, self.far)):
            m = n if lod == 0 else max(2, n // 3)
            run = L / m
            for i in range(m):
                y, yb = y0 + (y1 - y0) * (i + 1) / m, y0 + (y1 - y0) * i / m
                u0, u1 = run * i, run * (i + 1)
                sk.face([P(u0, y, -1), P(u0, y, 1), P(u1, y, 1), P(u1, y, -1)], (0, 1, 0), [(0, u0), (w, u0), (w, u1), (0, u1)], mat, CLEAN)
                sk.face([P(u0, yb, -1), P(u0, yb, 1), P(u0, y, 1), P(u0, y, -1)], -E, [(0, yb), (w, yb), (w, y), (0, y)], riser, CLEAN)
                bot = low if solid else max(low, yb - 0.35)
                for q in (-1, 1):
                    sk.face([P(u0, bot, q), P(u1, bot, q), P(u1, y, q), P(u0, y, q)], R * q, [(u0, bot), (u1, bot), (u1, y), (u0, y)], side, CLEAN)
                if not solid:
                    sk.face([P(u0, bot, -1), P(u0, bot, 1), P(u1, bot, 1), P(u1, bot, -1)], (0, -1, 0), [(0, u0), (w, u0), (w, u1), (0, u1)], side, CLEAN)
            end = low if solid else max(low, y1 - (y1 - y0) / m - 0.35)
            sk.face([P(L, end, -1), P(L, end, 1), P(L, y1, 1), P(L, y1, -1)], E, [(0, end), (w, end), (w, y1), (0, y1)], side, CLEAN)
        if solid:
            c = a + e * L / 2
            self.prints.append((c[0], c[1], w, L, float(np.degrees(np.arctan2(e[0], e[1])))))

    def gable(self, x0, x1, z0, z1, y, rise, axis='x', hip=False, mat='Lime', **_):
        """The body under a pitched roof (andalus.tiles lays the tiles on it)."""
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        hu, hv = ((x1 - x0) / 2, (z1 - z0) / 2) if axis == 'x' else ((z1 - z0) / 2, (x1 - x0) / 2)
        at = (lambda u, h, v: np.array((cx + u, h, cz + v))) if axis == 'x' else (lambda u, h, v: np.array((cx + v, h, cz + u)))
        w = max(0.0, hu - hv) if hip else hu
        g = rise / hv
        for sk in (self.near, self.far):
            for q in (-1, 1):
                nn = at(0, 1, q * g) - at(0, 0, 0)
                sk.face([at(-hu, y, q * hv), at(hu, y, q * hv), at(w, y + rise, 0), at(-w, y + rise, 0)], nn / np.linalg.norm(nn), [(0, 0), (2 * hu, 0), (hu + w, hv), (hu - w, hv)], mat, CLEAN)
                nn = at(q * (g if hip else 1), 1 if hip else 0, 0) - at(0, 0, 0)
                sk.face([at(q * hu, y, -hv), at(q * hu, y, hv), at(q * w, y + rise, 0)], nn / np.linalg.norm(nn), [(-hv, 0), (hv, 0), (0, rise)], mat, CLEAN)
            sk.face([at(-hu, y, -hv), at(hu, y, -hv), at(hu, y, hv), at(-hu, y, hv)], (0, -1, 0), [(0, 0), (2 * hu, 0), (2 * hu, 2 * hv), (0, 2 * hv)], mat, CLEAN)

    # ------------------------------------------------ as kit.Site
    def piece(self, near, far=None, collide=True):
        self.skins.append((near, near if far is None else far, collide))

    def hold(self, *_):
        pass

    def beam(self, c, size, yaw=0.0, mat='Wood', tilt=0.0, roll=0.0, uv=None, collide=False):
        self.trim.append((np.array(c, float), np.array(size, float), yaw, tilt, roll, mat, uv, collide))

    def prop(self, what, at, yaw=0.0, scale=1.0):
        self.props.append((what, np.array(at, float), yaw, scale))

    def mark(self, kind, at):
        self.marks.setdefault(kind, []).append(np.array(at, float))

    def to_world(self, p):
        return (turn(self.yaw) @ np.atleast_2d(p).T).T + self.at

    def fence_places(self):
        return [('fence', self.to_world(p)[0], [float(v) for v in size], (yaw + self.yaw) % 360) for p, size, yaw in self.fences]

    def broken_places(self):
        return [(k, self.to_world(p)[0], [float(v) for v in size], (yaw + self.yaw) % 360) for k, p, size, yaw in self.breaks]

    def rubble(self):
        return []

    def trims(self):
        out = []
        W = turn(self.yaw)
        for c, s, yaw, tilt, roll, mat, uv, collide in self.trim:
            b = box_mesh(s, uv)
            R = W @ turn(yaw) @ _rx(tilt) @ _rz(roll)
            p = (R @ b['p'].T).T + (W @ c) + self.at
            out.append(dict(p=p.astype(np.float32), n=(R @ b['n'].T).T.astype(np.float32), uv=b['uv'], c=np.tile(np.array([CLEAN], np.float32), (len(p), 1)), f=b['f'], m=np.full(len(b['f']), M[mat]), collide=collide))
        return out

    def out(self):
        """(solid near, seen near, far, pools), in the world."""
        W = turn(self.yaw)
        go = lambda m: {**m, 'p': ((W @ m['p'].T).T + self.at).astype(np.float32), 'n': (W @ m['n'].T).T.astype(np.float32)}
        solid = [self.near.out()] + [a for a, _, c in self.skins if c]
        seen = [self.seen.out()] + [a for a, _, c in self.skins if not c]
        far = [self.far.out()] + [b for _, b, _ in self.skins if b is not False]
        return [[go(m) for m in q if m is not None and len(m['f'])] for q in (solid, seen, far, self.pools)]

    def plan(self, res=0.25):
        """What stands on the ground, as a picture from above: (mask [x, z], corner, res, at, yaw)."""
        nx, nz = (int(np.ceil(v / res)) + 3 for v in self.size)
        o = np.array((-(nx - 1) * res / 2, -(nz - 1) * res / 2))
        X, Z = np.meshgrid(o[0] + np.arange(nx) * res, o[1] + np.arange(nz) * res, indexing='ij')
        mask = np.zeros((nx, nz), bool)
        for x, z, w, d, yaw in self.prints:
            c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
            u, v = (X - x) * c - (Z - z) * s, (X - x) * s + (Z - z) * c
            mask |= (np.abs(u) < max(w, res) / 2 + res * 0.3) & (np.abs(v) < max(d, res) / 2 + res * 0.3)
        return mask, o, res, self.at, self.yaw
