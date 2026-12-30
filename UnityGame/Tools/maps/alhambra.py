"""
What Al-Zahra is built of, in the manner of Granada and Cordoba at their height: white houses of the Albaicin round their
patios, slender arcades under carved plaster, horseshoe arches of red and cream, pools between myrtles, halls under coffered
ceilings, red walls with their towers. Nothing is broken and nothing is of mud. Built with crisp.Block; zahra.py puts it together.
"""
import numpy as np
from kit import M, turn
from crisp import Block, Hole, door, CLEAN
import andalus as A
from andalus import Skin, HORSE

FLOOR = 0.10


# ---------------------------------------------------------------- roofs
PER = 0.30


def slope(s, p0, p1, q0, q1, body='Lime', skirt=True):
    """Rows of round tiles on a plane between its upper edge p0-p1 and its eave q0-q1 (points of the block; the upper edge may be one point)."""
    p0, p1, q0, q1 = (np.asarray(v, float) for v in (p0, p1, q0, q1))
    e = q1 - q0
    L = np.linalg.norm(e)
    e /= L
    n = np.cross(e, (p0 + p1) / 2 - (q0 + q1) / 2)
    n /= np.linalg.norm(n)
    if n[1] < 0:
        n = -n
    up = np.cross(n, e)
    if up[1] < 0:
        up = -up
    U = lambda p: ((p - q0) @ e, (p - q0) @ up)
    (a, h), (b, _) = U(p0), U(p1)
    if a > b:
        a, b = b, a

    def high(u):
        return h if a <= u <= b else (h * u / a if u < a and a > 1e-6 else h * (L - u) / (L - b) if u > b and L - b > 1e-6 else (h if a <= u <= b else 0.0))
    near, far = Skin(), Skin()
    k = max(1, int(round(L / PER)))
    per = L / k
    us, hs = [], []
    for i in range(k):
        us += [per * i, per * (i + 0.24), per * (i + 0.62)]
        hs += [0.015, 0.095, 0.095]
    us.append(L)
    hs.append(0.015)
    rng = np.random.default_rng(s.seed + int(abs(q0[0] * 13 + q0[2] * 7) * 10))
    tone = CLEAN
    for j in range(len(us) - 1):
        if j % 3 == 0:
            tone = (0.0, float(np.clip(rng.normal(0.10, 0.10), 0, 0.42)), 1, float(np.clip(rng.normal(0.05, 0.05), 0, 0.2)))
        d0, d1 = high(us[j]), high(us[j + 1])
        if max(d0, d1) < 0.05:
            continue
        w = lambda u, d, up_: q0 + e * u + up * d + n * up_
        q = [w(us[j], 0, hs[j]), w(us[j + 1], 0, hs[j + 1]), w(us[j + 1], d1, hs[j + 1]), w(us[j], d0, hs[j])]
        m = np.cross(q[1] - q[0], up)
        m = m / np.linalg.norm(m)
        m = m if m[1] > 0 else -m
        near.face(q, m, [(us[j], 0), (us[j + 1], 0), (us[j + 1], d1), (us[j], d0)], 'RoofTiles', tone)
    corners = [(0, 0), (L, 0), (b, h), (a, h)]
    far.face([q0 + e * u + up * d + n * 0.06 for u, d in corners], n, corners, 'RoofTiles', (0, 0.10, 1, 0.05))
    if skirt:
        # the edge of the tiles, the boards under them
        for sk in (near, far):
            sk.face([q0 - n * 0.06, q1 - n * 0.06, q1 + n * 0.07, q0 + n * 0.07], -up, [(0, 0), (L, 0), (L, 0.12), (0, 0.12)], 'RoofTiles', (0, 0.3, 1, 0))
    A.give(s, near, far, collide=False)
    # what one walks on
    s.near.face([q0 + e * u + up * d + n * 0.03 for u, d in corners], n, corners, body, CLEAN)
    s.near.face([q0 + e * u + up * d - n * 0.06 for u, d in corners], -n, corners, 'Wood', CLEAN)


def ridges(s, pairs):
    near, far = Skin(), Skin()
    for p, q in pairs:
        if np.linalg.norm(np.subtract(p, q)) < 0.1:
            continue
        for sk in (near, far):
            A._ridge(sk, np.asarray(p, float) + (0, 0.07, 0), np.asarray(q, float) + (0, 0.07, 0), 0.13)
    A.give(s, near, far, collide=False)


