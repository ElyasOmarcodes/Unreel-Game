"""
The great buildings of Al-Zahra, whole and at their height: the caliph's palace with its court of myrtles and the tower of the throne,
the court of the lions, the rich hall of red and cream arches, the garden palace with its long water, the tower over the pool,
the merchants' court, the silk market, the bath, the fortress, the walls of the city. Built from alhambra.py.
"""
import numpy as np
from kit import M
from crisp import Block, Hole, door, CLEAN
import andalus as A
from andalus import Skin
import alhambra as H
from alhambra import FLOOR, roof, terrace_roof, nasrid, caliphal, shoe, pool, runnel, hedge, bed, water, slim, dome, coffer, merlons, leaves, grille, balcony, flowers, planter, bench, awning, pergola, jets, lion

RED = dict(out='Tapia')


def twin(s, x, z, axis, y, t, w=0.62, h=1.05, gap=0.16, dress=True):
    """A window of two arches on a slender column, in its frame of carved plaster. Returns the holes (for the wall)."""
    u = x if axis == 'x' else z
    hs = [Hole(u + q * (w + gap) / 2, w, y, h, 'foil', fine=6, foils=5, reveal='Stucco') for q in (-1, 1)]
    if dress:
        sk = Skin()
        slim(sk, None, x, y - 0.02, z, h + 0.02, 0.055)
        at = A._frame(s, x, z, axis)
        yaw = 0 if axis == 'x' else 90
        W = 2 * w + gap
        for q in (-1, 1):
            v = q * (t / 2 + 0.02)
            for k in (-1, 1):
                sk.box(at(k * (W / 2 + 0.12), y + 0.72 * h, v), (0.14, h * 1.7, 0.06), 'Stucco', yaw)
            sk.box(at(0, y + h * 1.62, v), (W + 0.38, 0.16, 0.06), 'Stucco', yaw)
            sk.box(at(0, y - 0.06, v), (W + 0.38, 0.12, 0.10), 'Marble', yaw)
        A.give(s, sk, False)
    return hs


def big_shoe(s, x, z, axis, w, spring, t, y=FLOOR, band=0.42, **kw):
    """The hole of a great gate and its dress."""
    shoe(s, x, z, axis, w, spring, y, t, band, 17, **kw)
    return Hole(x if axis == 'x' else z, w, y, spring, 'shoe', fine=10)


def dado(s, a, b, out, h=1.2, y=FLOOR, mat='Zellige'):
    """A band of glazed tiles standing a finger's breadth before a wall."""
    a, b = np.array(a, float), np.array(b, float)
    c, L = (a + b) / 2, np.hypot(*(b - a))
    yaw = float(np.degrees(np.arctan2(-(b - a)[1], (b - a)[0])))
    s.box((c[0] + out[0] * 0.02, y + h / 2, c[1] + out[1] * 0.02), (L, h, 0.05), yaw, mat)
    s.box((c[0] + out[0] * 0.03, y + h + 0.04, c[1] + out[1] * 0.03), (L, 0.09, 0.08), yaw, 'Stucco')


def throne(s, x, z, y, yaw=180):
    """The caliph's seat: steps of marble, a back of gold, cushions of silk."""
    s.box((x, y + 0.12, z), (4.4, 0.24, 2.6), mat='Marble')
    s.box((x, y + 0.33, z + 0.25), (3.2, 0.20, 1.9), mat='Zellige', top='Marble')
    b = y + 0.43
    s.box((x, b + 0.25, z + 0.35), (1.7, 0.50, 0.95), mat='Gold', top='Silk')
    s.box((x, b + 1.15, z + 0.86), (1.8, 2.3, 0.10), mat='Gold')
    s.box((x, b + 1.05, z + 0.79), (1.35, 1.5, 0.08), mat='Silk')
    for q in (-1, 1):
        s.box((x + q * 0.85, b + 0.55, z + 0.35), (0.14, 0.55, 0.95), mat='Gold')
        sk = Skin()
        sk.lathe(x + q * 1.45, z + 0.8, [(0.20, y + 0.2), (0.06, y + 0.4), (0.05, y + 1.6), (0.16, y + 1.7), (0.18, y + 1.76), (0.0, y + 1.78)], 8, 'Gold')
        A.give(s, sk, False)
    s.beam((x, y + 0.02, z - 3.3), (2.0, 0.025, 4.2), 0, 'Silk', uv='full')