def roof(s, x0, x1, z0, z1, y, kind='hip', pitch=0.42, over=0.5, axis=None, wall='Lime', rafters=True):
    """A tiled roof over a block whose walls end at y. kind: hip, gable, or the side it falls to when it has one slope: s n e w.
    Returns the height of its ridge."""
    a0, a1, b0, b1 = x0 - over, x1 + over, z0 - over, z1 + over
    if kind in 'senw' and len(kind) == 1:
        # (one slope: the wall it leans on is the opposite side: no eave there)
        fall = dict(s=(b1 - over) - b0, n=b1 - (b0 + over), w=(a1 - over) - a0, e=a1 - (a0 + over))[kind] * pitch
        lo, hi = y - over * pitch, y - over * pitch + fall
        if kind == 's':
            slope(s, (a0 + over * .5, hi, z1), (a1 - over * .5, hi, z1), (a0 + over * .5, lo, b0), (a1 - over * .5, lo, b0), wall)
        elif kind == 'n':
            slope(s, (a1 - over * .5, hi, z0), (a0 + over * .5, hi, z0), (a1 - over * .5, lo, b1), (a0 + over * .5, lo, b1), wall)
        elif kind == 'w':
            slope(s, (x1, hi, b1 - over * .5), (x1, hi, b0 + over * .5), (a0, lo, b1 - over * .5), (a0, lo, b0 + over * .5), wall)
        else:
            slope(s, (x0, hi, b0 + over * .5), (x0, hi, b1 - over * .5), (a1, lo, b0 + over * .5), (a1, lo, b1 - over * .5), wall)
        # the wall's triangles at its two ends
        for q in (0, 1):
            if kind in 'sn':
                u, n = (x0, x1)[q], (2 * q - 1, 0, 0)
                a, b = (z0, z1) if kind == 's' else (z1, z0)
                tri = [(u, y - .02, a), (u, y - .02, b), (u, hi - .02, b)]
                uv = [(a, 0), (b, 0), (b, hi - y)]
            else:
                u, n = (z0, z1)[q], (0, 0, 2 * q - 1)
                a, b = (x0, x1) if kind == 'w' else (x1, x0)
                tri = [(a, y - .02, u), (b, y - .02, u), (b, hi - .02, u)]
                uv = [(a, 0), (b, 0), (b, hi - y)]
            for sk in (s.near, s.far):
                sk.face(tri, n, uv, wall, CLEAN)
        return hi
    axis = axis or ('x' if x1 - x0 >= z1 - z0 else 'z')
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    half = ((b1 - b0) if axis == 'x' else (a1 - a0)) / 2
    lo = y - over * pitch
    hi = lo + half * pitch
    run = ((a1 - a0) if axis == 'x' else (b1 - b0)) / 2
    r = max(0.0, run - half) if kind == 'hip' else run - over * 0.6
    end = run if kind == 'hip' else r
    at = (lambda u, h, v: (cx + u, h, cz + v)) if axis == 'x' else (lambda u, h, v: (cx + v, h, cz + u))
    for q in (-1, 1):
        slope(s, at(-r, hi, 0), at(r, hi, 0), at(-end, lo, q * half), at(end, lo, q * half), wall)
    pairs = [(at(-r, hi, 0), at(r, hi, 0))]
    if kind == 'hip':
        for q in (-1, 1):
            slope(s, at(q * r, hi, 0), at(q * r, hi, 0), at(q * run, lo, -half), at(q * run, lo, half), wall)
            pairs += [(at(q * r, hi, 0), at(q * run, lo, k * half)) for k in (-1, 1)]
    else:
        # the wall's triangle under the gable
        w = (z1 - z0) / 2 if axis == 'x' else (x1 - x0) / 2
        for q in (-1, 1):
            u = q * ((x1 - x0) / 2 if axis == 'x' else (z1 - z0) / 2)
            nn = np.array(at(q, 0, 0)) - np.array(at(0, 0, 0))
            for sk in (s.near, s.far):
                sk.face([at(u, y - 0.02, -w), at(u, y - 0.02, w), at(u, y - 0.02 + w * pitch, 0)], nn, [(-w, 0), (w, 0), (0, w * pitch)], wall, CLEAN)
                sk.face([at(u - q * .3, y - 0.02, -w), at(u - q * .3, y - 0.02, w), at(u - q * .3, y - 0.02 + w * pitch, 0)], -nn, [(-w, 0), (w, 0), (0, w * pitch)], wall, CLEAN)
    ridges(s, pairs)
    if rafters:
        long_ = (x1 - x0, z1 - z0) if axis == 'x' else (z1 - z0, x1 - x0)
        yr = y - over * pitch * 0.5 - 0.10
        for q in (-1, 1):
            m = int(long_[0] / 0.7)
            for i in range(m):
                u = -long_[0] / 2 + long_[0] * (i + 0.5) / m
                p = at(u, yr, q * (long_[1] / 2 + over / 2 - 0.06))
                s.beam(p, (0.09, 0.11, over) if axis == 'x' else (over, 0.11, 0.09), 0, 'Wood')
    return hi


def terrace_roof(s, x0, x1, z0, z1, y, rail=0.95, gaps='', t=0.28, mat='Lime', floor='Terracotta', cope='Terracotta', holes=()):
    """A flat roof one goes about on: a tiled floor and a parapet. gaps: the sides left open."""
    s.slab(x0 + 0.1, x1 - 0.1, z0 + 0.1, z1 - 0.1, y, 0.28, floor, 'Lime', mat, holes=holes)
    if rail:
        for q, a, b in (('s', (x0, z0 + t / 2), (x1, z0 + t / 2)), ('n', (x1, z1 - t / 2), (x0, z1 - t / 2)), ('e', (x1 - t / 2, z0 + t), (x1 - t / 2, z1 - t)), ('w', (x0 + t / 2, z1 - t), (x0 + t / 2, z0 + t))):
            if q not in gaps:
                s.wall(a, b, y + rail, y - 0.05, t, mat, cap=cope, grid=0)


# ---------------------------------------------------------------- columns, arches
def slim(near, far, x, y, z, h, r=0.10, mat='Marble'):
    """A slender column of the Nasrids: rings at the neck, a drum and a square block of leaves for a capital. h: to the head of the block."""
    near.box((x, y + 0.05, z), (r * 3.2, 0.10, r * 3.2), 'Marble')
    near.lathe(x, z, [(r * 1.45, y + 0.10), (r * 1.5, y + 0.16), (r * 1.1, y + 0.21), (r * 1.0, y + 0.25), (r * 0.95, y + h - 0.60), (r * 1.25, y + h - 0.57), (r * 1.25, y + h - 0.53), (r * 1.0, y + h - 0.50), (r * 1.2, y + h - 0.46), (r * 1.05, y + h - 0.43), (r * 1.25, y + h - 0.36)], 8, mat)
    near.lathe(x, z, [(r * 1.25, y + h - 0.36), (r * 1.55, y + h - 0.24)], 8, 'Stucco')
    near.box((x, y + h - 0.16, z), (r * 3.5, 0.18, r * 3.5), 'Stucco')
    near.box((x, y + h - 0.035, z), (r * 4.1, 0.07, r * 4.1), 'Marble')
    if far is not None:
        far.lathe(x, z, [(r * 1.2, y), (r, y + h - 0.45), (r * 1.6, y + h - 0.2)], 4, mat)
        far.box((x, y + h - 0.12, z), (r * 3.6, 0.24, r * 3.6), 'Stucco')


def nasrid(s, a, b, bays, top, y=FLOOR, spring=2.45, t=0.36, pair=False, mat='Sebka', ends=True, r=0.10, kind='foil', high=0.18, frieze=0.42, post='Sebka'):
    """An arcade of the Nasrid palaces from a to b (x, z): columns, scalloped arches, carved plaster like lace over them.
    bays: how many, or their widths. Returns the middles of its bays (u from a)."""
    a, b = np.array(a, float), np.array(b, float)
    L = np.hypot(*(b - a))
    e = (b - a) / L
    if np.isscalar(bays):
        bays = [L / bays] * bays
    bays = np.array(bays, float) * L / np.sum(bays)
    at = np.concatenate([[0], np.cumsum(bays)])
    mids = (at[:-1] + at[1:]) / 2
    y0 = y + spring
    side = 0.62 if ends else 0.0
    holes = []
    for i, w in enumerate(bays):
        u0, u1 = at[i] + (side * 0.75 if i == 0 and ends else 0), at[i + 1] - (side * 0.75 if i == len(bays) - 1 and ends else 0)
        mids[i] = (u0 + u1) / 2
        gap = 0.46 if not pair else 0.50
        holes.append(Hole(mids[i], u1 - u0 - gap, y0, high, kind, fine=10, foils=max(5, int((u1 - u0) * 3) | 1), reveal='Stucco'))
    s.wall(a, b, top, y0, t, mat, holes=holes, reveal='Stucco', under=True, outs=[(top - frieze, top, 'Stucco')], inns=[(top - frieze, top, 'Stucco')], foot=y0, cap='Lime')
    near, far = Skin(), Skin()
    yaw = float(np.degrees(np.arctan2(-e[1], e[0])))
    n = np.array((e[1], -e[0]))
    for i, u in enumerate(at):
        p = a + e * u
        if i in (0, len(at) - 1) and ends:
            q = p + e * (0.23 if i == 0 else -0.23)
            s.box((q[0], (y + y0) / 2, q[1]), (0.46, spring, t + 0.04), yaw, 'Lime')
            for sk in (near, far):
                sk.box((q[0], y + 0.6, q[1]), (0.50, 1.2, t + 0.08), 'Zellige', yaw)
                sk.box((q[0], y0 - 0.10, q[1]), (0.54, 0.20, t + 0.10), 'Stucco', yaw)
            continue
        for d in ((-0.17, 0.17) if pair else (0.0,)):
            c = p + n * d
            slim(near, far, c[0], y, c[1], spring, r if not pair else r * 0.85)
            s.prints.append((c[0], c[1], 0.25, 0.25, 0.0))
        # a rib of carved plaster over each column
        for q in (-1, 1):
            c = p + n * q * (t / 2 + 0.02)
            near.box((c[0], (y0 + top - frieze) / 2, c[1]), (0.17, top - frieze - y0, 0.05), 'Stucco', yaw)
    for q in (-1, 1):
        c = a + e * L / 2 + n * q * (t / 2 + 0.03)
        for sk in (near, far):
            sk.box((c[0], top - frieze, c[1]), (L, 0.07, 0.07), 'Lime', yaw)
    A.give(s, near, far)
    return mids