def comares(s, **_):
    """The caliph's palace: gate, court of the myrtles with its pool, the porch, the hall of the blessing, the tower of the throne."""
    X, c, t = 15.0, 8.8, 0.5
    F, H1 = FLOOR, 3.7
    zs, zp, zn, zb, zt = -19.0, -14.2, 8.0, 11.4, 15.2       # south front, its porch, the north porch, the hall, the tower
    top = F + 2 * H1
    # ---- the south wing and its great gate
    g = big_shoe(s, 0.0, zs + 0.45, 'x', 2.6, 2.5, 0.9, band=0.45)
    hs = [g]
    for q in (-1, 1):
        for x in (5.2, 11.0):
            hs += twin(s, q * x, zs + 0.45, 'x', F + H1 + 0.9, 0.9)
        shoe(s, q * 8.4, zs + 0.45, 'x', 1.5, 1.7, F, 0.9, 0.28)
        hs.append(Hole(q * 8.4, 1.5, F, 1.7, 'shoe'))
    leaves(s, 0.0, zs + 0.45, 'x', 2.5, 3.5, F, 96, 1, 0.9)
    s.wall((-X, zs + 0.45), (X, zs + 0.45), top + 0.4, -0.6, 0.9, 'Tapia', 'Lime', holes=[Hole(h.a[0] + X, *h.a[1:]) for h in hs], outs=[(F, 1.35, 'Zellige'), (top - 0.35, top + 0.4, 'Sebka')], inns=[(F, 1.3, 'Zellige')])
    for q in (-1, 1):                                    # carved plaster beside and over the gate
        s.box((q * 3.15, F + 2.45, zs - 0.03), (0.35, 4.9, 0.10), mat='Sebka')
    s.box((0, F + 5.35, zs - 0.03), (6.6, 0.9, 0.10), mat='Sebka')
    s.wall((X, zp), (-X, zp), top, -0.5, t, 'Lime', holes=[Hole(X, 2.4, F, 2.3, 'round', fine=10), Hole(X - 7.2, 1.6, F, 2.1, 'round'), Hole(X + 7.2, 1.6, F, 2.1, 'round')] + [Hole(X + q * x, 1.0, F + H1 + 0.5, 1.5, 'foil', foils=7) for q in (-1, 1) for x in (3.2, 6.4)],
           outs=[(F, 1.35, 'Zellige'), (1.35, 1.65, 'Stucco')], inns=[(F, 1.3, 'Zellige')])
    for q in (-1, 1):
        s.wall((q * (X - t / 2), zs + 0.9) if q > 0 else (q * (X - t / 2), zp - t / 2), (q * (X - t / 2), zp - t / 2) if q > 0 else (q * (X - t / 2), zs + 0.9), top, -0.5, t, 'Tapia', 'Lime', ends=(False, False), inns=[(F, 1.3, 'Zellige')])
        s.wall((q * 4.2, zs + 0.9), (q * 4.2, zp - t / 2), F + H1, -0.4, 0.35, 'Lime', holes=[door(2.0, 1.5, 2.0, F, 'round')], ends=(False, False), outs=[(F, 1.3, 'Zellige')], inns=[(F, 1.3, 'Zellige')])
    s.slab(-X + 0.1, X - 0.1, zs + 0.2, zp, F, 0.3, 'Terracotta', False)
    s.slab(-X + t, X - t, zs + 0.9, zp - t / 2, F + H1, 0.3, 'Terracotta', 'Coffer', holes=[(X - 2.2, X - t, zs + 0.9, zp - t / 2)])
    s.slab(-X + t, X - t, zs + 0.9, zp - t / 2, top - 0.1, 0.2, 'Wood', 'Coffer', solid=False)
    s.stairs((X - 1.35, zs + 1.0), (X - 1.35, zp - 0.6), F, F + H1 - 0.02, 1.5, 'Marble', 'Lime', riser='Zellige', rise=0.27)
    roof(s, -X, X, zs, zp + 0.25, top + 0.4, 'hip', 0.36, 0.75, 'x', 'Lime')
    # ---- the wings beside the court, two floors, their flat roofs to walk on
    for q in (-1, 1):
        yq = top - 1.6
        fl = lambda u: u - (zp + t / 2)
        ho = [Hole(z, 1.5, F, 2.0, 'round') for z in (-9.5, 1.0)] + [Hole(z, 1.0, F, 1.9, 'round') for z in (-4.3,)] + [Hole(z, 0.9, F + 3.0, 1.0, 'foil', foils=7) for z in (-11.6, -7.6, -3.6, 0.4, 4.4)]
        a, b = (q * c, zp + t / 2), (q * c, zb)
        A1, B1 = (b, a) if q > 0 else (a, b)
        s.wall(A1, B1, yq, -0.5, t, 'Lime', holes=[Hole((zb - h.a[0]) if q > 0 else (h.a[0] - zp - t / 2), *h.a[1:]) for h in ho], outs=[(F, 1.35, 'Zellige'), (1.35, 1.6, 'Stucco'), (yq - 0.55, yq, 'Sebka')], ends=(False, False))
        ho = [door(-6.0, 1.7, 2.0, F, 'round')] + [Hole(z, 0.9, F + 1.5, 1.1, 'round') for z in (-11.0, 3.5, 8.0)]
        a, b = (q * (X - t / 2), zp + t / 2), (q * (X - t / 2), zt)
        A1, B1 = (a, b) if q > 0 else (b, a)
        s.wall(A1, B1, yq, -0.5, t, 'Tapia', 'Lime', holes=[Hole((h.a[0] - zp - t / 2) if q > 0 else (zt - h.a[0]), *h.a[1:]) for h in ho], inns=[(F, 1.2, 'Zellige')], ends=(False, False))
        for z in (-11.0, 3.5, 8.0):
            grille(s, q * (X - t / 2), z, 'z', 0.9, 1.1, F + 1.5, q, t, 'iron')
        x0, x1 = sorted((q * c, q * X))
        s.slab(x0 + 0.1, x1 - 0.1, zp, zt, F, 0.3, 'Terracotta', False)
        s.wall((q * c, -1.8), (q * (X - t), -1.8), yq - 0.2, 0, 0.35, 'Lime', holes=[door((X - c) / 2, 1.5, 2.0, F, 'round')], outs=[(F, 1.2, 'Zellige')], inns=[(F, 1.2, 'Zellige')], ends=(False, False))
        s.slab(x0, x1, zp + t / 2, zt, yq, 0.3, 'Terracotta', 'Coffer', holes=[(*sorted((q * (c + .6), q * (c + 2.2))), 2.6, 9.55)])
        s.wall((q * (X - 0.2), zp + t / 2) if q > 0 else (q * (X - 0.2), zt), (q * (X - 0.2), zt) if q > 0 else (q * (X - 0.2), zp + t / 2), yq + 1.0, yq - 0.02, 0.4, 'Tapia', cap='Tapia', grid=0)
        merlons(s, (q * (X - 0.2), zp + 0.6), (q * (X - 0.2), zt - 0.5), yq + 0.95, every=2.2, t=0.4, w=0.7)
        s.box((q * (c + 0.12), yq + 0.38, (zp + zb) / 2), (0.24, 0.76, zb - zp - t), mat='Lime', top='Terracotta')
        # stairs in the north ends of the wings: from the ground to their roofs
        s.stairs((q * (c + 1.4), 0.5), (q * (c + 1.4), 9.6), F, yq, 1.5, 'Marble', 'Lime', riser='Zellige', rise=0.3)
        s.box((q * 6.35, F + 0.32, -13.3), (2.4, 0.5, 0.5), mat='Zellige', top='Marble')
    # ---- the two porches
    for z0, z1, zz, h1 in ((zp, -10.8, -10.8, 4.55), (zn, zb, zn, 5.0)):
        n = [1.7, 1.7, 1.9, 2.6, 1.9, 1.7, 1.7]
        a, b = (-c + 0.2, zz), (c - 0.2, zz)
        nasrid(s, *((a, b) if zz > 0 else (b, a)), n, F + h1, spring=2.5 if h1 < 4.7 else 2.75, r=0.11)
        s.slab(-c, c, z0 + 0.1, z1 - 0.05, F + h1 - 0.35, 0.12, 'Wood', 'Coffer', solid=False)
        roof(s, -c + 0.25, c - 0.25, z0 + (0.25 if zz < 0 else -0.18), z1 + (0.18 if zz < 0 else -0.28), F + h1, 'n' if zz < 0 else 's', 0.34, 0.55)
    s.slab(-c, c, zp, -10.6, F, 0.3, 'Marble', False)
    s.slab(-c, c, zn - 0.2, zb, F, 0.3, 'Marble', False)
    # ---- the court: the pool between its myrtles
    s.slab(-c, c, -10.6, zn - 0.2, F - 0.03, 0.3, 'Marble', False)
    pool(s, -2.9, 2.9, -8.4, 5.8, F - 0.05, 0.45, 0.22, deep=0.42)
    for q in (-1, 1):
        hedge(s, *sorted((q * 4.1, q * 5.3)), -8.6, 6.0, 0.72, F - 0.05)
        A.basin(s, q * 0.0, -9.6 if q < 0 else 7.0, 0.42, F - 0.05, 0.18)
        for z in (-9.8, 7.1):
            sk = Skin()
            sk.lathe(q * 6.6, z, [(0.0, F), (0.22, F), (0.34, F + 0.35), (0.40, F + 0.42), (0.40, F + 0.55), (0.32, F + 0.55), (0.30, F + 0.45)], 10, 'Terracotta')
            A.give(s, sk)
            s.mark('tree', (q * 6.6, F + 0.45, z))
            s.prints.append((q * 6.6, z, 0.8, 0.8, 0))
    # ---- the hall of the blessing, then the tower
    th = 1.5                                             # its walls, deep enough for a window seat
    T, zt1, Ht = 7.6, 25.0, 15.6
    s.wall((X, zb), (-X, zb), F + 6.6, -0.5, t, 'Lime', holes=[Hole(X, 2.7, F, 2.9, 'foil', foils=11, reveal='Sebka'), Hole(X - 5.6, 1.3, F, 2.1, 'round'), Hole(X + 5.6, 1.3, F, 2.1, 'round'), Hole(X - 11.8, 1.3, F, 2.1, 'round'), Hole(X + 11.8, 1.3, F, 2.1, 'round')] , inns=[(F, 1.4, 'Zellige'), (1.4, 1.7, 'Stucco'), (3.9, 6.6, 'Sebka')], outs=[(F, 1.4, 'Zellige'), (1.4, 1.7, 'Stucco'), (3.7, 5.1, 'Sebka')])
    s.slab(-X + 0.1, X - 0.1, zb, zt, F, 0.3, 'Marble', False)
    for q in (-1, 1):
        s.wall(*(((q * c, zb), (q * c, zt)) if q > 0 else ((q * c, zt), (q * c, zb))), F + 6.6, -0.5, t, 'Lime', holes=[door(1.9, 1.5, 2.1, F, 'round')], ends=(False, False), inns=[(F, 1.4, 'Zellige'), (3.9, 6.6, 'Sebka')])
    s.wall((c, zt - 0.2), (X, zt - 0.2), F + 5.8, -0.5, 0.5, 'Lime', 'Tapia', only=None)
    s.wall((-X, zt - 0.2), (-c, zt - 0.2), F + 5.8, -0.5, 0.5, 'Lime', 'Tapia')
    coffer(s, -c + 0.25, c - 0.25, zb + 0.25, zt, F + 5.2, 1.0)
    roof(s, -c, c, zb, zt, F + 6.6, 's', 0.30, 0.3)
    # the tower's walls: alcoves with twin windows low in them, a row of small windows high up
    inner = T - th
    low = F + 0.55
    f = lambda a, b, name, holes: s.wall(a, b, Ht, -0.6, th, 'Tapia', 'Sebka', holes=holes, inns=[(F, 1.5, 'Zellige'), (1.5, 1.8, 'Stucco'), (Ht - 5.2, Ht - 4.7, 'Stucco'), (Ht - 4.7, Ht, 'Lime')], outs=[(Ht - 0.8, Ht - 0.5, 'Lime')], reveal='Sebka', ends=(name in 'sn', name in 'sn'))
    high = lambda L: [Hole(L / 2 + q * 1.5, 0.7, F + 7.6, 1.0, 'foil', foils=5) for q in (-1.5, -0.5, 0.5, 1.5)]
    al = lambda L: [Hole(L / 2 + q * 3.7, 1.7, low, 2.0, 'foil', foils=9, reveal='Sebka') for q in (-1, 0, 1)]
    f((-T, zt + th / 2), (T, zt + th / 2), 's', [Hole(T, 2.9, F, 3.0, 'foil', foils=11, reveal='Sebka')] + high(2 * T))
    f((T, zt1 - th / 2), (-T, zt1 - th / 2), 'n', al(2 * T) + high(2 * T))
    Lz = zt1 - zt - 2 * th
    side = lambda L: [Hole(L / 2 + q * 2.0, 1.6, low, 2.0, 'foil', foils=9, reveal='Sebka') for q in (-1, 1)] + [Hole(L / 2 + q * 1.4, 0.7, F + 7.6, 1.0, 'foil', foils=5) for q in (-1, 0, 1)]
    f((T - th / 2, zt + th), (T - th / 2, zt1 - th), 'e', side(Lz))
    f((-T + th / 2, zt1 - th), (-T + th / 2, zt + th), 'w', side(Lz))
    cz = (zt + zt1) / 2
    for q, axis, x, z in [(k, 'x', k * 3.7, zt1 - 0.35) for k in (-1, 0, 1)] + [(k, 'z', k * (T - 0.35), cz + e * 2.0) for k in (-1, 1) for e in (-1, 1)]:
        sk = Skin()
        slim(sk, None, x, low, z, 1.75, 0.07)
        A.give(s, sk, False)
    s.slab(-inner - 0.2, inner + 0.2, zt, zt1 - th + 0.2, F, 0.3, 'Marble', False)
    coffer(s, -inner, inner, zt + th, zt1 - th, F + 9.6, 1.9)
    s.slab(-T + 0.2, T - 0.2, zt + 0.2, zt1 - 0.2, Ht - 0.9, 0.3, 'Terracotta', False)
    for a, b in (((-T, zt + 0.25), (T, zt + 0.25)), ((T, zt1 - 0.25), (-T, zt1 - 0.25)), ((T - 0.25, zt + 0.7), (T - 0.25, zt1 - 0.7)), ((-T + 0.25, zt1 - 0.7), (-T + 0.25, zt + 0.7))):
        merlons(s, a, b, Ht, every=1.7)
    throne(s, 0.0, zt1 - th - 1.7, F)
    for q in (-1, 1):
        for z in (zt + 2.6, zt + 5.0):
            s.beam((q * 4.0, F + 0.02, z), (1.4, 0.02, 2.0), 90, 'Silk', uv='full')
        sk = Skin()
        sk.lathe(q * 3.0, zt + th + 1.0, [(0.0, F), (0.24, F), (0.10, F + 0.2), (0.22, F + 0.55), (0.26, F + 0.8), (0.12, F + 1.05), (0.15, F + 1.15)], 10, 'AzulBlue')
        A.give(s, sk)
    s.marks.setdefault('lamp', []).extend(np.array(p, float) for p in ((0, F + 4.6, cz), (-4.5, F + 3.2, 9.7), (4.5, F + 3.2, 9.7), (-4.5, F + 3.0, -12.4), (4.5, F + 3.0, -12.4), (0, F + 3.0, zs + 2.8), (0, F + 3.8, zb + 1.9)))