def shoe(s, x, z, axis, w, spring, y=FLOOR, t=0.45, band=0.30, n=13, alfiz='Stucco', jamb=True, mats=('Almagra', 'Lime')):
    """The dress of a horseshoe opening (the hole itself: Hole(..., 'shoe') of the same w and h): stones red and cream, their frame."""
    R = HORSE * w
    yc = y + spring + np.sqrt(R * R - w * w / 4)
    at = A._frame(s, x, z, axis)
    near, far = Skin(), Skin()
    half = t / 2 + 0.045
    A._voussoirs(near, at, w, yc, half, band, 9.0, n, mats)
    A._voussoirs(far, at, w, yc, half, band, 9.0, max(7, n // 2 | 1), mats, soffit=False)
    yaw = 0 if axis == 'x' else 90
    Q = R + band
    for sk in (near, far):
        if jamb:
            for q in (-1, 1):
                sk.box(at(q * (w / 2 + 0.10), y + spring - 0.07, 0), (0.34, 0.16, t + 0.16), 'Marble', yaw)
        if alfiz:
            top, low = yc + Q + 0.10, y + spring - 0.05
            for q in (-1, 1):
                v = q * (t / 2 + 0.02)
                sk.box(at(0, top + 0.09, v), (2 * Q + 0.56, 0.18, 0.09), alfiz, yaw)
                for g in (-1, 1):
                    sk.box(at(g * (Q + 0.19), (top + low) / 2, v), (0.18, top - low, 0.08), alfiz, yaw)
    A.give(s, near, far)
    return yc + R


def caliphal(s, a, b, n, spring, top, t=0.5, y=FLOOR, mat='Lime', cw=0.46, band=0.36, r=0.17, frieze=True, ends=True):
    """The arches of Cordoba: horseshoes of red and cream stones on columns of pink and blue marble."""
    a, b = np.array(a, float), np.array(b, float)
    L = np.hypot(*(b - a))
    e = (b - a) / L
    axis = 'x' if abs(e[0]) > 0.5 else 'z'
    bay = L / n
    w = bay - cw
    y0 = y + spring
    crown = y0 + np.sqrt((HORSE * w) ** 2 - w * w / 4) + HORSE * w + band
    assert crown < top + 0.02, (s.name, 'arches higher than their wall', crown, top)
    hs = []
    for i in range(n):
        h = Hole(bay * (i + 0.5), w, y0, 0.0, 'shoe', fine=8)
        R = HORSE * w
        # (the horseshoe draws in under its middle: the wall over the columns follows it)
        hs.append(h)
    s.wall(a, b, top, y0, t, mat, holes=hs, under=True, outs=[(top - 0.4, top, 'Stucco')] if frieze else (), inns=[(top - 0.4, top, 'Stucco')] if frieze else (), foot=y0)
    near, far = Skin(), Skin()
    yaw = float(np.degrees(np.arctan2(-e[1], e[0])))
    yc = y0 + np.sqrt((HORSE * w) ** 2 - w * w / 4)
    for i in range(n):
        c = a + e * bay * (i + 0.5)
        at = A._frame(s, c[0], c[1], axis)
        A._voussoirs(near, at, w, yc, t / 2 + 0.045, band, bay / 2, 13, ('Almagra', 'Lime'))
        A._voussoirs(far, at, w, yc, t / 2 + 0.045, band, bay / 2, 7, ('Almagra', 'Lime'), soffit=False)
    for i in range(n + 1):
        c = a + e * bay * i
        if i in (0, n) and ends:
            c = c + e * (0.2 if i == 0 else -0.2)
            s.box((c[0], (y + y0) / 2, c[1]), (0.5, spring, t + 0.06), yaw, 'Lime')
            continue
        m = A.SHAFTS[i % 2]
        A.column(near, c[0], y, c[1], spring, r, m)
        A.column(far, c[0], y, c[1], spring, r, m, far=True)
        s.prints.append((c[0], c[1], 0.45, 0.45, 0.0))
    A.give(s, near, far)
    return w


# ---------------------------------------------------------------- water and green
def water(s, x0, x1, z0, z1, y, y1=None):
    A.water(s, x0, x1, z0, z1, y, y1)


def pool(s, x0, x1, z0, z1, y=0.0, rim=0.40, high=0.40, edge='Marble', deep=0.5):
    """A pool with a rim one can sit on, lined with glazed tiles; one can wade through it."""
    w, d, cx, cz = x1 - x0, z1 - z0, (x0 + x1) / 2, (z0 + z1) / 2
    for a, b, c, e in ((x0 - rim, x1 + rim, z0 - rim, z0), (x0 - rim, x1 + rim, z1, z1 + rim), (x0 - rim, x0, z0, z1), (x1, x1 + rim, z0, z1)):
        s.box(((a + b) / 2, y + high / 2 - 0.2, (c + e) / 2), (b - a, high + 0.4, e - c), mat='Zellige', top=edge)
    s.slab(x0, x1, z0, z1, y + high - deep, 0.1, 'Zellige', False)
    water(s, x0, x1, z0, z1, y + high - 0.12)


def runnel(s, a, b, y=0.0, w=0.5, rim=0.22, high=0.10):
    """A channel of water let into a walk."""
    along = abs(b[1] - a[1]) > abs(b[0] - a[0])
    x0, x1, z0, z1 = min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])
    if along:
        c = a[0]
        for q in (-1, 1):
            s.box((c + q * (w + rim) / 2, y + high / 2 - 0.15, (z0 + z1) / 2), (rim, high + 0.3, z1 - z0), mat='Marble')
        water(s, c - w / 2, c + w / 2, z0, z1, y + high - 0.06)
    else:
        c = a[1]
        for q in (-1, 1):
            s.box(((x0 + x1) / 2, y + high / 2 - 0.15, c + q * (w + rim) / 2), (x1 - x0, high + 0.3, rim), mat='Marble')
        water(s, x0, x1, c - w / 2, c + w / 2, y + high - 0.06)


def hedge(s, x0, x1, z0, z1, h=0.9, y=0.0):
    """Clipped myrtle: a body a little narrower at its head, sprigs standing out of it."""
    a = 0.07
    cx, cz, w, d = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
    for sk in (s.near, s.far):
        b = [(cx - w / 2, y - 0.1, cz - d / 2), (cx + w / 2, y - 0.1, cz - d / 2), (cx + w / 2, y - 0.1, cz + d / 2), (cx - w / 2, y - 0.1, cz + d / 2)]
        c = [(cx - w / 2 + a, y + h, cz - d / 2 + a), (cx + w / 2 - a, y + h, cz - d / 2 + a), (cx + w / 2 - a, y + h, cz + d / 2 - a), (cx - w / 2 + a, y + h, cz + d / 2 - a)]
        for i, nn in enumerate(((0, 0.1, -1), (1, 0.1, 0), (0, 0.1, 1), (-1, 0.1, 0))):
            j = (i + 1) % 4
            l = w if i % 2 == 0 else d
            sk.face([b[i], b[j], c[j], c[i]], np.array(nn, float), [(0, 0), (l, 0), (l, h), (0, h)], 'Hedge', CLEAN)
        sk.face(c, (0, 1, 0), [(p[0], p[2]) for p in c], 'Hedge', CLEAN)
    s.prints.append((cx, cz, w, d, 0.0))
    s.mark('hedge', (x0, y + h, z0))
    s.mark('hedge', (x1, y + h, z1))


def bed(s, x0, x1, z0, z1, y=0.0, high=0.9, w=0.55, gap=''):
    """A garden bed inside its clipped hedge; gap: sides with a way in at their middle."""
    for q, a, b, c, d in (('s', x0, x1, z0, z0 + w), ('n', x0, x1, z1 - w, z1), ('w', x0, x0 + w, z0 + w, z1 - w), ('e', x1 - w, x1, z0 + w, z1 - w)):
        if q in gap:
            if q in 'sn':
                m = (a + b) / 2
                hedge(s, a, m - 0.9, c, d, high, y)
                hedge(s, m + 0.9, b, c, d, high, y)
            else:
                m = (c + d) / 2
                hedge(s, a, b, c, m - 0.9, high, y)
                hedge(s, a, b, m + 0.9, d, high, y)
        else:
            hedge(s, a, b, c, d, high, y)
    s.mark('bed', (x0 + w, y, z0 + w))
    s.mark('bed', (x1 - w, y, z1 - w))


def jets(s, x, z, y, h=1.5, out=(0, 1), n=7):
    """A thin bow of water over a channel (seen only)."""
    sk = Skin()
    o = np.array((out[0], 0, out[1]), float)
    side = np.array((out[1], 0, -out[0]), float)
    p = [np.array((x, y, z)) + o * 1.7 * k / n + np.array((0, 4 * h * (k / n) * (1 - k / n), 0)) for k in range(n + 1)]
    for i in range(n):
        for d in (side, np.array((0, 1.0, 0))):
            sk.face([p[i] - d * 0.012, p[i] + d * 0.012, p[i + 1] + d * 0.012, p[i + 1] - d * 0.012], np.cross(p[i + 1] - p[i], d) / 0.3, [(0, 0), (1, 0), (1, 1), (0, 1)], 'Marble', CLEAN)
    A.give(s, sk, False, collide=False)


def blob(sk, c, r, mat, yaw=0.0, sides=10, rings=6, col=CLEAN):
    """An egg-shaped body."""
    R = turn(yaw)
    c, r = np.asarray(c, float), np.asarray(r, float)
    th = np.linspace(0, np.pi, rings + 1)
    ph = np.linspace(0, 2 * np.pi, sides + 1)
    pt = lambda t, p: np.array((np.sin(t) * np.sin(p), np.cos(t), np.sin(t) * np.cos(p)))
    for i in range(rings):
        for j in range(sides):
            q = [pt(th[i], ph[j]), pt(th[i], ph[j + 1]), pt(th[i + 1], ph[j + 1]), pt(th[i + 1], ph[j])]
            sk.face([R @ (v * r) + c for v in q], np.array([R @ (v / r) / np.linalg.norm(v / r) for v in q]), [(ph[j] * r[0], th[i] * r[1]), (ph[j + 1] * r[0], th[i] * r[1]), (ph[j + 1] * r[0], th[i + 1] * r[1]), (ph[j] * r[0], th[i + 1] * r[1])], mat, col)


def lion(sk, x, z, y, yaw, k=1.0):
    """One of the twelve lions of marble that carry the fountain, looking outwards."""
    R = turn(yaw)
    at = lambda a, b, c: R @ np.array((a, b, c)) * k + (x, y, z)
    blob(sk, at(0, 0.56, -0.06), np.array((0.19, 0.20, 0.42)) * k, 'Marble', yaw, 8, 5)
    blob(sk, at(0, 0.66, 0.24), np.array((0.21, 0.27, 0.20)) * k, 'Marble', yaw, 8, 5)
    blob(sk, at(0, 0.92, 0.36), np.array((0.15, 0.16, 0.19)) * k, 'Marble', yaw, 8, 5)
    sk.box(at(0, 0.88, 0.54), (0.13 * k, 0.12 * k, 0.12 * k), 'Marble', yaw)
    for a in (-0.12, 0.12):
        for c in (-0.32, 0.26):
            sk.box(at(a, 0.22, c), (0.10 * k, 0.48 * k, 0.12 * k), 'Marble', yaw)
        blob(sk, at(a * 0.95, 1.06, 0.30), np.array((0.045, 0.055, 0.03)) * k, 'Marble', yaw, 5, 3)