def lions(s, **_):
    """The court of the lions: a wood of slender columns round the fountain, a hall on every side under its star vault."""
    X, Z, t = 20.0, 18.4, 0.5
    F = FLOOR
    cx, cz = 11.2, 6.6                                   # the open court
    gx, gz = cx + 2.7, cz + 2.7                          # the walls behind its galleries
    top = F + 4.3
    # ---- the arcades: single and paired columns by turns
    for q in (-1, 1):
        a, b = (-cx, q * cz), (cx, q * cz)
        nasrid(s, *((a, b) if q > 0 else (b, a)), [1.5, 1.5, 1.7, 1.7, 1.7, 2.5, 1.7, 1.7, 1.7, 1.5, 1.5], top, spring=2.35, r=0.085, pair=False, ends=False)
        a, b = (q * cx, -cz), (q * cx, cz)
        nasrid(s, *((a, b) if q < 0 else (b, a)), [1.6, 1.7, 1.9, 2.5, 1.9, 1.7, 1.6], top, spring=2.35, r=0.085, ends=False)
        # the pavilion that steps out into the court
        p = q * (cx - 3.6)
        nasrid(s, *(((p, -1.9), (p, 1.9)) if q < 0 else ((p, 1.9), (p, -1.9))), [1.1, 1.6, 1.1], top + 0.35, spring=2.35, r=0.08, ends=False)
        for k in (-1, 1):
            e = ((q * cx, k * 1.9), (p, k * 1.9))
            nasrid(s, *(e if (q < 0) == (k < 0) else e[::-1]), [1.2, 1.2, 1.2], top + 0.35, spring=2.35, r=0.08, ends=False)
        x0, x1 = sorted((p, q * cx))
        roof(s, x0 - 0.1, x1 + 0.1, -2.0, 2.0, top + 0.35, 'hip', 0.5, 0.4)
        s.slab(x0, x1, -1.9, 1.9, top - 0.2, 0.1, 'Wood', 'Coffer', solid=False)
        s.slab(x0, x1, -1.9, 1.9, F - 0.02, 0.3, 'Zellige', False)
        A.basin(s, (x0 + x1) / 2, 0.0, 0.40, F - 0.05, 0.14)
    # gallery roofs and floors
    for q in (-1, 1):
        roof(s, -gx, gx, *sorted((q * gz, q * cz)), top, 'n' if q < 0 else 's', 0.32, 0.45) if False else None
    ring = [((-gx, gx, cz - 0.1, gz), 's'), ((-gx, gx, -gz, -cz + 0.1), 'n'), ((cx - 0.1, gx, -cz, cz), 'w'), ((-gx, -cx + 0.1, -cz, cz), 'e')]
    for (x0, x1, z0, z1), k in ring:
        s.slab(x0, x1, z0, z1, F, 0.3, 'Marble', False)
        s.slab(x0, x1, z0, z1, top - 0.25, 0.1, 'Wood', 'Coffer', solid=False)
    p = 0.34
    lo, hi = top - 0.45 * p, top + 2.55 * p
    o = 0.45
    a, b, c, d = cx - o, cz - o, gx, gz
    H.slope(s, (-c, hi, d), (c, hi, d), (-a, lo, b), (a, lo, b))
    H.slope(s, (c, hi, -d), (-c, hi, -d), (a, lo, -b), (-a, lo, -b))
    H.slope(s, (c, hi, d), (c, hi, -d), (a, lo, b), (a, lo, -b))
    H.slope(s, (-c, hi, -d), (-c, hi, d), (-a, lo, -b), (-a, lo, b))
    # ---- the court itself: four waters, four beds of orange trees, the fountain on its twelve lions
    s.slab(-cx, cx, -cz, cz, F - 0.03, 0.3, 'Marble', False)
    for q in (-1, 1):
        runnel(s, (q * 2.6, 0), (q * (cx - 3.5), 0), F - 0.03, 0.34, 0.16, 0.05)
        runnel(s, (0, q * 2.6), (0, q * (cz - 0.3)), F - 0.03, 0.34, 0.16, 0.05)
        for k in (-1, 1):
            x0, x1 = sorted((q * 2.9, q * 6.6))
            z0, z1 = sorted((k * 2.6, k * 5.2))
            bed(s, x0, x1, z0, z1, F - 0.05, 0.55, 0.4)
            s.mark('tree', (q * 4.75, F, k * 3.9))
    fy = F - 0.03
    near, far = Skin(), Skin()
    near.lathe(0, 0, [(2.3, fy), (2.3, fy + 0.10), (2.1, fy + 0.10)], 12, 'Marble')
    prof = [(0.45, fy + 0.25), (0.70, fy + 0.55), (1.35, fy + 0.80), (1.62, fy + 0.98), (1.66, fy + 1.24), (1.50, fy + 1.24), (1.42, fy + 1.05)]
    near.lathe(0, 0, prof, 12, 'Marble')
    near.lathe(0, 0, [(0.5, fy), (0.45, fy + 0.4)], 8, 'Marble')
    near.lathe(0, 0, [(0.10, fy + 1.0), (0.07, fy + 1.5), (0.16, fy + 1.56), (0.0, fy + 1.62)], 8, 'Marble')
    far.lathe(0, 0, [prof[i] for i in (0, 3, 4, 5)], 8, 'Marble')
    for i in range(12):
        an = 2 * np.pi * (i + 0.5) / 12
        lion(near, 1.52 * np.sin(an), 1.52 * np.cos(an), fy + 0.10, np.degrees(an), 0.86)
    A.give(s, near, far)
    A.disc(s, 0, 0, 1.48, fy + 1.14, 12)
    s.prints.append((0, 0, 3.6, 3.6, 0))
    # ---- the walls behind the galleries and the four halls
    yw = F + 5.7
    dd = [(F, 1.35, 'Zellige'), (1.35, 1.62, 'Stucco'), (3.4, 4.4, 'Sebka')]
    arch = lambda u, w=2.6, h=2.5: Hole(u, w, F, h, 'foil', foils=11, reveal='Sebka')
    side = lambda u: Hole(u, 1.4, F, 2.1, 'round')
    s.wall((gx + .25, gz), (-gx - .25, gz), yw, -0.5, t, 'Lime', holes=[arch(gx + .25), side(gx + .25 - 10.6), side(gx + .25 + 10.6)], outs=[], inns=dd)     # north (its inner face looks to the court)
    s.wall((-gx - .25, -gz), (gx + .25, -gz), yw, -0.5, t, 'Lime', holes=[arch(gx + .25), side(gx + .25 - 10.6), side(gx + .25 + 10.6)], inns=dd)
    s.wall((gx, -gz + .25), (gx, gz - .25), yw, -0.5, t, 'Lime', holes=[arch(gz - .25), side(gz - .25 - 6.4), side(gz - .25 + 6.4)], inns=dd, ends=(False, False))
    s.wall((-gx, gz - .25), (-gx, -gz + .25), yw, -0.5, t, 'Lime', holes=[arch(gz - .25), side(gz - .25 - 6.4), side(gz - .25 + 6.4)], inns=dd, ends=(False, False))
    # the outer walls, with the ways in
    ot = 0.7
    yo = F + 5.0
    wi = lambda u: Hole(u, 1.0, F + 1.3, 1.3, 'round')
    s.wall((-X, -Z + ot / 2), (X, -Z + ot / 2), yo, -0.5, ot, 'Tapia', 'Lime', holes=[Hole(20.0, 1.8, F, 2.2, 'shoe'), Hole(6.0, 1.7, F, 2.1, 'round'), Hole(34.0, 1.7, F, 2.1, 'round')], inns=[(F, 1.2, 'Zellige')])
    shoe(s, 0.0, -Z + ot / 2, 'x', 1.8, 2.2, F, ot, 0.32)
    leaves(s, 0.0, -Z + ot / 2, 'x', 1.75, 2.9, F, 96, 1, ot)
    s.wall((X, Z - ot / 2), (-X, Z - ot / 2), yo, -0.5, ot, 'Tapia', 'Lime', holes=[Hole(6.0, 1.7, F, 2.1, 'round'), Hole(34.0, 1.7, F, 2.1, 'round'), wi(18.0), wi(22.0)], inns=[(F, 1.2, 'Zellige')])
    s.wall((X - ot / 2, -Z + ot), (X - ot / 2, Z - ot), yo, -0.5, ot, 'Tapia', 'Lime', holes=[Hole(Z - ot + 13.0, 1.7, F, 2.1, 'round'), Hole(Z - ot - 4.6, 1.7, F, 2.1, 'round'), wi(Z - ot), wi(Z - ot + 4)], inns=[(F, 1.2, 'Zellige')], ends=(False, False))
    s.wall((-X + ot / 2, Z - ot), (-X + ot / 2, -Z + ot), yo, -0.5, ot, 'Tapia', 'Lime', holes=[Hole(Z - ot - 12.6, 1.7, F, 2.1, 'round'), Hole(Z - ot + 4.6, 1.7, F, 2.1, 'round'), Hole(Z - ot + 13.0, 1.7, F, 2.1, 'round')], inns=[(F, 1.2, 'Zellige')], ends=(False, False))
    # the hall of the two sisters (north) and of the lords (south): square, with a lantern of eight sides
    for q in (-1, 1):
        w = 4.7
        z0, z1 = sorted((q * gz, q * (Z - ot)))
        for k in (-1, 1):
            p0, p1 = (k * w, z0 + (0.25 if q > 0 else 0)), (k * w, z1 - (0.25 if q < 0 else 0))
            L = p1[1] - p0[1]
            s.wall(*((p0, p1) if k > 0 else (p1, p0)), yw, -0.5, t, 'Lime', holes=[door(L / 2, 1.5, 2.1, F, 'round')], inns=dd, outs=[(F, 1.2, 'Zellige')], ends=(False, False))
        s.slab(-w, w, z0, z1, F, 0.3, 'Marble', False)
        cc = (z0 + z1) / 2
        r = 3.6
        zz = q * (Z - ot / 2)
        s.wall(*(((-w - .25, zz), (w + .25, zz)) if q < 0 else ((w + .25, zz), (-w - .25, zz))), yw + .3, yo - .05, ot, 'Tapia', 'Lime', cap='Terracotta', grid=0)
        for k in (-1, 1):
            s.wall(*(((k * w, zz + q * .3), (k * w, zz - q * .3)) if (k > 0) == (q < 0) else ((k * w, zz - q * .3), (k * w, zz + q * .3))), yw + .3, yo - .05, .5, 'Tapia', cap='Terracotta', grid=0)
        for kx in (-1, 1):
            for kz in (-1, 1):
                a_, b_, c_ = 3.36, 3.36, 3.6 * np.sin(np.radians(22.5)) - .12
                tri = [(kx * a_, cc + kz * b_), (kx * a_, cc + kz * c_), (kx * c_, cc + kz * b_)]
                for y_, n_, m_ in ((yw - .1, 1, 'Terracotta'), (yw - .44, -1, 'Sebka')):
                    for sk in (s.near, s.far):
                        sk.face([(u, y_, v) for u, v in tri], (0, n_, 0), [(u, v) for u, v in tri], m_, CLEAN)
        # from the square to the eight sides, the drum with its windows, the vault, the roof
        s.slab(-w + .2, w - .2, z0, z1, yw - 0.1, 0.35, 'Terracotta', 'Sebka', holes=[(-r * .93, r * .93, cc - r * .93, cc + r * .93)])
        e = np.array([(r * np.sin(a), r * np.cos(a)) for a in np.radians(np.arange(8) * 45 + 22.5)]) * 1.0
        for i in range(8):
            a, b = e[(i + 1) % 8], e[i]
            L = np.hypot(*(b - a))
            s.wall((a[0], cc + a[1]), (b[0], cc + b[1]), yw + 2.0, yw - 0.45, 0.35, 'Lime', 'Sebka', holes=[Hole(L / 2, 0.8, yw + 0.45, 0.6, 'foil', foils=5)], ends=(True, True), grid=0)
        dome(s, 0, cc, r - 0.05, yw + 1.7, 1.5, 'Sebka', None, 16)
        hi, lo = yw + 5.5, yw + 1.8
        far_ = 1.16
        for i in range(8):
            a, b = e[(i + 1) % 8] * far_, e[i] * far_
            H.slope(s, (0, hi, cc), (0, hi, cc), (a[0], lo, cc + a[1]), (b[0], lo, cc + b[1]))
        A.basin(s, 0, cc, 0.7, F - 0.03, 0.16)
        s.mark('lamp', (0, F + 4.0, cc))
        s.mark('lamp', (0, F + 3.0, q * (cz + 1.4)))
    # the long halls east and west, the garden corners between
    for q in (-1, 1):
        x0, x1 = sorted((q * gx, q * (X - ot)))
        s.slab(x0, x1, -gz, gz, F, 0.3, 'Terracotta', False)
        s.slab(x0, x1, -gz, gz, F + 4.6, 0.3, 'Terracotta', 'Coffer')
        for k in (-1, 1):
            s.wall((x0, k * gz), (x1, k * gz), F + 4.6, -0.5, 0.45, 'Lime', holes=[door((x1 - x0) / 2, 1.5, 2.1, F, 'round')], ends=(False, False), outs=[(F, 1.2, 'Zellige')], inns=[(F, 1.2, 'Zellige')])
            u0, u1 = sorted((q * 4.95, q * (X - ot)))
            v0, v1 = sorted((k * (gz + 0.25), k * (Z - ot)))
            s.slab(u0, u1, v0, v1, F - 0.03, 0.3, 'Pebbles', False)
            A.basin(s, (u0 + u1) / 2, (v0 + v1) / 2, 0.8, F - 0.03, 0.55)
            s.prints.append(((u0 + u1) / 2, (v0 + v1) / 2, 2.3, 2.3, 0))
            for i in (-1, 1):
                s.mark('tree', ((u0 + u1) / 2 + i * 4.6, F, (v0 + v1) / 2 + 1.6 * k))
        s.beam((q * (X - 2.0), F + 0.02, 3.4), (1.8, 0.02, 3.0), 0, 'Silk', uv='full')
        s.beam((q * (X - 2.0), F + 0.02, -3.4), (1.8, 0.02, 3.0), 0, 'Silk', uv='full')
    for q in (-1, 1):
        merlons(s, (-X, q * (Z - ot / 2)), (X, q * (Z - ot / 2)), yo, every=2.0, t=0.5, w=0.75)
        merlons(s, (q * (X - ot / 2), -Z + 1), (q * (X - ot / 2), Z - 1), yo, every=2.0, t=0.5, w=0.75)