def dome(s, x, z, r, y, h, inside='Coffer', outside=None, sides=12, eye=False):
    """A vault seen from below (and from above where 'outside' is given)."""
    near, far = Skin(), Skin()
    t = np.linspace(0, np.pi / 2, 6)
    prof = [(max(0.02, r * np.cos(v)), y + h * np.sin(v)) for v in t]
    for sk, n in ((near, sides), (far, max(6, sides // 2))):
        a = np.arange(n + 1) * 2 * np.pi / n
        for i in range(len(prof) - 1):
            (r0, y0), (r1, y1) = prof[i], prof[i + 1]
            for k in range(n):
                q = [np.array((x + rr * np.sin(v), yy, z + rr * np.cos(v))) for rr, yy, v in ((r0, y0, a[k]), (r0, y0, a[k + 1]), (r1, y1, a[k + 1]), (r1, y1, a[k]))]
                m = np.array([(p - (x, y - h * 0.2, z)) for p in q])
                m /= np.linalg.norm(m, axis=1, keepdims=True)
                uv = [(a[k] * r * 0.8, y0), (a[k + 1] * r * 0.8, y0), (a[k + 1] * r * 0.8, y1), (a[k] * r * 0.8, y1)]
                if inside:
                    sk.face(q, -m, uv, inside, CLEAN)
                if outside:
                    sk.face([p + d * 0.18 for p, d in zip(q, m)], m, uv, outside, CLEAN)
    A.give(s, near, far)


def coffer(s, x0, x1, z0, z1, y, rise, mat='Coffer', rim=None):
    """A ceiling of star work like an upturned trough."""
    k = rise * 1.05
    ix0, ix1, iz0, iz1 = x0 + k, x1 - k, z0 + k, z1 - k
    for sk in (s.seen, s.far):
        sk.face([(ix0, y + rise, iz0), (ix1, y + rise, iz0), (ix1, y + rise, iz1), (ix0, y + rise, iz1)], (0, -1, 0), [(ix0, iz0), (ix1, iz0), (ix1, iz1), (ix0, iz1)], mat, CLEAN)
        for p, q, pi, qi, n in (((x0, z0), (x1, z0), (ix0, iz0), (ix1, iz0), (0, -1, 1)), ((x1, z1), (x0, z1), (ix1, iz1), (ix0, iz1), (0, -1, -1)), ((x0, z1), (x0, z0), (ix0, iz1), (ix0, iz0), (1, -1, 0)), ((x1, z0), (x1, z1), (ix1, iz0), (ix1, iz1), (-1, -1, 0))):
            f = (lambda v: v[0]) if n[0] == 0 else (lambda v: v[1])
            l = np.hypot(k, rise)
            sk.face([(p[0], y, p[1]), (q[0], y, q[1]), (qi[0], y + rise, qi[1]), (pi[0], y + rise, pi[1])], np.array(n) / 1.414, [(f(p), 0), (f(q), 0), (f(qi), l), (f(pi), l)], mat, CLEAN)


def merlons(s, a, b, y, mat='Tapia', every=1.6, t=0.5, w=0.85):
    """The teeth of a wall: blocks with pointed caps."""
    a, b = np.array(a, float), np.array(b, float)
    L = np.hypot(*(b - a))
    n = max(1, int(round(L / every)))
    yaw = float(np.degrees(np.arctan2(-(b - a)[1], (b - a)[0])))
    near, far = Skin(), Skin()
    R = turn(yaw)
    for i in range(n):
        c = a + (b - a) * (i + 0.5) / n
        for sk in (near, far):
            sk.box((c[0], y + 0.40, c[1]), (w, 0.80, t), mat, yaw)
            base = [np.array((q[0] * (w / 2 + 0.05), 0.80, q[1] * (t / 2 + 0.05))) for q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            tip = np.array((0, 1.12, 0))
            for k in range(4):
                p, q = base[k], base[(k + 1) % 4]
                nn = np.cross(q - p, tip - p)
                nn = nn / np.linalg.norm(nn)
                nn = nn if nn[1] > 0 else -nn
                sk.face([R @ v + (c[0], y, c[1]) for v in (p, q, tip)], R @ nn, [(0, 0), (w, 0), (w / 2, 0.4)], mat, (0, 0.12, 1, 0))
    A.give(s, near, far)


# ---------------------------------------------------------------- doors, windows
def leaves(s, x, z, axis, w, h, y=FLOOR, open_=95, side=1, t=0.45, mat='DoorPalace'):
    """The two leaves of a door, standing open into the room (side: +1 towards +z or +x)."""
    yaw0 = 0 if axis == 'x' else -90
    for q in (-1, 1):
        a = np.radians(open_)
        dx, dz = -q * np.cos(a) * w / 4, np.sin(a) * w / 4 * side
        px, pz = q * w / 2 + dx, side * (t / 2) + dz
        c = (x + px, y + h / 2, z + pz) if axis == 'x' else (x + pz, y + h / 2, z + px)
        turn_ = np.degrees(np.arctan2(dz, dx))
        yaw = -turn_ if axis == 'x' else turn_ - 90
        s.beam(c, (w / 2, h, 0.055), yaw, mat, uv='full', collide=False)


def closed(s, x, z, axis, w, h, y=FLOOR, out=-1, t=0.45, mat='DoorPalace'):
    """A shut door in a shallow niche of the wall (nothing is cut)."""
    at = A._frame(s, x, z, axis)
    c = at(0, y + h / 2, out * (t / 2 + 0.03))
    s.beam(c, (w, h, 0.06), 0 if axis == 'x' else 90, mat, uv='full')
    for q in (-1, 1):
        s.beam(at(q * (w / 2 + 0.07), y + h / 2, out * (t / 2 + 0.05)), (0.14, h, 0.12), 0 if axis == 'x' else 90, 'Wood')
    s.beam(at(0, y + h + 0.08, out * (t / 2 + 0.05)), (w + 0.34, 0.16, 0.14), 0 if axis == 'x' else 90, 'Wood')


def grille(s, x, z, axis, w, h, y, out=-1, t=0.45, kind='iron', sill=True, shutters=None):
    """What closes a window: an iron basket, a wooden lattice; its sill, its shutters folded back on the wall."""
    at = A._frame(s, x, z, axis)
    yaw = 0 if axis == 'x' else 90
    f = out * (t / 2)
    if kind == 'iron':
        g = f + out * 0.10
        n = max(3, int(w / 0.17))
        for i in range(n + 1):
            s.beam(at(-w / 2 - 0.04 + (w + 0.08) * i / n, y + h / 2, g), (0.022, h + 0.10, 0.022), yaw, 'Iron')
        for k in (0.0, 0.5, 1.0):
            s.beam(at(0, y - 0.03 + (h + 0.06) * k, g), (w + 0.12, 0.035, 0.03), yaw, 'Iron')
    elif kind == 'lattice':
        n = max(4, int(w / 0.14))
        for i in range(1, n):
            s.beam(at(-w / 2 + w * i / n, y + h / 2, f - out * 0.10), (0.03, h, 0.03), yaw, 'Wood')
        m = max(4, int(h / 0.14))
        for i in range(1, m):
            s.beam(at(0, y + h * i / m, f - out * 0.10), (w, 0.03, 0.035), yaw, 'Wood')
    if sill:
        s.beam(at(0, y - 0.04, f + out * 0.05), (w + 0.26, 0.08, 0.16), yaw, 'Terracotta')
    if shutters:
        for q in (-1, 1):
            s.beam(at(q * (w * 0.75 + 0.03), y + h / 2, f + out * 0.03), (w / 2, h, 0.045), yaw, shutters, uv='full')


def balcony(s, x, z, axis, y, w=2.4, deep=0.85, out=-1, t=0.45, roofed=False, mat='Wood'):
    """A small wooden balcony before an upper door."""
    at = A._frame(s, x, z, axis)
    yaw = 0 if axis == 'x' else 90
    f = out * (t / 2)
    size = lambda u, h, v: (u, h, v)
    s.beam(at(0, y - 0.05, f + out * deep / 2), size(w, 0.10, deep), yaw, mat, collide=True)
    for q in np.linspace(-w / 2 + 0.12, w / 2 - 0.12, max(2, int(w / 0.8) + 1)):
        s.beam(at(q, y - 0.20, f + out * deep * 0.45), size(0.11, 0.18, deep * 0.9), yaw, mat)
    n = int(w / 0.16)
    for i in range(n + 1):
        s.beam(at(-w / 2 + 0.03 + (w - 0.06) * i / n, y + 0.45, f + out * (deep - 0.04)), size(0.035, 0.88, 0.035), yaw, mat)
    for q in (-1, 1):
        for k in range(1, 4):
            s.beam(at(q * (w / 2 - 0.03), y + 0.45, f + out * deep * k / 4), size(0.035, 0.88, 0.035), yaw, mat)
        s.beam(at(q * (w / 2 - 0.03), y + 0.92, f + out * deep / 2), size(0.07, 0.07, deep), yaw, mat, collide=True)
        if roofed:
            s.beam(at(q * (w / 2 - 0.05), y + 1.15, f + out * (deep - 0.05)), size(0.08, 2.3, 0.08), yaw, mat)
    s.beam(at(0, y + 0.92, f + out * (deep - 0.04)), size(w, 0.07, 0.07), yaw, mat, collide=True)
    if roofed:
        kind = {('x', -1): 's', ('x', 1): 'n', ('z', -1): 'w', ('z', 1): 'e'}[(axis, out)]
        lo, hi = sorted((f, f + out * (deep + 0.1)))
        b = (x - w / 2, x + w / 2, z + lo, z + hi) if axis == 'x' else (x + lo, x + hi, z - w / 2, z + w / 2)
        roof(s, *b, y + 2.32, kind, 0.35, 0.18, wall='Wood')


def flowers(s, x, z, y, n=1, axis='x', gap=0.5, kind='pot'):
    """Pots with geraniums (the plants grow in zahra.grow at the marks)."""
    for i in range(n):
        d = (i - (n - 1) / 2) * gap
        p = (x + d, y, z) if axis == 'x' else (x, y, z + d)
        sk = Skin()
        k = 0.9 + 0.25 * ((i * 7 + int(x * 3)) % 3) / 2
        sk.lathe(p[0], p[2], [(0.0, y), (0.10 * k, y), (0.15 * k, y + 0.20 * k), (0.17 * k, y + 0.21 * k), (0.17 * k, y + 0.26 * k), (0.13 * k, y + 0.26 * k), (0.12 * k, y + 0.20 * k)], 8, 'Terracotta')
        A.give(s, sk, False, collide=False)
        s.mark('pot', (p[0], y + 0.24 * k, p[2]))


def planter(s, x0, x1, z0, z1, y=0.0, h=0.62, mat='Lime'):
    """A walled bed of flowers: good cover."""
    s.box(((x0 + x1) / 2, y + h / 2 - 0.1, (z0 + z1) / 2), (x1 - x0, h + 0.2, z1 - z0), mat=mat, top='Terracotta')
    s.mark('planter', (x0 + 0.15, y + h, z0 + 0.15))
    s.mark('planter', (x1 - 0.15, y + h, z1 - 0.15))


def bench(s, x, z, axis='x', w=2.2, y=0.0):
    a = (w, 0.46, 0.55) if axis == 'x' else (0.55, 0.46, w)
    s.box((x, y + 0.23, z), a, mat='Zellige', top='Marble')


def awning(s, x0, x1, z, y, out=-1, deep=1.8, mat='Awning', axis='x'):
    """A striped cloth over a stall."""
    at = A._frame(s, 0.0, z, 'x') if axis == 'x' else None
    c = (x0 + x1) / 2
    if axis == 'x':
        s.beam((c, y - 0.26, z + out * deep / 2), (x1 - x0, 0.03, deep * 1.04), 0, mat, tilt=out * 16.0, uv='full')
        for u in (x0 + 0.06, x1 - 0.06):
            s.beam((u, (y - 0.5) / 2, z + out * (deep - 0.08)), (0.06, y - 0.5, 0.06), 0, 'Wood')
    else:
        s.beam((z + out * deep / 2, y - 0.26, c), (deep * 1.04, 0.03, x1 - x0), 0, mat, roll=-out * 16.0, uv='full')
        for u in (x0 + 0.06, x1 - 0.06):
            s.beam((z + out * (deep - 0.08), (y - 0.5) / 2, u), (0.06, y - 0.5, 0.06), 0, 'Wood')


def pergola(s, x0, x1, z0, z1, y, h=2.35):
    """Beams on white pillars with vines over them."""
    nx, nz = max(2, int((x1 - x0) / 2.6) + 1), max(2, int((z1 - z0) / 2.6) + 1)
    for i in range(nx):
        for q in (z0 + 0.15, z1 - 0.15):
            u = x0 + 0.15 + (x1 - x0 - 0.3) * i / (nx - 1)
            s.box((u, y + h / 2, q), (0.24, h, 0.24), mat='Lime')
    for q in (z0 + 0.15, z1 - 0.15):
        s.beam(((x0 + x1) / 2, y + h + 0.07, q), (x1 - x0 + 0.3, 0.14, 0.12), 0, 'Wood')
    m = int((x1 - x0) / 0.55)
    for i in range(m + 1):
        s.beam((x0 + 0.1 + (x1 - x0 - 0.2) * i / m, y + h + 0.18, (z0 + z1) / 2), (0.08, 0.10, z1 - z0 + 0.5), 0, 'Wood')
    s.mark('vine', (x0, y + h + 0.2, z0))
    s.mark('vine', (x1, y + h + 0.2, z1))


# ---------------------------------------------------------------- the white houses
WASH = ('AzulBlue', 'Almagra', 'Ochre', None, None)
SHUT = ('DoorGreen', 'DoorBlue', None)


def front(s, x0, x1, z, axis, out, floors, seed, wash=None, t=0.42, base=FLOOR, skip=(), low=True):
    """Windows, balconies and flowers of a house's outer wall: returns the openings for the wall, and hangs what closes them."""
    r = np.random.default_rng(seed)
    n = max(1, int((x1 - x0) / 2.9))
    holes = []
    shut = SHUT[seed % 3]
    for f in range(floors):
        y = base + 3.2 * f
        for i in range(n):
            u = x0 + (x1 - x0) * (i + 0.5) / n
            if any(abs(u - k) < 1.5 for k in skip) and f == 0:
                continue
            at = (u, z) if axis == 'x' else (z, u)
            if f == 0:
                if not low or r.random() < 0.35:
                    continue
                w, h, yy = 0.85, 1.05, y + 1.05
                holes.append(Hole(u, w, yy, h))
                grille(s, *at, axis, w, h, yy, out, t, 'iron')
            elif r.random() < 0.42 and (x1 - x0) > 4:
                w, h, yy = 1.0, 2.1, y
                holes.append(Hole(u, w, yy, h))
                balcony(s, *at, axis, y - 0.02, 1.9 + 0.7 * r.random(), 0.75, out, t, roofed=r.random() < 0.4)
                o = out * (t / 2 + 0.55)
                flowers(s, *((u - 0.5, z + o) if axis == 'x' else (z + o, u - 0.5)), y + 0.02, 1)
            else:
                w, h, yy = 0.95, 1.15, y + 0.85
                kind = 'round' if r.random() < 0.3 else 'rect'
                holes.append(Hole(u, w, yy, h, kind))
                grille(s, *at, axis, w, h, yy, out, t, 'lattice' if r.random() < 0.3 else 'none', shutters=shut if kind == 'rect' else None)
                if r.random() < 0.6:
                    o = out * (t / 2 + 0.09)
                    flowers(s, *((u, z + o) if axis == 'x' else (z + o, u)), yy + 0.0, 2, axis, 0.4)
    return holes


def house(s, w, d, seed, doors='s', upper=True, tower=False, back='rooms', wash=None, patio=True, kind='hip', vary=0):
    """A house of the Albaicin round its patio: a wing to the street (z -d/2) of one or two floors, a gallery, a wing behind; stairs
    from the patio to the upper floor and out on the flat roof of the back wing. doors: the sides with a way in."""
    X, Z, t = w / 2, d / 2, 0.42
    F, H = FLOOR, 3.2
    wing = 4.4
    r = np.random.default_rng(seed)
    wash = WASH[seed % 5] if wash is None else wash
    outs = [(-0.6, 0.85, wash)] if wash else ()
    fl = 2 if upper else 1
    top = F + H * fl
    zi = -Z + wing
    kw = dict(t=t, out='Lime', inn='Lime', outs=outs)
    # the street wing
    way = X * (0.35 if seed % 2 else -0.35)
    hs = front(s, -X + 0.4, X - 0.4, -Z + t / 2, 'x', -1, fl, seed, skip=[way] if 's' in doors else [], t=t)
    if 's' in doors:
        hs.append(Hole(way, 1.5, F, 1.75, 'shoe' if seed % 3 == 0 else 'round', fine=7))
        if seed % 3 == 0:
            shoe(s, way, -Z + t / 2, 'x', 1.5, 1.75, F, t, 0.22, 11, alfiz=None)
        else:
            _frame(s, way, -Z + t / 2, 'x', 1.5, 1.75, t, -1)
        leaves(s, way, -Z + t / 2, 'x', 1.4, 2.1, F, 100, 1, t)
    we = lambda q: front(s, -Z + 0.5, zi - 0.4, q * (X - t / 2), 'z', q, fl, seed + 5 + q, t=t, low=False)
    iw = [Hole(-X * 0.62, 1.3, F, 1.8, 'round'), Hole(X * 0.62, 1.3, F, 1.8, 'round'), Hole(way, 1.5, F, 1.8, 'round')] if abs(way) < X * 0.5 else [Hole(-X * 0.4, 1.4, F, 1.8, 'round'), Hole(X * 0.4, 1.4, F, 1.8, 'round')]
    iw = [h for i, h in enumerate(iw) if all(abs(h.a[0] - g.a[0]) > 1.75 for g in iw[:i])]
    gal = 1.35                                    # the gallery of the upper floor along the wing, on the patio side
    if upper:
        iw += [Hole(-X * 0.5, 1.2, F + H, 2.1), Hole(X * 0.5, 1.2, F + H, 2.1)]
    s.room(-X, X, -Z, zi, top + 0.02, holes=dict(s=hs, n=iw, e=we(1), w=we(-1)), **kw, own=dict(n=dict(outs=[(-0.6, 1.1, 'Zellige')], out='Lime')))
    s.slab(-X + 0.1, X - 0.1, -Z + 0.1, zi - 0.1, F, 0.3, 'Terracotta', False)
    if upper:
        s.slab(-X + t, X - t, -Z + t, zi - t, F + H, 0.24, 'Terracotta', 'Wood')
        s.slab(-X + t, X - t, zi, zi + gal, F + H, 0.18, 'Wood', 'Wood')
        for u in np.linspace(-X + t + 0.15, X - t - 0.15, max(3, int(w / 2.8) + 1)):
            s.box((u, F + (H - 0.2) / 2, zi + gal - 0.12), (0.16, H - 0.2, 0.16), mat='Wood')
            s.beam((u, F + H + 1.05, zi + gal - 0.10), (0.12, 2.1, 0.12), 0, 'Wood', collide=True)
        s.beam((0, F + H + 2.12, zi + gal - 0.10), (w - 2 * t, 0.14, 0.14), 0, 'Wood')
    roof(s, -X, X, -Z, zi + (gal if upper else 0), top, kind, 0.40, 0.45, 'x')
    if upper:
        s.wall((-X + t / 2, zi + gal), (-X + t / 2, zi), top, F + H - 0.2, t, 'Lime', grid=0)
        s.wall((X - t / 2, zi), (X - t / 2, zi + gal), top, F + H - 0.2, t, 'Lime', grid=0)
    s.slab(-X + t, X - t, -Z + t, zi - t, top + 0.0, 0.16, 'Wood', 'Wood', solid=False)
    # the back wing: rooms under a flat roof, or a garden
    zb = Z - wing + 0.6
    yb = F + 3.0
    side_w = [door(-Z + d * 0.5 + 0.4, 1.4, 2.2, F, 'rect')] if 'w' in doors else []
    side_e = [door(-Z + d * 0.5 + 0.4, 1.4, 2.2, F, 'rect')] if 'e' in doors else []
    for q, hh in ((-1, side_w), (1, side_e)):
        x = q * (X - t / 2)
        a, b = ((x, zb), (x, zi)) if q < 0 else ((x, zi), (x, zb))
        f = (lambda v: zb - v) if q < 0 else (lambda v: v - zi)
        s.wall(a, b, F + 3.0 if back == 'rooms' else 2.7, holes=[Hole(f(h.a[0]), *h.a[1:]) for h in hh], cap='Terracotta', **kw)
        if hh:
            _lintel(s, x, hh[0].a[0], 'z', 1.4, 2.2, t)
    if back == 'rooms':
        bh = [Hole(-X * 0.45, 1.5, F, 1.7, 'round'), Hole(X * 0.45, 1.5, F, 1.7, 'round')]
        nh = front(s, -X + 0.5, X - 0.5, Z - t / 2, 'x', 1, 1, seed + 9, skip=[X * 0.5] if 'n' in doors else [], t=t)
        if 'n' in doors:
            nh.append(door(X * 0.5, 1.4, 2.2, F))
            _lintel(s, X * 0.5, Z - t / 2, 'x', 1.4, 2.2, t)
        s.room(-X, X, zb, Z, yb, holes=dict(s=bh, n=nh), **kw, own=dict(s=dict(outs=[(-0.6, 1.1, 'Zellige')])))
        s.slab(-X + 0.1, X - 0.1, zb + 0.1, Z - 0.1, F, 0.3, 'Terracotta', False)
        terrace_roof(s, -X, X, zb, Z, yb + 0.05, 0.9, 's', holes=())
        s.wall((-X, zb + 0.14), (X - 1.55, zb + 0.14), yb + 0.95, yb, 0.28, 'Lime', cap='Terracotta', grid=0)
        # up: a stair along the east wall of the patio to the roof of the back wing
        s.stairs((X - t - 0.62, zi + (gal if upper else 0) + 0.5), (X - t - 0.62, zb + 0.05), F, yb + 0.05, 1.2, 'Terracotta', 'Lime', riser='Zellige', rise=0.24 if zb - zi > 4 else 0.3)
        if upper and vary % 2 == 0:
            # from the roof along a wooden bridge to the gallery of the upper floor
            x = -X + t + 0.65
            n = 4
            s.stairs((x, zi + gal + 0.9), (x, zi + gal - 0.05), yb + 0.05 - 0.0, F + H, 1.1, 'Wood', solid=False, rise=0.1)
            s.slab(x - 0.55, x + 0.55, zi + gal + 0.9, zb + 0.2, yb + 0.05, 0.14, 'Wood')
            s.beam((x + 0.55, yb + 0.95, (zi + gal + zb) / 2 + 0.5), (0.06, 0.06, zb - zi - gal - 0.8), 0, 'Wood', collide=True)
        if vary % 3 == 0:
            pergola(s, -X + 0.6, X - 2.4, zb + 1.0, Z - 0.6, yb + 0.05)
        for i in range(3):
            flowers(s, -X * 0.7 + i * 0.6, zb + 0.55, yb + 0.05)
    else:
        nh = [door(0.0, 1.5, 1.75, F, 'round')] if 'n' in doors else []
        s.wall((X, Z - t / 2), (-X, Z - t / 2), 2.7, holes=[Hole(X - h.a[0], *h.a[1:]) for h in nh], cap='Terracotta', **kw)
        for q in (-1, 1):
            a, b = ((-X + t / 2, Z - t), (-X + t / 2, zb)) if q < 0 else ((X - t / 2, zb), (X - t / 2, Z - t))
            s.wall(a, b, 2.7, cap='Terracotta', ends=(False, False), **kw)
        pergola(s, -X + 0.9, X * 0.2, zb - 0.4, Z - 0.8, F)
        planter(s, X * 0.35, X - 0.9, Z - 1.5, Z - 0.8)
    # the patio: pebbles, a basin, pots
    s.slab(-X + t, X - t, zi, zb if back == 'rooms' else Z - t, F - 0.03, 0.2, 'Pebbles', False)
    mz = (zi + (gal if upper else 0) + zb) / 2 if back == 'rooms' else zb - 1.6
    if zb - zi > 3.4:
        A.basin(s, -0.6, mz + 0.2, 0.62, F - 0.05, 0.55)
        s.prints.append((-0.6, mz + 0.2, 1.8, 1.8, 0))
    for i in range(4):
        flowers(s, -X + t + 0.35, zi + gal + 0.7 + i * 0.55, F, 1)
    s.mark('climb', (-X + t + 0.05, F + 1.4, (zi + zb) / 2))
    if tower:
        # the mirador: a room of arches over the corner of the street wing
        q = -1 if way > 0 else 1
        x0, x1 = sorted((q * X, q * (X - 3.9)))
        y0, y1 = top - 0.1, top + 3.0
        hh = lambda c: [Hole(c - 0.75, 1.0, top + 0.75, 1.0, 'round'), Hole(c + 0.75, 1.0, top + 0.75, 1.0, 'round')]
        c, cz = (x0 + x1) / 2, -Z + 1.95
        s.room(x0, x1, -Z, -Z + 3.9, y1, y0, 0.34, holes=dict(s=hh(c), n=hh(c), e=hh(cz), w=hh(cz)), out='Lime', outs=[(y1 - 0.3, y1, 'Sebka')])
        s.slab(x0 + 0.1, x1 - 0.1, -Z + 0.1, -Z + 3.8, top + 0.02, 0.1, 'Terracotta')
        roof(s, x0, x1, -Z, -Z + 3.9, y1, 'hip', 0.5, 0.45)


def _lintel(s, x, z, axis, w, h, t):
    """A plain door: a beam over it, a leaf standing open."""
    at = A._frame(s, x, z, axis)
    yaw = 0 if axis == 'x' else 90
    s.beam(at(0, FLOOR + h + 0.09, 0), (w + 0.5, 0.18, t + 0.06), yaw, 'Wood')


def _frame(s, x, z, axis, w, spring, t, out, mat='CityBrickRed', y=FLOOR):
    """A ring of bricks round a door's head."""
    at = A._frame(s, x, z, axis)
    near, far = Skin(), Skin()
    f = out * (t / 2)
    for sk, n in ((near, 13), (far, 7)):
        a = np.linspace(-np.pi / 2, np.pi / 2, n + 1)
        for i in range(n):
            q = [at(rr * np.sin(k), y + spring + rr * np.cos(k), f + out * 0.05) for rr, k in ((w / 2, a[i]), (w / 2 + 0.26, a[i]), (w / 2 + 0.26, a[i + 1]), (w / 2, a[i + 1]))]
            sk.face(q, at(0, 0, out) - at(0, 0, 0), [(0, 0), (0.26, 0), (0.26, 0.3), (0, 0.3)], 'Terracotta', (0, 0.1 * (i % 2), 1, 0))
            for rr, sg in ((w / 2, -1), (w / 2 + 0.26, 1)):
                m = (a[i] + a[i + 1]) / 2
                nn = (at(np.sin(m), np.cos(m), 0) - at(0, 0, 0)) * sg
                sk.face([at(rr * np.sin(k), y + spring + rr * np.cos(k), f + out * v) for k, v in ((a[i], 0), (a[i + 1], 0), (a[i + 1], 0.05), (a[i], 0.05))], nn, [(0, 0), (0.3, 0), (0.3, 0.05), (0, 0.05)], 'Terracotta', CLEAN)
        for q in (-1, 1):
            sk.box(at(q * (w / 2 + 0.13), y + spring / 2, f + out * 0.025), (0.26, spring, 0.05), 'Terracotta', 0 if axis == 'x' else 90)
    A.give(s, near, far)