def salon(s, **_):
    """The rich hall of the caliphs: a porch of five arches to the garden, three naves of red and cream horseshoes, rooms at the
    sides whose flat roofs run on from the terrace behind."""
    X, Z, t = 15.0, 7.5, 0.6
    F, c, zi = FLOOR + 0.25, 8.0, -3.6
    top, low = F + 6.4, 4.2
    s.box((0, F / 2 - 0.35, 0), (2 * X + 0.8, F + 0.7, 2 * Z + 0.8), mat='Marble')
    for k in range(2):
        s.box((0, F - 0.13 * (k + 1) - 0.25, -Z - 0.55 - 0.32 * k), (12.0 + 0.6 * k, 0.5, 0.5), mat='Marble')
    dd = [(F, F + 1.25, 'Zellige'), (F + 1.25, F + 1.5, 'Stucco')]
    # the porch and the naves
    caliphal(s, (-c, -Z + 0.35), (c, -Z + 0.35), 5, 2.55, top, 0.6, F, cw=0.5, band=0.42, r=0.2)
    caliphal(s, (-c + .3, zi), (c - .3, zi), 3, 2.75, top, 0.55, F, cw=0.55, band=0.5, r=0.21) if False else None
    s.wall((-c + .3, zi), (c - .3, zi), top, -0.3, 0.55, 'Lime', holes=[Hole(c - .3, 2.9, F, 2.3, 'shoe', fine=10), Hole(c - .3 - 5.1, 1.7, F, 2.1, 'shoe'), Hole(c - .3 + 5.1, 1.7, F, 2.1, 'shoe')], outs=dd + [(top - 1.0, top - .3, 'Stucco')], inns=dd + [(top - 1.0, top - .3, 'Stucco')])
    shoe(s, 0, zi, 'x', 2.9, 2.3, F, 0.55, 0.45, 17)
    for q in (-1, 1):
        shoe(s, q * 5.1, zi, 'x', 1.7, 2.1, F, 0.55, 0.32)
        a, b = (q * 3.0, zi + .27), (q * 3.0, Z - .7)
        caliphal(s, *((a, b) if q < 0 else (b, a)), 4, 2.55, top, 0.5, F, cw=0.44, band=0.38, r=0.18)
        w = [Hole(z, 1.5, F, 2.0, 'shoe') for z in (-5.6, -0.8, 5.2)]
        for z in (-5.6, -0.8, 5.2):
            shoe(s, q * c, z, 'z', 1.5, 2.0, F, t, 0.28)
        a, b = (q * c, -Z), (q * c, Z)
        s.wall(*((a, b) if q > 0 else (b, a)), top, -0.3, t, 'Lime', holes=[Hole(h.a[0] + Z if q > 0 else Z - h.a[0], *h.a[1:]) for h in w] + [Hole(Z + z if q > 0 else Z - z, 0.9, low + 1.3, 0.8, 'round') for z in (-2.0, 1.5, 4.5)], inns=dd, outs=dd)
        # side rooms
        x0, x1 = sorted((q * c, q * X))
        lo = lambda u: u - x0
        s.wall((x0, -Z + .3), (x1, -Z + .3), low, -0.3, 0.6, 'Tapia', 'Lime', holes=[Hole((x1 - x0) / 2, 1.8, F, 2.0, 'shoe')], outs=[(F, F + 1.2, 'Zellige')], inns=dd)
        shoe(s, (x0 + x1) / 2, -Z + .3, 'x', 1.8, 2.0, F, 0.6, 0.32)
        a, b = (q * (X - .3), -Z + .6), (q * (X - .3), Z)
        s.wall(*((a, b) if q > 0 else (b, a)), low, -0.3, 0.6, 'Tapia', 'Lime', holes=[Hole(4.0 if q > 0 else 2 * Z - .6 - 4.0, 1.7, F, 2.1, 'round')] + [Hole(u if q > 0 else 2 * Z - .6 - u, 0.9, F + 1.2, 1.2, 'round') for u in (8.0, 11.0)], inns=dd)
        s.wall(((x0 + .3) if q > 0 else x0 + .6, 0.6), (x1 - .6 if q > 0 else x1 - .3, 0.6), low - 0.2, -0.3, 0.4, 'Lime', holes=[Hole((x1 - x0) / 2 - .4, 1.6, F, 2.1, 'round')], inns=dd, outs=dd, ends=(False, False))
        s.wall((x1, Z - .3), (x0, Z - .3), low, -0.3, 0.6, 'Lime', holes=[], inns=dd)
        s.slab(x0 + .1, x1 - .1, -Z + .1, Z + .6, low + 0.02, 0.32, 'Terracotta', 'Coffer')
        a, b = (q * (X - .2), -Z), (q * (X - .2), Z - 1.2)
        s.wall(*((a, b) if q > 0 else (b, a)), low + 1.0, low - .02, 0.4, 'Tapia', cap='Marble', grid=0)
        s.wall((x0 + (.3 if q > 0 else 0), -Z + .2), (x1 - (.3 if q < 0 else 0), -Z + .2), low + 1.0, low - .02, 0.4, 'Tapia', cap='Marble', grid=0)
        for z in (-3.5, 3.6):
            s.beam((q * 11.6, F + 0.02, z), (1.6, 0.02, 3.0), 90, 'Silk', uv='full')
    s.wall((c, Z - .35), (-c, Z - .35), top, -0.3, 0.7, 'Lime', holes=[], inns=dd + [(F + 3.4, top - .3, 'Sebka')])
    shoe(s, 0, Z - .35, 'x', 2.6, 2.4, F, 0.7, 0.45, 17)
    s.box((0, F + 1.6, Z - .72), (2.6, 3.2, 0.06), mat='Sebka')
    s.slab(-c + .3, c - .3, -Z + .3, Z - .6, top - 0.3, 0.12, 'Wood', 'Coffer', solid=False)
    roof(s, -c, c, -Z, Z, top, 'hip', 0.42, 0.6, 'x')
    throne(s, 0, Z - 2.3, F)
    for q in (-1, 1):
        s.beam((q * 5.4, F + 0.02, 1.6), (2.0, 0.02, 4.0), 0, 'Silk', uv='full')
        for z in (-1.0, 3.6):
            s.mark('lamp', (q * 5.5, F + 3.4, z))
    s.mark('lamp', (0, F + 3.8, -5.6))
    s.mark('lamp', (0, F + 3.8, 0.5))


def acequia(s, **_):
    """The garden palace (Generalife): a long water between flowers under bows of spray, a porch at each end, a gallery with a view."""
    X, Z, F, t = 12.0, 22.5, FLOOR, 0.45
    # the north house with its tower room, the south porch
    for q, zz, d in ((1, Z - 7.6, 7.6), (-1, -Z + 5.2, 5.2)):
        a, b = (-X + 1.6, zz), (X - 1.6, zz)
        n = [2.6, 2.9, 3.6, 2.9, 2.6]
        top = F + 4.7
        nasrid(s, *((a, b) if q > 0 else (b, a)), n, top, spring=2.55, r=0.115)
        zi, zo = zz + q * 2.9, q * Z
        w = [Hole(0, 2.4, F, 2.4, 'foil', foils=11, reveal='Sebka'), Hole(-6.8, 1.5, F, 2.1, 'round'), Hole(6.8, 1.5, F, 2.1, 'round')]
        s.slab(-X + 1.6, X - 1.6, *sorted((zz - q * .3, zo - q * .1)), F, 0.3, 'Terracotta', False)
        if q > 0:
            a, b = (-X, zi), (X, zi)
            s.wall((X, zi), (-X, zi), top + 0.6, -0.5, t, 'Lime', holes=[Hole(X - h.a[0], *h.a[1:]) for h in w], inns=[(F, 1.3, 'Zellige'), (1.3, 1.55, 'Stucco'), (3.6, 4.6, 'Sebka')], outs=[(F, 1.3, 'Zellige')])
            out = [Hole(X + u, 1.5, F, 2.1, 'round') for u in (-7.0, 7.0)] + [Hole(X + u, 1.1, F + 1.0, 1.4, 'round') for u in (-2.6, 0, 2.6)]
            s.wall((X, zo - .3), (-X, zo - .3), top + 0.6, -0.5, 0.6, 'Tapia', 'Lime', holes=out, inns=[(F, 1.3, 'Zellige')])
            for k in (-1, 1):
                a, b = (k * (X - .25), zi + .2), (k * (X - .25), zo - .6)
                s.wall(*((a, b) if k > 0 else (b, a)), top + 0.6, -0.5, 0.5, 'Tapia', 'Lime', holes=[door((zo - zi - .8) / 2, 1.5, 2.1, F, 'round')], ends=(False, False), inns=[(F, 1.3, 'Zellige')])
            s.slab(-X + .4, X - .4, zi, zo - .3, top + 0.3, 0.25, 'Terracotta', 'Coffer', holes=[(5.6, X - .5, zo - 1.9, zo - .6)])
            s.stairs((5.4, zo - 1.25) if False else (4.6, zo - 1.25), (X - 1.4, zo - 1.25), F, top + 0.3, 1.25, 'Marble', 'Lime', riser='Zellige', rise=0.3)
            for u, v, p0, p1 in ((-X, X, zi, zi + .3), ):
                s.wall((u, zi + .14), (v, zi + .14), top + 1.3, top + .55, 0.28, 'Lime', cap='Terracotta', grid=0)
            s.wall((X, zo - .15), (-X, zo - .15), top + 1.3, top + .55, 0.3, 'Tapia', cap='Terracotta', grid=0)
            for k in (-1, 1):
                a, b = (k * (X - .15), zi + .3), (k * (X - .15), zo - .3)
                s.wall(*((a, b) if k > 0 else (b, a)), top + 1.3, top + .55, 0.3, 'Tapia', cap='Terracotta', grid=0)
            # the mirador over it
            y0 = top + .3
            hh = lambda c: [Hole(c - 1.25, 0.95, y0 + 0.9, 1.1, 'foil', foils=7), Hole(c, 0.95, y0 + 0.9, 1.1, 'foil', foils=7), Hole(c + 1.25, 0.95, y0 + 0.9, 1.1, 'foil', foils=7)]
            s.room(-2.6, 2.6, zi + .1, zo - .1, y0 + 3.4, y0 - .05, 0.36, holes=dict(s=hh(0), n=hh(0), e=[door((zi + zo) / 2, 1.2, 2.2, y0)], w=[door((zi + zo) / 2, 1.2, 2.2, y0)]), out='Lime', outs=[(y0 + 2.8, y0 + 3.4, 'Sebka')], inns=[(y0, y0 + .9, 'Zellige')])
            s.slab(-2.4, 2.4, zi + .3, zo - .3, y0 + 3.3, 0.1, 'Wood', 'Coffer', solid=False)
            roof(s, -2.6, 2.6, zi + .1, zo - .1, y0 + 3.4, 'hip', 0.5, 0.5)
        else:
            s.wall((-X, zo + .3), (X, zo + .3), top, -0.5, 0.6, 'Tapia', 'Lime', holes=[Hole(X, 2.2, F, 2.3, 'shoe', fine=9), Hole(X - 7.6, 1.0, F + 1.1, 1.3, 'round'), Hole(X + 7.6, 1.0, F + 1.1, 1.3, 'round')], outs=[(F, 1.3, 'Zellige')], inns=[(F, 1.3, 'Zellige'), (3.2, 4.4, 'Sebka')])
            shoe(s, 0, zo + .3, 'x', 2.2, 2.3, F, 0.6, 0.36, 15)
        z0, z1 = sorted((zz - q * .15, zi if q > 0 else zo + .6))
        s.slab(-X + 1.6, X - 1.6, z0, z1, top - 0.3, 0.12, 'Wood', 'Coffer', solid=False)
        roof(s, -X + 1.5, X - 1.5, zz - .2, zi, top, 's', 0.34, 0.5) if q > 0 else roof(s, -X, X, zo, zz + .2, top, 'hip', 0.42, 0.5, 'x')
        for k in (-1, 1):
            u = k * (X - .22)
            if q < 0:
                s.wall(*(((u, zo + .6), (u, zz + .2)) if k > 0 else ((u, zz + .2), (u, zo + .6))), top, -.5, .44, 'Tapia', 'Lime', holes=[door(2.2, 1.4, 2.1, F, 'round')], ends=(False, True), inns=[(F, 1.3, 'Zellige')])
                s.wall((k * (X - 1.6), zz), (k * (X - .4), zz), top, -.5, .4, 'Lime') if k > 0 else s.wall((-X + .4, zz), (-X + 1.6, zz), top, -.5, .4, 'Lime')
        s.mark('lamp', (0, F + 3.2, zz + q * 1.4))
    # the garden's long walls: a gallery open to the west, a wall with windows to the east
    z0, z1 = -Z + .6, Z - 7.6 + 2.7
    s.wall((X - .2, z0), (X - .2, z1), 3.2, -0.5, 0.4, 'Tapia', 'Lime', holes=[Hole(u, 1.6 if i in (2, 6) else 1.2, F if i in (2, 6) else F + .95, 2.0 if i in (2, 6) else 1.0, 'round') for i, u in enumerate(np.linspace(2.5, z1 - z0 - 2.5, 9))], cap='Terracotta', ends=(False, False))
    s.wall((-X + .2, z1), (-X + .2, z0), 3.2, -0.5, 0.4, 'Tapia', 'Lime', holes=[Hole(u, 1.6 if i in (1, 4, 7) else 1.2, F if i in (1, 4, 7) else F + .95, 2.0 if i in (1, 4, 7) else 1.0, 'round') for i, u in enumerate(np.linspace(2.5, z1 - z0 - 2.5, 9))], cap='Terracotta', ends=(False, False))
    # the water
    a, b = -Z + 5.9, Z - 8.4
    s.slab(-2.1, 2.1, a - .7, b + .7, F - .03, .3, 'Terracotta', False)
    pool(s, -0.65, 0.65, a + 1.6, b - 1.6, F - .05, 0.24, 0.30, deep=0.5)
    for z in np.arange(a + 2.4, b - 2.2, 1.7):
        for q in (-1, 1):
            jets(s, q * 0.95, z, F + 0.28, 1.0, (-q, 0), 8)
    for z in (a + .5, b - .5):
        A.basin(s, 0, z, 0.5, F - .05, 0.5)
    for q in (-1, 1):
        x0, x1 = sorted((q * 2.4, q * 7.6))
        for k0, k1 in ((a, -3.4), (-1.2, b)):
            bed(s, x0, x1, k0 + .2, k1, 0.0, 0.62, 0.45)
        s.slab(*sorted((q * 8.0, q * (X - .4))), a - .7, b + .7, F - .03, .3, 'Terracotta', False)
        s.slab(*sorted((q * 2.1, q * 8.0)), -3.3, -1.3, F - .03, .3, 'Terracotta', False)
        for z in (-12.5, -6.4, 2.6, 8.8):
            bench(s, q * (X - .75), z, 'z', 1.8, F)


def partal(s, **_):
    """The tower of the ladies: a porch of five high arches mirrored in a great pool, a lookout beside it, a garden round the water."""
    F = FLOOR
    # the porch at the south end, looking north over the water; behind it the room and the tower
    zz, zb, zs = -11.0, -14.4, -18.5
    X = 8.6
    top = F + 5.2
    nasrid(s, (-X, zz), (X, zz), [3.0, 3.2, 4.0, 3.2, 3.0], top, spring=2.9, r=0.12, high=0.3)
    s.slab(-X - .3, X + .3, zs + .1, zz + .3, F, .4, 'Marble', False)
    for q in (-1, 1):
        a, b = (q * (X - .2), zs), (q * (X - .2), zz - .2)
        s.wall(*((a, b) if q > 0 else (b, a)), top, -.5, .45, 'Lime', holes=[Hole((b[1] - a[1] - 1.9) if q > 0 else 1.9, 1.7, F, 2.2, 'foil', foils=9), Hole(1.9 if q > 0 else b[1] - a[1] - 1.9, 1.5, F, 2.1, 'round')], inns=[(F, 1.3, 'Zellige')], ends=(False, False))
    s.wall((X, zb), (-X, zb), top, -.5, .45, 'Lime', holes=[Hole(X, 2.2, F, 2.4, 'foil', foils=11, reveal='Sebka'), Hole(X - 5.4, 1.4, F, 2.1, 'round'), Hole(X + 5.4, 1.4, F, 2.1, 'round')], outs=[(F, 1.3, 'Zellige'), (1.3, 1.6, 'Stucco'), (3.7, 5.0, 'Sebka')], inns=[(F, 1.3, 'Zellige'), (3.4, 4.6, 'Sebka')])
    s.wall((-X, zs + .3), (X, zs + .3), top, -.5, .6, 'Tapia', 'Lime', holes=[Hole(X, 1.6, F, 2.1, 'round')] + [Hole(X + u, 1.0, F + 1.0, 1.4, 'round') for u in (-6.0, -3.4, 3.4, 6.0)], inns=[(F, 1.3, 'Zellige'), (3.4, 4.6, 'Sebka')])
    s.slab(-X, X, zb, zz + .1, top - .35, .12, 'Wood', 'Coffer', solid=False)
    s.slab(-X, X, zs, zb, top - .35, .12, 'Wood', 'Coffer', solid=False)
    roof(s, -X, X, zs, zz + .18, top, 'hip', .36, .55, 'x')
    # the lookout: a slender tower at its west side, a stair up to its open room
    x0, x1 = -X - 4.6, -X
    y1 = F + 5.6
    s.room(x0, x1, zs, zs + 4.6, y1, -.5, .45, holes=dict(n=[Hole((x0 + x1) / 2, 1.4, F, 2.1, 'round')], w=[Hole(zs + 2.3, .9, F + 1.4, 1.2, 'round')]), out='Tapia', inn='Lime')
    s.slab(x0 + .1, x1 - .1, zs + .1, zs + 4.5, F, .3, 'Terracotta', False)
    s.slab(x0 + .1, x1 - .1, zs + .1, zs + 4.5, y1, .3, 'Terracotta', 'Coffer', holes=[(x0 + .45, x0 + 1.8, zs + .45, zs + 4.1)])
    s.stairs((x0 + 1.1, zs + 4.6 + 3.6), (x0 + 1.1, zs + .5), F, y1, 1.25, 'Terracotta', 'Lime', riser='Zellige', rise=.29)
    hh = lambda c: [Hole(c + q * .85, 1.1, y1 + .95, 1.0, 'foil', foils=7) for q in (-1, 1)]
    s.room(x0, x1, zs, zs + 4.6, y1 + 3.3, y1 - .02, .34, holes=dict(s=hh((x0 + x1) / 2), n=[Hole((x0 + x1) / 2 + .9, 1.1, y1 + .95, 1.0, 'foil', foils=7), Hole(x0 + 1.1, 1.3, y1 - .02, 2.2, 'round')] if False else hh((x0 + x1) / 2), e=hh(zs + 2.3), w=hh(zs + 2.3)), out='Lime', outs=[(y1 + 2.7, y1 + 3.3, 'Sebka')])
    roof(s, x0, x1, zs, zs + 4.6, y1 + 3.3, 'hip', .5, .5)
    # the pool and its two lions
    pool(s, -9.0, 9.0, -8.6, 6.4, 0.02, .5, .30, deep=.5)
    for q in (-1, 1):
        sk = Skin()
        lion(sk, q * 4.2, -9.6, 0.05, 0, 1.25)
        A.give(s, sk)
        s.prints.append((q * 4.2, -9.6, .6, 1.2, 0))
    s.slab(-10.6, 10.6, -10.8, 8.0, .08, .3, 'Terracotta', False, holes=[(-9.4, 9.4, -9.0, 6.8)])
    # the garden round it
    for q in (-1, 1):
        for z0, z1 in ((-17.8, -11.6), (-10.0, -2.2), (0.0, 7.6)):
            if q < 0 and z0 < -17:
                continue
            bed(s, *sorted((q * 12.4, q * 22.6)), z0, z1, 0, .85, .55, gap='s' if z0 == 0 else 'n')
        for z in (10.4, 16.0):
            bed(s, *sorted((q * 9.0, q * 22.6)), z - 1.9 if z < 12 else z - 2.4, z + 1.9 if z < 12 else z + 2.0, 0, .85, .55, gap='s')
        A.basin(s, q * 6.2, 12.6, .9, 0, .55)
        s.prints.append((q * 6.2, 12.6, 2.6, 2.6, 0))
    runnel(s, (0, 6.9), (0, 17.6), 0.02, .5, .24, .10)


def garden4(s, **_):
    """The caliph's garden before the rich hall: four pools round a pavilion of red and cream arches, orange trees, roses, runnels."""
    F = FLOOR
    a, h = 4.4, F + 5.6
    s.box((0, .1, 0), (2 * a + 1.6, .5, 2 * a + 1.6), mat='Marble')
    y = .35
    for q in (-1, 1):
        caliphal(s, (-a, q * a) if q < 0 else (a, q * a), (a, q * a) if q < 0 else (-a, q * a), 3, 2.5, h, .45, y, cw=.42, band=.36, r=.17)
        caliphal(s, (q * a, -a) if q > 0 else (q * a, a), (q * a, a) if q > 0 else (q * a, -a), 3, 2.5, h, .45, y, cw=.42, band=.36, r=.17)
    coffer(s, -a + .2, a - .2, -a + .2, a - .2, h - .5, .9)
    roof(s, -a - .2, a + .2, -a - .2, a + .2, h, 'hip', .55, .6)
    A.fountain(s, 0, 0, y, 1.25)
    s.prints.append((0, 0, 3.0, 3.0, 0))
    for q in (-1, 1):
        for k in (-1, 1):
            pool(s, *sorted((q * 7.4, q * 13.6)), *sorted((k * 2.0, k * 6.6)), 0, .42, .42)
            bed(s, *sorted((q * 15.4, q * 24.0)), *sorted((k * 1.8, k * 7.2)), 0, .9, .55, gap='e' if q < 0 else 'w')
            bed(s, *sorted((q * 2.2, q * 11.6)), *sorted((k * 9.0, k * 14.6)), 0, .9, .55, gap='n' if k < 0 else 's')
            bed(s, *sorted((q * 13.4, q * 24.0)), *sorted((k * 9.0, k * 14.6)), 0, .9, .55, gap='n' if k < 0 else 's')
        runnel(s, (0, q * 5.6), (0, q * 14.6), 0.02, .45, .22, .10)
        runnel(s, (q * 5.6, 0), (q * 24.0, 0), 0.02, .45, .22, .10)
        for z in (-7.9, 7.9):
            bench(s, q * 12.4, z, 'x', 2.0)


def corral(s, **_):
    """The merchants' court (Corral del Carbon): galleries on two floors round a paved yard with its well, store rooms behind them, a
    great carved gate; on its roof one goes all the way round."""
    X, Z, t = 17.0, 15.0, .5
    F, h = FLOOR, 3.5
    r, g = 5.0, 2.2                                       # depth of the rooms, of the gallery
    ix, iz = X - r, Z - r
    cx, cz = ix - g, iz - g
    top = F + 2 * h
    # outer walls
    gate = Hole(X, 3.0, F, 2.5, 'shoe', fine=10)
    win = lambda L, skip=None: [Hole(u, 1.0, F + h + .9, 1.0, 'round') for u in np.arange(3.0, L - 2, 4.4)]
    s.wall((-X, -Z + t / 2), (X, -Z + t / 2), top, -.5, t, 'Lime', holes=[gate] + [w for w in win(2 * X) if abs(w.u - X) > 3], outs=[(-.5, .9, 'Almagra')])
    shoe(s, 0, -Z + t / 2, 'x', 3.0, 2.5, F, t, .5, 17)
    s.box((0, F + 5.9, -Z - .04), (6.2, 1.0, .12), mat='Sebka')
    for q in (-1, 1):
        s.box((q * 2.95, F + 2.7, -Z - .04), (.5, 5.4, .12), mat='Sebka')
    leaves(s, 0, -Z + t / 2, 'x', 2.9, 3.6, F, 95, 1, t)
    s.wall((X, Z - t / 2), (-X, Z - t / 2), top, -.5, t, 'Lime', holes=[Hole(X + 6, 1.7, F, 2.1, 'round')] + win(2 * X), outs=[(-.5, .9, 'Almagra')])
    for q in (-1, 1):
        a, b = (q * (X - t / 2), -Z + t), (q * (X - t / 2), Z - t)
        s.wall(*((a, b) if q > 0 else (b, a)), top, -.5, t, 'Lime', holes=[Hole(Z - t, 1.8, F, 2.1, 'round')] + win(2 * Z - 2 * t), outs=[(-.5, .9, 'Almagra')], ends=(False, False))
        s.beam((q * (X - t / 2), F + 2.1 + 1.0, 0), (.6, .16, 2.2), 0, 'Wood')
    # walls between rooms and gallery, floors
    for f in (0, 1):
        y = F + f * h
        ds = lambda L, mid=False: [Hole(u, 1.3, y, 1.9, 'round') for u in ((L / 2 - 8.6, L / 2 - 4.3, L / 2, L / 2 + 4.3, L / 2 + 8.6) if L > 20 else (L / 2 - 6.6, L / 2 - 2.2, L / 2 + 2.2, L / 2 + 6.6))]
        for q in (-1, 1):
            a, b = (-ix, q * iz), (ix, q * iz)
            hs = ds(2 * ix)
            if q < 0 and f == 0:
                hs[2] = Hole(ix, 3.0, y, 2.2, 'round', fine=10)
            s.wall(*((a, b) if q > 0 else (b, a)), y + h - (.0 if f else .0), y - .3, .4, 'Lime', holes=hs, grid=2.6)
            a, b = (q * ix, -iz + .2), (q * ix, iz - .2)
            s.wall(*((a, b) if q < 0 else (b, a)), y + h, y - .3, .4, 'Lime', holes=ds(2 * iz - .4), ends=(False, False))
            # the gallery: pillars of brick and stone with wooden beams
            for u in np.linspace(-cx, cx, 7):
                s.box((u, y + (h - .5) / 2, q * cz), (.42, h - .5, .42), mat='Marble' if f == 0 else 'Lime')
                s.beam((u, y + h - .62, q * cz), (1.1, .22, .30), 0, 'Wood')
            for u in np.linspace(-cz, cz, 6)[1:-1]:
                s.box((q * cx, y + (h - .5) / 2, u), (.42, h - .5, .42), mat='Marble' if f == 0 else 'Lime')
                s.beam((q * cx, y + h - .62, u), (.30, .22, 1.1), 0, 'Wood')
            s.box((0, y + h - .38, q * cz), (2 * cx + .4, .26, .34), mat='Wood')
            s.box((q * cx, y + h - .38, 0), (.34, .26, 2 * cz - .3), mat='Wood')
            if f:
                for v in np.arange(-cx + .3, cx, .16):
                    s.beam((v, y + .5, q * cz), (.035, .9, .035), 0, 'Wood')
                for v in np.arange(-cz + .3, cz, .16):
                    s.beam((q * cx, y + .5, v), (.035, .9, .035), 0, 'Wood')
                s.beam((0, y + .97, q * cz), (2 * cx, .08, .10), 0, 'Wood', collide=True)
                s.beam((q * cx, y + .97, 0), (.10, .08, 2 * cz), 0, 'Wood', collide=True)
                s.beam((0, y + .5, q * cz), (2 * cx, .9, .02), 0, 'Reed', collide=True) if False else None
        # partitions
        for q in (-1, 1):
            for k in (-1, 1):
                s.wall((q * ix, k * iz) if q > 0 else (-X + t, k * iz), (X - t, k * iz) if q > 0 else (-ix, k * iz), y + h, y - .3, .4, 'Lime', holes=[door((r - t) / 2 + .2, 1.4, 1.9, y, 'round')], ends=(False, False), grid=0)
            s.wall((q * 3.6, -Z + t), (q * 3.6, -iz - .2), y + h, y - .3, .4, 'Lime', holes=[door((r - t) / 2, 1.4, 1.9, y, 'round')], ends=(False, False), grid=0) if f == 0 else None
    s.slab(-X + .1, X - .1, -Z + .1, Z - .1, F, .3, 'Terracotta', False, holes=[(-cx - .3, cx + .3, -cz - .3, cz + .3)])
    s.slab(-X + t, X - t, -Z + t, Z - t, F + h, .26, 'Terracotta', 'Wood', holes=[(-cx + .1, cx - .1, -cz + .1, cz - .1), (-X + t, -X + t + 1.5, -iz + 1.0, 2.2)])
    s.slab(-X + .1, X - .1, -Z + .1, Z - .1, top, .3, 'Terracotta', 'Wood', holes=[(-cx - .3, cx + .3, -cz - .3, cz + .3), (X - t - 1.5, X - t, -2.2, iz - 1.0)])
    s.stairs((-X + t + .75, 2.6), (-X + t + .75, -iz + 1.0), F, F + h, 1.4, 'Terracotta', 'Lime', riser='Zellige', rise=.27)
    s.stairs((X - t - .75, -2.6), (X - t - .75, iz - 1.0), F + h, top, 1.4, 'Terracotta', 'Lime', low=F + h, riser='Zellige', rise=.27)
    for a, b in (((-X, -Z + .15), (X, -Z + .15)), ((X, Z - .15), (-X, Z - .15)), ((X - .15, -Z + .3), (X - .15, Z - .3)), ((-X + .15, Z - .3), (-X + .15, -Z + .3))):
        s.wall(a, b, top + 1.0, top - .02, .3, 'Lime', cap='Terracotta', grid=0)
    # a tiled skirt of roof round the yard
    lo, hi = top + .05, top + .62
    a, b, c, d = cx - .5, cz - .5, cx + .75, cz + .75
    H.slope(s, (-c, hi, d), (c, hi, d), (-a, lo, b), (a, lo, b))
    H.slope(s, (c, hi, -d), (-c, hi, -d), (a, lo, -b), (-a, lo, -b))
    H.slope(s, (c, hi, d), (c, hi, -d), (a, lo, b), (a, lo, -b))
    H.slope(s, (-c, hi, -d), (-c, hi, d), (-a, lo, -b), (-a, lo, b))
    for q in (-1, 1):
        s.wall((-c, q * (d + .1)), (c, q * (d + .1)), hi + .35, top - .3, .24, 'Lime', cap='Terracotta', grid=0)
        s.wall((q * (c + .1), -d), (q * (c + .1), d), hi + .35, top - .3, .24, 'Lime', cap='Terracotta', grid=0)
    # the yard
    s.slab(-cx - .3, cx + .3, -cz - .3, cz + .3, F - .03, .3, 'Pebbles', False)
    A.basin(s, 0, 0, 1.1, F - .03, .7)
    s.prints.append((0, 0, 3.0, 3.0, 0))
    for q in (-1, 1):
        s.box((q * 1.3, F + 1.2, 0), (.22, 2.4, .22), mat='Lime')
    s.beam((0, F + 2.45, 0), (3.0, .16, .16), 0, 'Wood')
    for x, z, k in ((-6.5, 4.6, 0), (-5.6, 5.3, 30), (6.4, -5.0, 10), (6.6, 4.8, 60), (-6.8, -4.6, 20), (5.7, 5.6, 0)):
        s.prop('crate' if k % 20 else 'wood_barrel', (x, F, z), k)
    for x, z in ((-14.5, -12.6), (-9, -12.8), (9, 12.4), (14.4, 12.4), (-14.4, 11.8), (14.6, -12.0)):
        s.prop('sack', (x, F, z), 30)
        s.prop('pot_d', (x + 1.1, F, z + .2), 0, 1.1)


def silk(s, L=32.0, **_):
    """The silk market (Alcaiceria): a lane under rows of horseshoe arches, shop beside shop, cloths and lamps, its flat roofs above."""
    F, t, w = FLOOR, .4, 2.0                              # half the width of the lane
    D, h = 4.6, 3.9
    n = 7
    bay = L / n
    s.slab(-L / 2, L / 2, -w - D, w + D, F, .3, 'Pebbles', False, holes=[(-L / 2, L / 2, w, w + D), (-L / 2, L / 2, -w - D, -w)])
    for q in (-1, 1):
        s.slab(-L / 2 + .1, L / 2 - .1, *sorted((q * w, q * (w + D - .1))), F + .02, .3, 'Terracotta', False)
        hs = [Hole(bay * (i + .5), 2.6, F, 1.75, 'shoe') for i in range(n)]
        a, b = (-L / 2, q * w), (L / 2, q * w)
        for i in range(n):
            shoe(s, -L / 2 + bay * (i + .5), q * w, 'x', 2.6, 1.75, F, t, .30, 13, alfiz=None)
        s.wall(*((a, b) if q > 0 else (b, a)), h, -.5, t, 'Lime', holes=hs, inns=[(h - .5, h, 'Sebka')] if q > 0 else (), outs=[(h - .5, h, 'Sebka')] if q < 0 else (), ends=(True, True)) if False else s.wall(*((a, b) if q < 0 else (b, a)), h, -.5, t, 'Lime', holes=hs, inns=[(h - .55, h, 'Sebka')])
        back = [Hole(bay * (i + .5), 1.5, F, 2.0, 'round') for i in ((1, 5) if q > 0 else (0, 3, 6))] + [Hole(bay * (i + .5), .9, F + 1.4, .9, 'rect') for i in ((0, 3, 6) if q > 0 else (2, 4))]
        z = q * (w + D - t / 2)
        s.wall(*(((-L / 2, z), (L / 2, z)) if q < 0 else ((L / 2, z), (-L / 2, z))), h, -.5, t, 'Lime', holes=back, outs=[(-.5, .85, 'AzulBlue')])
        for i in range(n + 1):
            x = -L / 2 + bay * i + (t / 2 if i == 0 else -t / 2 if i == n else 0)
            a, b = (x, q * (w + t / 2)), (x, q * (w + D - t))
            mid = [Hole((D - t * 1.5) / 2, 1.3, F, 1.8, 'round')] if 0 < i < n and i % 2 == (0 if q > 0 else 1) else []
            s.wall(*((a, b) if (q > 0) == (i > 0) else (b, a)), h, -.5, t, 'Lime', holes=mid, ends=(False, False), grid=0)
        terrace_roof(s, -L / 2, L / 2, *sorted((q * (w - .2), q * (w + D))), h + .05, .85, 'ws' if q > 0 else 'n')
        for i in range(n):
            x = -L / 2 + bay * (i + .5)
            if (i + (q > 0)) % 3 != 2:
                s.beam((x + (.4 if i % 2 else -.4), F + .42, q * (w + 1.5)), (1.9, .84, .7), 0, 'Wood', collide=True)
                s.beam((x + (.4 if i % 2 else -.4), F + .86, q * (w + 1.5)), (2.0, .04, .8), 0, ('Silk', 'Cloth', 'Awning')[i % 3], uv='full')
            s.beam((x, F + 2.0, q * (w + D - t - .06)), (1.7, 1.3, .03), 0, ('Silk', 'Carpet')[i % 2], uv='full')
            s.prop(('pot_a', 'brass', 'sack', 'crate_b')[(i + (q > 0)) % 4], (x - 1.5, F, q * (w + D - 1.3)), 40 * i)
            if i % 2 == (q > 0):
                s.mark('lamp', (x, F + 2.7, q * (w + 1.0)))
    # arches over the lane that hold the two sides apart; a stair to the roofs at each end
    for i in range(1, n):
        x = -L / 2 + bay * i
        s.wall((x, -w + t / 2), (x, w - t / 2), h - .02, F + 2.6, .4, 'Lime', holes=[Hole(w - t / 2, 2 * w - t - .1, F + 2.55, .02, 'flat', fine=10)], under=True, ends=(False, False), outs=[], grid=0)
        s.slab(x - .5, x + .5, -w - .1, w + .1, h + .05, .1, 'Terracotta', 'Lime') if i in (2, 5) else None
    s.stairs((-L / 2 - 6.4, w + D - .75), (-L / 2, w + D - .75), 0.0, h + .05, 1.3, 'Terracotta', 'Lime', riser='Zellige', rise=.28)


def bath(s, **_):
    """The bath: a cool room, a warm room under a vault with stars of daylight, a hot one, on horseshoe arches."""
    X, Z, t = 8.0, 6.2, .55
    F, h = FLOOR, 4.2
    s.room(-X, X, -Z, Z, h, -.5, t, holes=dict(s=[Hole(-4.6, 1.7, F, 1.9, 'shoe')], n=[Hole(5.4, 1.5, F, 2.0, 'round')], w=[Hole(1.5, 1.5, F, 2.0, 'round')], e=[Hole(-3.4, 1.5, F, 2.0, 'round')]), out='Lime', inn='Lime', outs=[(-.5, .9, 'Almagra')], inns=[(F, 1.5, 'Zellige'), (1.5, 1.75, 'Stucco')])
    shoe(s, -4.6, -Z + t / 2, 'x', 1.7, 1.9, F, t, .3)
    s.slab(-X + .1, X - .1, -Z + .1, Z - .1, F, .3, 'Marble', False)
    s.slab(-X + .1, X - .1, -Z + .1, Z - .1, h, .3, 'Lime', 'Lime', holes=[(-2.6, 2.6, -2.6, 2.6)])
    a = 3.0
    for q in (-1, 1):
        caliphal(s, *(((-a, q * a), (a, q * a)) if q < 0 else ((a, q * a), (-a, q * a))), 3, 2.0, h - .28, .4, F, cw=.4, band=.28, r=.14, frieze=False)
        caliphal(s, *(((q * a, -a), (q * a, a)) if q > 0 else ((q * a, a), (q * a, -a))), 3, 2.0, h - .28, .4, F, cw=.4, band=.28, r=.14, frieze=False)
    dome(s, 0, 0, 3.55, h - .12, 2.2, 'AzulBlue', 'Lime', 16)
    # stars of glass in the vault: bright spots seen from below
    sk = Skin()
    for r_, k in ((1.1, 6), (2.2, 10)):
        for i in range(k):
            an = 2 * np.pi * i / k
            y = h - .12 + 2.2 * np.sqrt(max(0, 1 - (r_ / 3.5) ** 2)) - .10
            sk.box((r_ * np.sin(an), y, r_ * np.cos(an)), (.22, .03, .22), 'Marble', np.degrees(an) + 45)
    A.give(s, sk, False, collide=False)
    pool(s, -1.5, 1.5, -1.5, 1.5, F - .05, .35, .45)
    for x in (-5.6, 5.6):
        bench(s, x, 3.4, 'x', 3.0, F)
    for q in (-1, 1):
        dome(s, q * 5.6, 0, 1.5, h - .05, 1.0, None, 'Lime', 12)
    s.mark('lamp', (-5.4, F + 2.6, 0))
    s.mark('lamp', (5.4, F + 2.6, 0))


def alcazaba(s, **_):
    """The fortress: its great tower over the whole city, a yard with the guards' rooms, walls with teeth all round."""
    X, Z, F = 18.0, 14.0, FLOOR
    t, h = 1.0, 5.2
    ho = dict(s=[Hole(6.0, 2.4, F, 2.4, 'shoe', fine=9)], e=[Hole(2.0, 2.0, F, 2.3, 'round')], n=[Hole(9.0, 1.8, F, 2.2, 'round')], w=[Hole(3.0, 1.8, F, 2.2, 'round')])
    s.room(-X, X, -Z, Z, h, -.6, t, holes=ho, out='Tapia', inn='Tapia', cap='Terracotta')
    shoe(s, 6.0, -Z + t / 2, 'x', 2.4, 2.4, F, t, .4, 15)
    leaves(s, 6.0, -Z + t / 2, 'x', 2.3, 3.3, F, 95, 1, t)
    for a, b in (((-X + 9.4, -Z + .3), (X, -Z + .3)), ((X, Z - .3), (-X, Z - .3)), ((X - .3, -Z + 1), (X - .3, Z - 1)), ((-X + .3, Z - 1), (-X + .3, -Z + 9.4))):
        merlons(s, a, b, h + .55, every=1.7, t=.45, w=.8)
        s.wall(a, b, h + .55, h - .02, .45, 'Tapia', grid=0)
    s.slab(-X + .5, X - .5, -Z + .5, Z - .5, F - .02, .3, 'Paving', False)
    # the walk behind the teeth, on the guards' rooms
    d = 4.2
    s.slab(-X + .6, X - .6, Z - d, Z - .6, h - .9, .3, 'Terracotta', 'Wood')
    s.wall((X - t, Z - d), (-X + t, Z - d), h - .9, -.4, .45, 'Lime', holes=[Hole(u, 1.5, F, 1.9, 'round') for u in (4.0, 11.5, 19.0, 26.5, 31.6)], inns=[], outs=[], ends=(False, False))
    for x in (-10.0, -2.4, 5.2, 12.0):
        s.wall((x, Z - d + .2), (x, Z - t), h - .9, -.4, .35, 'Lime', holes=[door(1.4, 1.3, 1.9, F, 'round')] if x in (-2.4, 12.0) else [], ends=(False, False), grid=0)
    s.slab(X - 3.0, X - .6, -Z + .6, Z - d, h - .9, .3, 'Terracotta', 'Wood')
    for z in np.linspace(-Z + 2.0, Z - d - 1.0, 5):
        s.box((X - 2.9, (h - 1.2) / 2 + F, z), (.4, h - 1.3, .4), mat='Lime')
    s.stairs((X - 9.6, -Z + 1.75), (X - 2.9, -Z + 1.75), F, h - .9, 1.4, 'Terracotta', 'Tapia', rise=.26)
    s.wall((-X + t, Z - d + .1), (X - 3.0, Z - d + .1), h - .1, h - .92, .22, 'Tapia', cap='Terracotta', grid=0)
    s.wall((X - 2.95, Z - d), (X - 2.95, -Z + 2.6), h - .1, h - .92, .22, 'Tapia', cap='Terracotta', grid=0)
    # the great tower (Torre de la Vela) in the south-west corner: three floors, a stair inside, bells of Granada on its head
    a, W, tt = 9.4, 13.2, 1.2
    x0, x1, z0, z1 = -X - .6, -X - .6 + a, -Z - .6, -Z - .6 + a
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    win = lambda c, f: twin(s, c[0], c[1], c[2], F + 4.2 * f + 1.1, tt, .6, .9)
    hs = dict(s=twin(s, cx, z0 + tt / 2, 'x', F + 5.3, tt) + twin(s, cx, z0 + tt / 2, 'x', F + 9.5, tt), w=twin(s, x0 + tt / 2, cz, 'z', F + 5.3, tt) + twin(s, x0 + tt / 2, cz, 'z', F + 9.5, tt),
              e=[Hole(cz - .6, 1.6, F, 2.2, 'round')] + twin(s, x1 - tt / 2, cz + .8, 'z', F + 9.5, tt), n=[Hole(cx + .6, 1.5, F, 2.2, 'round')] + twin(s, cx, z1 - tt / 2, 'x', F + 9.5, tt))
    s.room(x0, x1, z0, z1, W, -.6, tt, holes=hs, out='Tapia', inn='Lime', outs=[(W - 1.1, W - .8, 'Lime')], inns=[(F, 1.2, 'Almagra')])
    q0, q1, r0, r1 = x0 + tt, x1 - tt, z0 + tt, z1 - tt
    s.slab(q0, q1, r0, r1, F, .3, 'Terracotta', False)
    sw = 1.35
    s.slab(q0, q1, r0, r1, F + 4.2, .3, 'Terracotta', 'Wood', holes=[(q0, q0 + sw, r0 + .2, r1 - 1.3)])
    s.slab(q0, q1, r0, r1, F + 8.4, .3, 'Terracotta', 'Wood', holes=[(q1 - sw, q1, r0 + 1.3, r1 - .2)])
    s.slab(q0 - .4, q1 + .4, r0 - .4, r1 + .4, W - .75, .3, 'Terracotta', 'Wood', holes=[(q0, q0 + sw, r0 + .2, r1 - 1.3)])
    s.stairs((q0 + sw / 2, r1 - 1.2), (q0 + sw / 2, r0 + .2), F, F + 4.2, sw - .05, 'Terracotta', 'Lime', rise=.28)
    s.stairs((q1 - sw / 2, r0 + 1.2), (q1 - sw / 2, r1 - .2), F + 4.2, F + 8.4, sw - .05, 'Terracotta', 'Lime', low=F + 4.2, rise=.28)
    s.stairs((q0 + sw / 2, r1 - 1.2), (q0 + sw / 2, r0 + .2), F + 8.4, W - .75, sw - .05, 'Terracotta', 'Lime', low=F + 8.4, rise=.28)
    for a_, b_ in (((x0, z0 + .25), (x1, z0 + .25)), ((x1, z1 - .25), (x0, z1 - .25)), ((x1 - .25, z0 + .6), (x1 - .25, z1 - .6)), ((x0 + .25, z1 - .6), (x0 + .25, z0 + .6))):
        merlons(s, a_, b_, W, every=1.55, t=.5)
    # the yard: a well, stores, a bed with trees
    A.basin(s, 2.0, 1.5, 1.0, F - .02, .75)
    s.prints.append((2.0, 1.5, 2.8, 2.8, 0))
    planter(s, -5.4, -1.0, 3.6, 5.0, F, .6)
    planter(s, 8.4, 12.6, 3.6, 5.0, F, .6)
    for x, z, k in ((10.2, -3.4, 10), (11.2, -3.0, 40), (10.7, -4.4, 70), (-4.6, -6.0, 20), (-3.6, -6.4, 0), (4.4, 7.6, 15)):
        s.prop('crate' if k % 20 else 'wood_barrel', (x, F, z), k)
    s.mark('lamp', (cx, F + 3.2, cz))
    s.mark('lamp', (cx, F + 7.4, cz))


def plaza(s, **_):
    """A little square of the Albaicin: a fountain, orange trees in round beds, benches of tiles, a cross wall of roses."""
    F = .06
    s.slab(-6.6, 6.6, -7.0, 7.0, F, .3, 'Pebbles', False)
    A.fountain(s, 0, 0, F, 1.6)
    s.prints.append((0, 0, 3.8, 3.8, 0))
    for q in (-1, 1):
        for k in (-1, 1):
            planter(s, *sorted((q * 3.4, q * 5.4)), *sorted((k * 4.0, k * 5.8)), F, .6)
            s.mark('tree', (q * 4.4, F, k * 4.9))
        bench(s, q * 5.6, 0, 'z', 2.6, F)
        bench(s, 0, q * 5.4, 'x', 2.6, F)


# ---------------------------------------------------------------- what holds the city: walls, towers, gates, terraces, stairs
WALK = 4.6


def rampart(s, L, stair=None, **_):
    """A length of the city's wall along x, its outer face to the north: a walk behind the teeth. stair: where one goes up."""
    t = 2.6
    s.wall((L / 2, 0), (-L / 2, 0), WALK, -2.2, t, 'Tapia', cap='Terracotta', ends=(False, False), grid=3.2)
    s.wall((L / 2, t / 2 - .25), (-L / 2, t / 2 - .25), WALK + .75, WALK - .02, .5, 'Tapia', ends=(False, False), grid=0)
    merlons(s, (-L / 2, t / 2 - .25), (L / 2, t / 2 - .25), WALK + .72, every=1.75, t=.45)
    for a, b in (((-L / 2, stair - .9), (stair + .9, L / 2)) if stair is not None else ((-L / 2, L / 2),)):
        s.wall((a, -t / 2 + .14), (b, -t / 2 + .14), WALK + .85, WALK - .02, .28, 'Tapia', cap='Terracotta', grid=0)
    if stair is not None:
        k = 1 if stair < 0 else -1
        s.stairs((stair + k * 7.6, -t / 2 - .7), (stair + k * .7, -t / 2 - .7), 0.0, WALK, 1.4, 'Terracotta', 'Tapia', rise=.26)
        s.slab(stair - .9, stair + .9, -t / 2 - 1.4, -t / 2 + .02, WALK, .3, 'Terracotta', 'Tapia')
        s.box((stair, WALK / 2 - .2, -t / 2 - .7), (1.7, WALK - .1, 1.35), mat='Tapia')


def wall_tower(s, a=7.4, h=8.6, doors='we', drop=0.0, tiled=False, **_):
    """A tower of the wall: one goes through it on the wall's walk (x), its room looks out through twin windows. drop: how much lower
    the walk is on its east side; then steps inside bring one down."""
    b, t = a / 2, .8
    lo = min(0.0, -drop)
    y = WALK
    hs = dict(n=twin(s, 0, b - t / 2, 'x', y + 1.0, t))
    hs['e'] = [Hole(0, 1.5, y - drop, 2.0, 'round')] if 'e' in doors else []
    hs['w'] = [Hole(0, 1.5, y, 2.0, 'round')] if 'w' in doors else []
    hs['s'] = [Hole(0, 1.5, y, 2.0, 'round')] if 's' in doors else twin(s, 0, -b + t / 2, 'x', y + 1.0, t)
    s.room(-b, b, -b, b, h, -2.4 + lo, t, holes=hs, out='Tapia', inn='Lime', outs=[(h - .9, h - .6, 'Lime')], inns=[(y, y + 1.0, 'Almagra')] if not drop else ())
    if not drop:
        s.slab(-b + .1, b - .1, -b + .1, b - .1, y, .4, 'Terracotta', 'Lime')
    else:
        m = b - t
        s.slab(-b + .1, -b + 3.0, -b + .1, b - .1, y, .4, 'Terracotta', 'Lime')
        s.stairs((m, 0), (-b + 3.0, 0), y - drop, y, 2 * m - .02, 'Terracotta', 'Lime', low=y - drop - .6, rise=.28)
        s.slab(m - .02, b - .1, -b + .1, b - .1, y - drop, .4, 'Terracotta', 'Lime')
    s.slab(-b + t - .1, b - t + .1, -b + t - .1, b - t + .1, h - .5, .3, 'Terracotta', 'Wood', solid=not tiled)
    if tiled:
        roof(s, -b, b, -b, b, h, 'hip', .5, .5, wall='Tapia')
    else:
        for p, q in (((-b, -b + .25), (b, -b + .25)), ((b, b - .25), (-b, b - .25)), ((b - .25, -b + .6), (b - .25, b - .6)), ((-b + .25, b - .6), (-b + .25, -b + .6))):
            merlons(s, p, q, h, every=1.5, t=.5)
    s.mark('lamp', (0, y + 2.6, 0))


def gate(s, w=13.0, **_):
    """The gate of justice: a great horseshoe in a tower of its own, its leaves shut on the country; the wall's walk runs over it."""
    d, h, t = 8.0, 11.2, 1.1
    X, Z = w / 2, d / 2
    y = WALK
    F = FLOOR
    # the town side
    s.wall((-X, -Z + t / 2), (X, -Z + t / 2), h, -.6, t, 'Tapia', 'Lime', holes=[Hole(X, 3.6, F, 2.0, 'shoe', fine=11)] + [Hole(u + X, 1.0, y + 1.5, 1.2, 'foil', foils=7) for u in (-3.4, 0, 3.4)], outs=[(F, 1.3, 'Zellige'), (h - 1.2, h - .5, 'Sebka')])
    shoe(s, 0, -Z + t / 2, 'x', 3.6, 2.0, F, t, .5, 19)
    s.wall((X, Z - t / 2), (-X, Z - t / 2), h, -2.2, t, 'Tapia', 'Lime', holes=[Hole(X, 3.4, F, 2.0, 'shoe', fine=11)] + [Hole(u + X, 1.0, y + 1.5, 1.2, 'foil', foils=7) for u in (-3.4, 0, 3.4)], outs=[(h - 1.2, h - .5, 'Sebka')])
    shoe(s, 0, Z - t / 2, 'x', 3.4, 2.0, F, t, .5, 19)
    s.box((0, F + 2.0, Z - t / 2 + .12), (3.6, 4.2, .16), mat='Wood')
    for q in (-1, 1):
        s.beam((q * .87, F + 1.95, Z - t / 2 + .02), (1.72, 3.9, .06), 0, 'DoorPalace', uv='full')
        a, b = (q * (X - t / 2), -Z + t), (q * (X - t / 2), Z - t)
        s.wall(*((a, b) if q > 0 else (b, a)), h, -.6, t, 'Tapia', 'Lime', holes=[Hole(Z - t, 1.5, y, 2.0, 'round')], ends=(False, False), inns=[(F, 1.3, 'Zellige')])
        bench(s, q * (X - t - .4), 0, 'z', 3.0, F)
    s.slab(-X + .3, X - .3, -Z + .3, Z - .3, F, .4, 'Paving', False)
    s.slab(-X + t, X - t, -Z + t, Z - t, y, .35, 'Terracotta', 'Coffer')
    s.slab(-X + .3, X - .3, -Z + .3, Z - .3, h - .55, .3, 'Terracotta', 'Wood')
    for p, q in (((-X, -Z + .25), (X, -Z + .25)), ((X, Z - .25), (-X, Z - .25)), ((X - .25, -Z + .6), (X - .25, Z - .6)), ((-X + .25, Z - .6), (-X + .25, -Z + .6))):
        merlons(s, p, q, h, every=1.6, t=.5)
    s.mark('lamp', (0, F + 3.6, 0))


def terrace(s, L, h, gaps=(), face='plain', doors=(), **_):
    """The wall that holds a terrace: along x, its face to the south, the higher ground behind it. gaps: (middle, width) of the stairs."""
    t = 1.2
    cuts = [-L / 2]
    for g, w in sorted(gaps):
        cuts += [g - w / 2, g + w / 2]
    cuts.append(L / 2)
    for a, b in zip(cuts[::2], cuts[1::2]):
        if b - a < .15:
            continue
        s.wall((a, 0), (b, 0), h + .02, -.6, t, 'Tapia', cap='Terracotta', grid=3.0, outs=[(h - .35, h + .02, 'Marble')], holes=[Hole(u - a, 1.9, 0.02, 1.7, 'round', fine=8) for u in doors if a < u < b])
        s.wall((a, -t / 2 + .16), (b, -t / 2 + .16), h + .95, h, .30, 'Lime', cap='Terracotta', grid=0)
        if face == 'niches':
            n = int((b - a) / 3.4)
            for i in range(n):
                u = a + (b - a) * (i + .5) / n
                H.shoe(s, u, -t / 2 - .06, 'x', 1.7, 1.5, 0.0, .06, .3, 11, alfiz=None, jamb=False)
                s.box((u, 1.25, -t / 2 - .02), (1.72, 2.6, .05), mat='Zellige')
        for u in np.arange(a + 1.6, b - 1.0, 3.6):
            flowers(s, u, -t / 2 + .16, h + .95, 1)
            if face == 'green':
                s.mark('climb', (u + .8, h - .2, -t / 2 - .08))


def stairway(s, w, run, h, falls=False, **_):
    """A flight between two terraces, rising to the north; falls: water runs down its middle (the water stair of the Generalife)."""
    a, b = -run / 2, run / 2
    if falls:
        g = 1.1
        for q in (-1, 1):
            c = q * (g + w / 2) / 2
            s.stairs((c, a), (c, b), 0.0, h, w / 2 - g, 'Marble', 'Marble', riser='Zellige', rise=.17)
        # the falls: basin under basin
        n = 5
        for i in range(n):
            y = h * (i + 1) / n
            z0, z1 = a + run * i / n, a + run * (i + 1) / n
            s.box((0, y / 2 - .2, (z0 + z1) / 2), (2 * g, y + .4, z1 - z0 + .02), mat='Marble')
            for q in (-1, 1):
                s.box((q * (g - .12), y + .14, (z0 + z1) / 2), (.24, .28, z1 - z0), mat='Zellige', top='Marble')
            s.box((0, y + .10, z0 + .12), (2 * g - .4, .2, .24), mat='Marble')
            water(s, -g + .22, g - .22, z0 + .2, z1, y + .15)
            sk = Skin()
            y0 = y - h / n + .15 if i else 0.3
            sk.face([(-g + .35, y0, z0 - .03), (g - .35, y0, z0 - .03), (g - .35, y + .21, z0 + .02), (-g + .35, y + .21, z0 + .02)], (0, .1, -1), [(0, 0), (.4, 0), (.4, .3), (0, .3)], 'Marble', CLEAN)
            s.pools.append(sk.out())
        pool(s, -1.6, 1.6, a - 2.4, a - .5, 0.0, .35, .42)
    else:
        s.stairs((0, a), (0, b), 0.0, h, w - .8, 'Marble' if w > 4 else 'Terracotta', 'Lime', riser='Zellige', rise=.18)
    for q in (-1, 1):
        x = q * (w / 2 - .2)
        for i in range(3):
            z0, z1 = a + run * i / 3, a + run * (i + 1) / 3
            y = h * (i + 1) / 3 + .85
            s.box((x, y / 2 - .3, (z0 + z1) / 2), (.42, y + .6, run / 3), mat='Lime', top='Terracotta')
            flowers(s, x, (z0 + z1) / 2, y, 1)


def carmen(s, **_):
    """A walled garden without a house (a carmen): beds of flowers, a round pool, a pergola of vines, benches of tiles."""
    X, Z = s.size[0] / 2, s.size[1] / 2
    F = .06
    s.slab(-1.1, 1.1, -Z + .3, Z - .3, F, .3, 'Terracotta', False)
    s.slab(-X + .3, -1.1, -1.0, 1.0, F, .3, 'Terracotta', False)
    s.slab(1.1, X - .3, -1.0, 1.0, F, .3, 'Terracotta', False)
    A.fountain(s, 0, 0, F, min(1.2, X * .2))
    s.prints.append((0, 0, 3.0, 3.0, 0))
    for q in (-1, 1):
        for k in (-1, 1):
            x0, x1 = sorted((q * 1.7, q * (X - .5)))
            z0, z1 = sorted((k * 1.7, k * (Z - .6)))
            bed(s, x0, x1, z0, z1, 0, .75, .45, gap='n' if k > 0 else 's')
            s.mark('tree', ((x0 + x1) / 2, 0, (z0 + z1) / 2))
    if Z > 9:
        pergola(s, -1.6, 1.6, 2.6, Z - 1.0, F)


def arch(s, L=5.6, h=3.0, w=3.0, **_):
    """A covered way over a lane (cobertizo): two arches along x from house to house, tiles over them; one can lie on its beams."""
    for q in (-1, 1):
        s.wall((-L / 2, q * w / 2), (L / 2, q * w / 2), h + 1.5, -.5, .4, 'Lime', holes=[Hole(L / 2, L - 1.1, FLOOR - .1, h - 1.3, 'round', fine=8)])
    s.slab(-L / 2, L / 2, -w / 2 + .2, w / 2 - .2, h + 1.0, .18, 'Wood', 'Wood')
    roof(s, -L / 2, L / 2, -w / 2 - .2, w / 2 + .2, h + 1.5, 'gable', .4, .35, 'x')
    s.mark('lamp', (0, h + .6, 0))


def square(s, **_):
    """The market square: a fountain, plane trees in round beds, stalls under striped cloths."""
    X, Z = s.size[0] / 2, s.size[1] / 2
    F = .06
    s.slab(-X, X, -Z, Z, F, .3, 'Pebbles', False)
    A.fountain(s, 0, 0, F, 1.9)
    s.prints.append((0, 0, 4.4, 4.4, 0))
    for k in (-1, 1):
        for q in (-1, 1):
            planter(s, *sorted((q * (X - 3.4), q * (X - 1.4))), *sorted((k * 4.6, k * 7.4)), F, .62)
            s.mark('tree', (q * (X - 2.4), F, k * 6.0))
        for i, x in enumerate((-X + 3.0, X - 3.0)):
            z = k * (Z - 3.2)
            awning(s, x - 1.7, x + 1.7, z, 2.9, -k, 2.2)
            for u in (x - 1.64, x + 1.64):
                s.beam((u, 1.42, z), (.07, 2.9, .07), 0, 'Wood')
            s.beam((x, F + .42, z - k * 1.0), (3.0, .84, .9), 0, 'Wood', collide=True)
            s.beam((x, F + .86, z - k * 1.0), (3.1, .04, 1.0), 0, ('Silk', 'Cloth')[i], uv='full')
            s.prop('crate_b', (x - 1.0, F + .88, z - k * 1.0), 10)
            s.prop('sack', (x + 2.4, F, z), 40)
            s.prop('pot_d', (x + 1.0, F + .88, z - k * .9), 0, .6)
        bench(s, k * 3.4, 0, 'z', 2.4, F)
